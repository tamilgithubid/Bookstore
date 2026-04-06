"""
Custom exceptions and FastAPI exception handlers.

Each exception maps to a specific HTTP status code:
- TenantNotFoundError → 403 (not 404, to avoid leaking which tenant IDs exist)
- TenantExpiredError → 410 Gone (tenant was offboarded)
- RateLimitExceededError → 429 Too Many Requests (with Retry-After header)
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class TenantNotFoundError(Exception):
    """Raised when X-Tenant-ID header is missing or tenant doesn't exist."""

    def __init__(self, message: str = "Invalid or missing tenant"):
        self.message = message


class TenantExpiredError(Exception):
    """Raised when tenant has been offboarded (soft-deleted)."""

    def __init__(self, tenant_name: str = ""):
        self.message = f"Tenant '{tenant_name}' has been deactivated" if tenant_name else "Tenant has been deactivated"


class RateLimitExceededError(Exception):
    """Raised when tenant exceeds their rate limit quota."""

    def __init__(self, retry_after: int = 60):
        self.retry_after = retry_after
        self.message = f"Rate limit exceeded. Retry after {retry_after} seconds."


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register all custom exception handlers on the FastAPI app.
    Call this once in main.py during app creation.
    """

    @app.exception_handler(TenantNotFoundError)
    async def tenant_not_found_handler(request: Request, exc: TenantNotFoundError):
        return JSONResponse(
            status_code=403,
            content={
                "error": "forbidden",
                "detail": exc.message,
            },
        )

    @app.exception_handler(TenantExpiredError)
    async def tenant_expired_handler(request: Request, exc: TenantExpiredError):
        return JSONResponse(
            status_code=410,
            content={
                "error": "gone",
                "detail": exc.message,
            },
        )

    @app.exception_handler(RateLimitExceededError)
    async def rate_limit_handler(request: Request, exc: RateLimitExceededError):
        return JSONResponse(
            status_code=429,
            content={
                "error": "too_many_requests",
                "detail": exc.message,
            },
            headers={"Retry-After": str(exc.retry_after)},
        )
