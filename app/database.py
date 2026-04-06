"""
Database engine, session factory, and Redis connection.

KEY CONCEPTS:
1. create_async_engine: Creates a connection POOL (not a single connection).
   The pool reuses connections across requests — much faster than connecting per request.

2. async_sessionmaker: A factory that creates AsyncSession instances.
   Each request gets its own session (unit of work pattern).

3. expire_on_commit=False: After committing, SQLAlchemy normally "expires" all
   loaded attributes, requiring a new DB query to access them. In async, this
   lazy reload would fail because async sessions don't support implicit I/O.
   Setting False keeps attributes in memory after commit.

4. DeclarativeBase: The base class all SQLAlchemy models inherit from.
   It holds the metadata (table definitions) used by Alembic for migrations.
"""

import redis.asyncio as aioredis
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, with_loader_criteria

from app.config import settings

# --- Async Engine ---
# pool_size=20: keep 20 connections ready in the pool
# max_overflow=10: allow 10 extra connections under heavy load (total max: 30)
# echo=True: log all SQL queries (disable in production for performance)
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
    pool_size=20,
    max_overflow=10,
)

# --- Session Factory ---
# This creates NEW AsyncSession instances. Each request gets its own session.
# Think of it as a "session template" — call it to get a fresh session.
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# --- Base Model ---
class Base(DeclarativeBase):
    """
    All SQLAlchemy models inherit from this.
    Base.metadata contains all table definitions — Alembic reads this
    to auto-generate migrations.
    """

    pass


# --- Automatic Tenant Filtering (THE ARCHITECTURAL CENTERPIECE) ---
# This event listener fires BEFORE every ORM query (SELECT, UPDATE, DELETE).
# It reads the tenant_id from the session and auto-adds:
#   WHERE tenant_id = :tenant_id
# to every query on models that inherit TenantMixin.
#
# WHY this approach?
# - Impossible to forget tenant filtering (it's automatic)
# - Business logic never needs to add .filter(tenant_id == X)
# - with_loader_criteria propagates to relationship loads too
# - Super-admin can bypass by setting skip_tenant_filter=True in session.info


@event.listens_for(AsyncSession.sync_session_class, "do_orm_execute")
def _apply_tenant_filter(orm_execute_state):
    """
    Intercept every ORM query and inject tenant_id filtering.

    How it works:
    1. Read tenant_id from session.info (set by the get_tenant_session dependency)
    2. If present and not skipped, apply with_loader_criteria on TenantMixin
    3. This adds WHERE tenant_id = X to the query automatically
    """
    # Import here to avoid circular imports
    from app.models.base import TenantMixin

    # Skip column loads and relationship loads — with_loader_criteria
    # with include_aliases=True handles these automatically
    if orm_execute_state.is_column_load or orm_execute_state.is_relationship_load:
        return

    tenant_id = orm_execute_state.session.info.get("tenant_id")
    skip_filter = orm_execute_state.session.info.get("skip_tenant_filter", False)

    if tenant_id is not None and not skip_filter:
        orm_execute_state.statement = orm_execute_state.statement.options(
            with_loader_criteria(
                TenantMixin,
                lambda cls: cls.tenant_id == tenant_id,
                include_aliases=True,
            )
        )


# --- Redis Connection Pool ---
# from_url creates a connection pool (not a single connection)
# decode_responses=True: return strings instead of bytes
redis_pool = aioredis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)


# --- FastAPI Dependencies ---
# These are async generators used with Depends() in route handlers.
# The `yield` pattern ensures cleanup (session close) even if the request fails.


async def get_db_session():
    """
    Dependency that provides a database session per request.

    Usage in routes:
        @router.get("/books")
        async def list_books(session: AsyncSession = Depends(get_db_session)):
            ...

    The session is automatically closed when the request finishes.
    """
    async with async_session_factory() as session:
        yield session


async def get_redis():
    """
    Dependency that provides the Redis connection pool.
    Unlike DB sessions, Redis connections are pooled and reused —
    no need to create/close per request.
    """
    return redis_pool
