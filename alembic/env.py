"""
Alembic environment configuration for async migrations.

KEY CHANGES FROM DEFAULT:
1. Import Base and ALL models so metadata contains all table definitions
2. Override sqlalchemy.url from our app settings (not from alembic.ini)
3. Use async engine (asyncpg driver) for running migrations
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# --- CRITICAL: Import Base and all models ---
# Base.metadata only knows about tables whose model classes have been imported.
# If you forget to import a model here, its table will NOT appear in
# auto-generated migrations.
from app.database import Base
from app.models import Tenant, Author, Category, Book  # noqa: F401

# Override the database URL from our app settings
from app.config import settings

# Alembic Config object
config = context.config

# Set the database URL from our app config (overrides alembic.ini)
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Set up Python logging from the config file
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Tell Alembic about our models' metadata
# This is what --autogenerate compares against the actual database
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without a live database connection (generates SQL only)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Create an async engine and run migrations."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (with a live database)."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
