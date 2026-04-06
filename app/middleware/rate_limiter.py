"""
Rate Limiting Middleware.

Runs AFTER TenantResolverMiddleware (which sets request.state.tenant).
Checks the tenant's rate limit using the Redis sliding window algorithm.

If the tenant exceeds their quota:
- Returns 429 Too Many Requests
- Includes Retry-After header (seconds until the client can retry)
- Includes X-RateLimit-* headers for transparency

MIDDLEWARE ORDER (critical):
In main.py, TenantResolver is added LAST (so it's outermost = runs first).
RateLimiter is added BEFORE TenantResolver (so it's inner = runs second).
This ensures request.state.tenant exists when RateLimiter runs.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.database import redis_pool
from app.services.rate_limiter import RedisRateLimiter

# Paths that skip rate limiting
SKIP_PATHS = {
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}

SKIP_PREFIXES = (
    "/tenants",
    "/admin",
)

# Create rate limiter instance
_rate_limiter = RedisRateLimiter(redis_pool)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Per-tenant rate limiting middleware.
    Each tenant has an independent rate limit based on their tier.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # Skip rate limiting for public/admin paths
        if path in SKIP_PATHS or path.startswith(SKIP_PREFIXES):
            return await call_next(request)

        # Get tenant from request state (set by TenantResolverMiddleware)
        tenant = getattr(request.state, "tenant", None)
        if tenant is None:
            # No tenant resolved — skip rate limiting (will fail at route level)
            return await call_next(request)

        # Check rate limit
        result = await _rate_limiter.check_rate_limit(
            tenant_id=str(tenant["id"]),
            tier=tenant["tier"],
        )

        if not result.allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "too_many_requests",
                    "detail": f"Rate limit exceeded. Retry after {result.retry_after} seconds.",
                },
                headers={"Retry-After": str(result.retry_after)},
            )

        # Proceed with the request
        response = await call_next(request)

        # Add rate limit headers for client transparency
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(
            result.limit - result.current_count
        )
        response.headers["X-RateLimit-Window"] = "60s"

        return response
