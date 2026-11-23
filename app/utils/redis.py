import os

import redis as redis_sync
import redis.asyncio as redis

from app.core import cfg, get_alert_logger

logger = get_alert_logger(
    os.path.splitext(os.path.basename(__file__))[0], os.path.dirname(__file__)
)


class Redis:
    _redis_sync = redis_sync.Redis(
        host=cfg.redis.host,
        port=cfg.redis.port,
        password=cfg.redis.password,
        db=cfg.redis.db,
        decode_responses=True,
        socket_timeout=1,
        socket_connect_timeout=1,
    )

    redis_client = redis.Redis(
        host=cfg.redis.host,
        port=cfg.redis.port,
        password=cfg.redis.password,
        db=cfg.redis.db,
        decode_responses=True,  # чтобы строки не приходили как bytes
        socket_timeout=1,
        socket_connect_timeout=1,
    )

    @classmethod
    async def set_value(cls, key: str, value: str, expire: int | None = 2400):
        try:
            await cls.redis_client.set(key, value, ex=expire)
        except Exception:
            return None

    @classmethod
    async def get_value(cls, key: str) -> str | None:
        try:
            return await cls.redis_client.get(key)
        except Exception:
            return None

    @classmethod
    def set_value_sync(cls, key: str, value: str, expire: int | None = 2400):
        try:
            cls._redis_sync.set(key, value, ex=expire)
        except Exception:
            return None

    @classmethod
    def get_value_sync(cls, key: str) -> str | None:
        try:
            return cls._redis_sync.get(key)
        except Exception:
            return None

    @classmethod
    def get_secret_key_var(
        cls,
    ) -> str:
        return "master:secret:key"

    @classmethod
    def save_secret_key(cls, secret_key: str) -> None:
        cls.set_value_sync(cls.get_secret_key_var(), secret_key, expire=None)

    @classmethod
    def get_secret_key(cls) -> str:
        key = cls.get_value_sync(cls.get_secret_key_var())
        return key if key else cfg.fastcore.secretkey
