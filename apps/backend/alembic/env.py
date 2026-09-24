import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# --- 1. IMPORT SETTINGS & BASE ---
from src.core.config import settings
from src.database.base import Base

# --- 2. IMPORT YOUR MODELS ---
# Importing these modules ensures they are loaded and their 
# declarative classes are registered with Base.metadata.
import src.buildings.models
import src.business.models
import src.identity.models
import src.maps.models

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# --- 3. INJECT DATABASE URL FROM .ENV ---
config.set_main_option("sqlalchemy.url", str(settings.DATABASE_URL.unicode_string()))

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# --- 4. POINT TO BASE METADATA ---
target_metadata = Base.metadata


def include_object(object, name, type_, reflected, compare_to):
    """
    Filter out PostGIS internal tables so Alembic doesn't try to drop them
    during --autogenerate.
    """
    if type_ == "table" and name in ("spatial_ref_sys", "geometry_columns", "geography_columns"):
        return False
    return True


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object, # Added hook
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection, 
        target_metadata=target_metadata,
        include_object=include_object, # Added hook
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """In this scenario we need to create an Engine
    and associate a connection with the context.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()