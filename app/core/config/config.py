from pydantic_settings import BaseSettings, SettingsConfigDict

from .config_db import DBConfig
from .config_fastcore import FastCoreConfig
from .config_logger import LoggerConfig
from .config_redis import RedisConfig


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env.template", ".env"),
        env_nested_delimiter="__",
    )

    db: DBConfig
    logger: LoggerConfig
    fastcore: FastCoreConfig
    redis: RedisConfig


cfg = Config()
