import asyncio
import os
from functools import wraps
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import cfg

# Создаем асинхронный движок
settings = cfg.db.project
async_engine = create_async_engine(
    url=settings.async_url,
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_timeout=10,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args={
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
        "server_settings": {"application_name": f"rz-async-{os.getpid()}"},
    },
)

sync_engine = create_engine(
    url=settings.sync_url,  # порт 6432
    echo=False,
    pool_size=3,
    max_overflow=2,
    pool_timeout=10,
    pool_recycle=1800,
    connect_args={"application_name": f"rz-sync-{os.getpid()}"},
)
session_factory = sessionmaker(sync_engine)
async_session_factory = async_sessionmaker(async_engine)


async def get_session():
    async with async_session_factory() as session:
        yield session


def sync_connection(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        with session_factory() as session:
            try:
                # Передаем сессию в метод
                result = func(*args, session=session, **kwargs)
                session.commit()
                return result
            except Exception as e:
                session.rollback()  # Откатываем транзакцию при ошибке
                raise e  # Поднимаем исключение дальше
            # Сессия автоматически закроется после выхода из `with`

    return wrapper


def async_connection(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        for attempt in range(3):
            session = async_session_factory()
            try:
                result = await func(*args, session=session, **kwargs)
                await session.commit()
                return result
            except DBAPIError as e:
                if not e.connection_invalidated or attempt == 2:
                    raise
                await asyncio.sleep(0.2 * (attempt + 1))
            finally:
                # shield: закрытие доезжает до конца, даже если задачу отменили
                await asyncio.shield(session.close())

    return wrapper
