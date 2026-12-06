"""Alembic environment: runs the migrations against DATABASE_URL."""

from logging.config import fileConfig

from alembic import context

from db import database_url, make_engine
from tables import metadata

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Lets `alembic revision --autogenerate` compare tables.py with the database.
target_metadata = metadata


def _url() -> str:
    url = database_url()
    if url is None:
        raise RuntimeError("DATABASE_URL is not set, so there is no database to migrate.")
    return url


def run_migrations_offline() -> None:
    """Print the SQL instead of running it (alembic upgrade head --sql)."""
    context.configure(url=_url(), target_metadata=target_metadata, literal_binds=True,
                      dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(_url())
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
