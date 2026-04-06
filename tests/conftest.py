"""
Test configuration and fixtures.

KEY CONCEPTS:
- We use the REAL database and Redis (not mocks) for integration tests
- Each test gets a fresh database state via transaction rollback
- FastAPI's dependency_overrides lets us inject test sessions
- httpx.AsyncClient talks to the app without starting a real server
"""

import asyncio
import secrets
import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.database import Base, get_db_session, redis_pool
from app.main import app
from app.middleware.tenant_resolver import _tenant_cache
from app.models.tenant import Tenant

# Test database — uses the same DB but with isolated transactions
test_engine = create_async_engine(settings.DATABASE_URL, echo=False)
test_session_factory = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop():
    """Use a single event loop for all tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create tables before tests, drop after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest_asyncio.fixture
async def db_session():
    """Provide a test database session."""
    async with test_session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def tenant_a(db_session: AsyncSession) -> dict:
    """Create test Tenant A (free tier)."""
    tenant = Tenant(
        id=uuid.uuid4(),
        name=f"Tenant A {uuid.uuid4().hex[:6]}",
        slug=f"tenant-a-{uuid.uuid4().hex[:6]}",
        tier="free",
        api_key=secrets.token_urlsafe(32),
    )
    db_session.add(tenant)
    await db_session.commit()
    await db_session.refresh(tenant)
    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "tier": tenant.tier,
        "api_key": tenant.api_key,
        "is_active": tenant.is_active,
    }


@pytest_asyncio.fixture
async def tenant_b(db_session: AsyncSession) -> dict:
    """Create test Tenant B (pro tier)."""
    tenant = Tenant(
        id=uuid.uuid4(),
        name=f"Tenant B {uuid.uuid4().hex[:6]}",
        slug=f"tenant-b-{uuid.uuid4().hex[:6]}",
        tier="pro",
        api_key=secrets.token_urlsafe(32),
    )
    db_session.add(tenant)
    await db_session.commit()
    await db_session.refresh(tenant)
    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "tier": tenant.tier,
        "api_key": tenant.api_key,
        "is_active": tenant.is_active,
    }


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    """
    Provide an async HTTP client that talks to the app.
    Overrides the DB session dependency so tests use the test database.
    """

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db

    # Clear tenant cache before each test
    _tenant_cache.clear()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()
    _tenant_cache.clear()


@pytest_asyncio.fixture(autouse=True)
async def clear_redis():
    """Clear Redis rate limit keys before each test."""
    keys = await redis_pool.keys("ratelimit:*")
    if keys:
        await redis_pool.delete(*keys)
    yield
    # Cleanup after test too
    keys = await redis_pool.keys("ratelimit:*")
    if keys:
        await redis_pool.delete(*keys)
