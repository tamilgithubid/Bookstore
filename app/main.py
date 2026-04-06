"""
FastAPI application entry point.

LIFESPAN EVENTS:
- Replaced the deprecated @app.on_event("startup") / @app.on_event("shutdown")
- Uses an async context manager: code before `yield` runs on startup,
  code after `yield` runs on shutdown
- Guarantees cleanup even if the app crashes
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import admin, authors, books, categories, tenants
from app.core.exceptions import register_exception_handlers
from app.database import engine, redis_pool
from app.middleware.rate_limiter import RateLimitMiddleware
from app.middleware.tenant_resolver import TenantResolverMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle: startup and shutdown.

    Startup: verify database and Redis are reachable.
    Shutdown: close connection pools to release resources cleanly.
    """
    # --- Startup ---
    print("Starting up... verifying connections")

    # Verify PostgreSQL is reachable
    async with engine.begin() as conn:
        await conn.execute(
            __import__("sqlalchemy").text("SELECT 1")
        )
    print("PostgreSQL connection verified")

    # Verify Redis is reachable
    await redis_pool.ping()
    print("Redis connection verified")

    yield  # App runs here, handling requests

    # --- Shutdown ---
    print("Shutting down... closing connections")
    await engine.dispose()  # Close all DB connections in the pool
    await redis_pool.close()  # Close Redis connection pool
    print("All connections closed")


app = FastAPI(
    title="Multi-Tenant Bookstore API",
    description="A production-grade multi-tenant REST API with tenant isolation, "
    "rate limiting, and admin capabilities.",
    version="1.0.0",
    lifespan=lifespan,
)

# Register custom exception handlers (403, 410, 429)
register_exception_handlers(app)

# Register middleware (LIFO order: last added = outermost = runs first)
# Request flow: CORS → TenantResolver → RateLimiter → Route
app.add_middleware(RateLimitMiddleware)       # inner — runs third
app.add_middleware(TenantResolverMiddleware)  # middle — runs second
app.add_middleware(                           # outer — runs first (handles preflight)
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Window", "Retry-After"],
)

# Register route handlers
app.include_router(books.router)
app.include_router(authors.router)
app.include_router(categories.router)
app.include_router(tenants.router)
app.include_router(admin.router)


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    Returns the status of the API and its dependencies.
    """
    # Check database
    try:
        async with engine.begin() as conn:
            await conn.execute(
                __import__("sqlalchemy").text("SELECT 1")
            )
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    # Check Redis
    try:
        await redis_pool.ping()
        redis_status = "healthy"
    except Exception:
        redis_status = "unhealthy"

    overall = "healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded"

    return {
        "status": overall,
        "dependencies": {
            "database": db_status,
            "redis": redis_status,
        },
    }
