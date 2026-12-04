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
    cmd_opts = getattr(config, "cmd_opts", None)
    if cmd_opts is None:
        return False
    if getattr(cmd_opts, "autogenerate", False):
        return True
    cmd = getattr(cmd_opts, "cmd", None)
    if cmd and getattr(cmd[0], "__name__", "") == "check":
        return True
    return False


AUTOGENERATE = _is_compare_run()


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name == target_metadata.schema
    return True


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
        include_name=include_name,
        include_object=include_object,
        version_table_schema=target_metadata.schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        if AUTOGENERATE:
            connection.exec_driver_sql("SET LOCAL search_path TO public")
            connection.dialect.default_schema_name = "public"

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_server_default=True,
            include_schemas=True,
            include_name=include_name,
            include_object=include_object,
            version_table_schema=target_metadata.schema,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
