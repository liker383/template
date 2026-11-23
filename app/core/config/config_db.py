from pydantic import BaseModel


class PostgresConfig(BaseModel):
    host: str
    user: str
    password: str
    name: str
    port: int

    @property
    def async_url(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

    @property
    def sync_url(self) -> str:
        return f"postgresql+psycopg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


class ProjectConfig(PostgresConfig):
    schema_project: str


class DBConfig(BaseModel):
    project: ProjectConfig

    echo: bool = False
    echo_pool: bool = False
    pool_size: int = 30
    max_overflow: int = 50

    naming_convention: dict[str, str] = {
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
