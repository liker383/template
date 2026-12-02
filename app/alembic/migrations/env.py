from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core import cfg
from app.db import DbBase
from app.models import Account, User

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", cfg.db.project.sync_url)
target_metadata = DbBase.metadata


def _is_compare_run() -> bool:
    """True для команд, которые сравнивают модели со схемой БД:
    `revision --autogenerate` и `check`.

    Для них подключаемся с search_path=public, иначе alembic выдаёт
    ложные расхождения (пересоздание FK и т.п.) из-за того, что таблицы
    лежат в отдельной схеме `hotspot`.

    `check` внутри включает autogenerate, но флага в cmd_opts нет — поэтому
    дополнительно смотрим на имя команды (cmd_opts.cmd[0].__name__).
    """
    cmd_opts = getattr(config, "cmd_opts", None)
    if cmd_opts is None:
        return False
    if getattr(cmd_opts, "autogenerate", False):
        return True
    cmd = getattr(cmd_opts, "cmd", None)
    if cmd and getattr(cmd[0], "__name__", "") == "check":
        return True
    return False


# true для `alembic revision --autogenerate` и `alembic check`
AUTOGENERATE = _is_compare_run()


def include_object(object, name, type_, reflected, compare_to):
    if type_ == "table" and name == "spatial_ref_sys":
        return False
    return True


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_object=include_object,
        version_table_schema=target_metadata.schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    kwargs = {}
    if AUTOGENERATE:
        # только для автогенерации: убирает ложные пересоздания FK
        kwargs["connect_args"] = {"options": "-csearch_path=public"}

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        **kwargs,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_server_default=True,
            include_schemas=True,
            include_object=include_object,
            version_table_schema=target_metadata.schema,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
