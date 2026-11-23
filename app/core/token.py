from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
import redis as redis_sync
from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError
from pydantic import BaseModel

from .config import cfg

security = HTTPBearer(auto_error=False)

_redis_sync = redis_sync.Redis(
    host=cfg.redis.host,
    port=cfg.redis.port,
    password=cfg.redis.password,
    db=cfg.redis.db,
    decode_responses=True,
    socket_timeout=1,
    socket_connect_timeout=1,
)


def _get_secret_key():
    key = _redis_sync.get("master:secret:key")
    return key if key else cfg.fastcore.secretkey


secret_key = _get_secret_key()


def create_jwt_master_token(data: dict, expires_seconds: int = 15) -> str:
    now = datetime.now(timezone.utc)
    payload = data.copy()
    payload["iat"] = now
    payload["nbf"] = now
    payload["exp"] = now + timedelta(seconds=expires_seconds)
    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_jwt_master_token(token: str) -> dict:
    return jwt.decode(token, secret_key, algorithms=["HS256"])


def _resolve_token_data(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
    token: str | None,
) -> dict:
    """Достаёт JWT из заголовка Authorization или query-параметра ?token=,
    декодирует его и кладёт пользователя в сессию."""
    raw = credentials.credentials if credentials else token
    if not raw:
        raise HTTPException(
            status_code=401,
            detail={"error": "Token missing", "display_message": "Токен отсутствует"},
        )

    try:
        data = decode_jwt_master_token(raw)
    except (ExpiredSignatureError, InvalidTokenError) as e:
        raise HTTPException(status_code=401, detail=str(e))

    username = data.get("username")
    user_id = data.get("user_id")
    if username and user_id:
        request.session.update({"user": username, "user_id": user_id})
    return data


def get_token_data(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    token: Optional[str] = Query(default=None),
) -> dict:
    return _resolve_token_data(request, credentials, token)


def get_token_data_as[T: BaseModel](schema: type[T]) -> Callable[..., T]:
    """Фабрика зависимости: то же, что get_token_data, но валидирует
    пейлоад в переданную pydantic-схему."""

    def dependency(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(security),
        token: str | None = Query(default=None),
    ) -> T:
        data = _resolve_token_data(request, credentials, token)
        return schema.model_validate(data)

    return dependency
