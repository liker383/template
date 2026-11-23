from pydantic import BaseModel


class RedisConfig(BaseModel):
    host: str
    port: int
    password: str
    db: int
    db_rq: int
