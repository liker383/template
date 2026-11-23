from __future__ import annotations

import copy
import os
import socket
import sys
import threading
import time

import loguru
import redis as redis_sync
import requests
from loguru import logger as loguru_logger
from rq import Queue
from urllib3.util import connection as _urllib3_conn

from app.core import cfg

settings = cfg.logger

_session: requests.Session | None = None
_session_pid: int | None = None
_session_lock = threading.Lock()


def _get_session() -> requests.Session:
    global _session, _session_pid
    pid = os.getpid()
    if _session is None or _session_pid != pid:
        with _session_lock:
            if _session is None or _session_pid != pid:
                # На серверах нет IPv6-связности до api.telegram.org, а DNS отдаёт
                # AAAA первым — requests/urllib3 пытается IPv6 и виснет до таймаута.
                # Принудительно гоняем отправку только по IPv4.
                _urllib3_conn.allowed_gai_family = lambda: socket.AF_INET
                _session = requests.Session()
                _session_pid = pid
    return _session


_redis_sync_rq = redis_sync.Redis(
    host=cfg.redis.host,
    port=cfg.redis.port,
    password=cfg.redis.password,
    db=cfg.redis.db_rq,
    decode_responses=False,
    socket_timeout=2,
    socket_connect_timeout=2,
)
telegram_queue = Queue(
    "telegram",
    connection=_redis_sync_rq,
    default_timeout=60,
)

# Глобальный рейт-лимит отправки в Telegram через Redis.
#
# В ключе хранится время следующего разрешённого слота. Каждая отправка атомарно
# бронирует свой слот (сдвигая next_slot на min_interval вперёд) и получает,
# сколько секунд подождать. Так рассылка идёт ровно 1 сообщение в интервал даже
# при нескольких воркерах и переживает рестарты.
_RATE_LIMIT_KEY = "telegram:rate:next_slot"

_RESERVE_SLOT_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local interval = tonumber(ARGV[2])
local next_slot = tonumber(redis.call('GET', key) or '0')
if next_slot < now then
    next_slot = now
end
local wait = next_slot - now
redis.call('SET', key, next_slot + interval)
redis.call('PEXPIRE', key, 60000)
return tostring(wait)
"""

_BUMP_SLOT_LUA = """
local key = KEYS[1]
local until_ts = tonumber(ARGV[1])
local cur = tonumber(redis.call('GET', key) or '0')
if cur < until_ts then
    redis.call('SET', key, until_ts)
    redis.call('PEXPIRE', key, 60000)
end
return 'OK'
"""

_reserve_slot = _redis_sync_rq.register_script(_RESERVE_SLOT_LUA)
_bump_slot = _redis_sync_rq.register_script(_BUMP_SLOT_LUA)


def _wait_for_slot(interval: float) -> None:
    """Забронировать слот и подождать до него."""
    try:
        wait = float(
            _reserve_slot(keys=[_RATE_LIMIT_KEY], args=[time.time(), interval])
        )
    except Exception:
        # Если Redis недоступен для лимитера — пэйсим локально, чтобы не ловить бан.
        wait = interval
    if wait > 0:
        time.sleep(wait)


def _push_slot(delay: float) -> None:
    """Отодвинуть общий слот минимум на `delay` секунд вперёд (после 429)."""
    try:
        _bump_slot(keys=[_RATE_LIMIT_KEY], args=[time.time() + delay])
    except Exception:
        pass


def send_log_message(chat_id: int, message: str):
    message = "\n".join([line.strip() for line in message.split("|")])
    text = f"{cfg.fastcore.url}\n{message}"
    if len(text) > 4096:
        text = (
            f"Message is too long:\n{text[:400]}\n...\n...\n{text[len(text) - 400 :]}"
        )

    url = f"https://api.telegram.org/bot{settings.newbwc_core_bot_token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text}
    interval = settings.telegram_min_interval

    resp = None
    for _ in range(max(1, settings.telegram_max_retries)):
        _wait_for_slot(interval)
        resp = _get_session().post(url, json=payload, timeout=10)
        if resp.status_code != 429:
            resp.raise_for_status()
            return
        # Too Many Requests: уважаем retry_after из ответа Telegram и тормозим
        # общий слот, чтобы остальные джобы тоже притормозили.
        retry_after = interval
        try:
            retry_after = float(
                resp.json().get("parameters", {}).get("retry_after", interval)
            )
        except (ValueError, AttributeError):
            pass
        _push_slot(retry_after)
        time.sleep(retry_after)

    # Исчерпали попытки — пусть RQ пометит джобу failed.
    if resp is not None:
        resp.raise_for_status()


def __get_log_path(path: str | None):
    if path is None:
        return settings.log_path

    log_path_without_log = "/".join(settings.log_path.split("/")[:-1])

    if path.find(log_path_without_log) == -1:
        path = path if path.startswith("/") else f"/{path}"
        path = path[:-1] if path.endswith("/") else path
        return f"{settings.log_path}{path}"

    path = path.replace(f"{log_path_without_log}/", "")
    return f"{settings.log_path}/{path}"


def alert_sink(msg: loguru.Message):
    """
    Sends log alerts to telegram depending on level.
    Works in both sync and async contexts.
    """

    if msg.record["level"].name == "WARNING":
        telegram_queue.enqueue(
            send_log_message,
            settings.newbwc_core_warning_chat_id,
            msg,
        )
    elif msg.record["level"].name in {"ERROR", "CRITICAL"}:
        telegram_queue.enqueue(
            send_log_message,
            settings.newbwc_core_error_chat_id,
            msg,
        )


def get_logger(log_name: str, path: str | None = None, subdir: bool = True):
    path = __get_log_path(path)
    path = f"{path}/{log_name}" if subdir else path
    loguru_logger.remove()
    logger_ = copy.deepcopy(loguru_logger)
    logger_.add(sys.stderr)
    if log_name:
        logger_.add(
            sink=f"{path}/{log_name}.log",
            rotation="9:00",
            level="DEBUG",
            retention="1 month",
            enqueue=True,
        )
    return logger_


def get_alert_logger(log_name: str, path: str | None = None, subdir: bool = True):
    logger_ = get_logger(log_name, path, subdir)
    logger_.add(alert_sink, backtrace=False, diagnose=False)
    return logger_
