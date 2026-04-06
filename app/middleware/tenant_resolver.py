"""
Tenant Resolution Middleware — the first line of defense for multi-tenancy.

HOW IT WORKS:
1. Every request (except public paths) must identify which tenant it belongs to
2. Tenant is resolved from X-Tenant-ID header OR subdomain (e.g., acme.bookstore.com)
3. The resolved tenant object is stored in request.state.tenant
4. Downstream code (routes, dependencies) can access it via request.state.tenant

MIDDLEWARE vs DEPENDENCY:
- Middleware runs on EVERY request (cross-cutting concern)
- Dependencies run only for specific routes
- Tenant resolution is cross-cutting → middleware is the right choice

CACHING:
- We cache tenant lookups in memory (dict with TTL) to avoid hitting the
  database on every single request. A 60-second cache means at most one
  DB query per tenant per minute.
"""

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from sqlalchemy import select

from app.database import async_session_factory
from app.models.tenant import Tenant


# Simple in-memory cache: {tenant_id_or_slug: (tenant_dict, timestamp)}
_tenant_cache: dict[str, tuple[dict, float]] = {}
CACHE_TTL_SECONDS = 60

# Paths that don't require tenant resolution
PUBLIC_PATHS = {
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}

# Path prefixes that don't require tenant resolution
PUBLIC_PREFIXES = (
    "/tenants",
    "/admin",
)


class TenantResolverMiddleware(BaseHTTPMiddleware):
    """
    Resolves the tenant for each request and stores it in request.state.

    Flow:
    1. Check if path is public → skip tenant resolution
    2. Extract tenant identifier from X-Tenant-ID header or subdomain
    3. Look up tenant in cache or database
    4. Validate tenant state (active? not deleted?)
    5. Store tenant in request.state.tenant
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # Step 1: Skip public paths
        path = request.url.path
        if path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES):
            return await call_next(request)

        # Step 2: Extract tenant identifier
        tenant_identifier = request.headers.get("X-Tenant-ID")

        # If no header, try subdomain (e.g., "acme.bookstore.com" → "acme")
        if not tenant_identifier:
            host = request.headers.get("host", "")
            parts = host.split(".")
            if len(parts) > 2:
                tenant_identifier = parts[0]  # subdomain

        if not tenant_identifier:
            return JSONResponse(
                status_code=403,
                content={"error": "forbidden", "detail": "Missing X-Tenant-ID header"},
            )

        # Step 3: Resolve tenant (cache → database)
        tenant = await self._resolve_tenant(tenant_identifier)

        if tenant is None:
            return JSONResponse(
                status_code=403,
                content={"error": "forbidden", "detail": "Invalid tenant identifier"},
            )

        # Step 4: Validate tenant state
        if not tenant["is_active"]:
            return JSONResponse(
                status_code=410,
                content={"error": "gone", "detail": f"Tenant '{tenant['name']}' has been deactivated"},
            )

        # Step 5: Store in request state for downstream access
        request.state.tenant = tenant

        return await call_next(request)

    async def _resolve_tenant(self, identifier: str) -> dict | None:
        """
        Look up a tenant by ID (UUID) or slug.
        Uses in-memory cache with TTL to minimize database queries.
        """
        # Check cache first
        cached = _tenant_cache.get(identifier)
        if cached:
            tenant_data, cached_at = cached
            if time.time() - cached_at < CACHE_TTL_SECONDS:
                return tenant_data

        # Cache miss or expired — query database
        async with async_session_factory() as session:
            # Determine if identifier is a UUID or slug
            try:
                tenant_uuid = uuid.UUID(identifier)
                stmt = select(Tenant).where(Tenant.id == tenant_uuid)
            except ValueError:
                # Not a valid UUID — treat as slug
                stmt = select(Tenant).where(Tenant.slug == identifier)

            result = await session.execute(stmt)
            tenant = result.scalar_one_or_none()

            if tenant is None:
                return None

            # Convert to dict for caching (avoid detached instance issues)
            tenant_data = {
                "id": tenant.id,
                "name": tenant.name,
                "slug": tenant.slug,
                "tier": tenant.tier,
                "api_key": tenant.api_key,
                "is_active": tenant.is_active,
            }

            # Cache the result
            _tenant_cache[identifier] = (tenant_data, time.time())
            return tenant_data
