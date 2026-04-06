"""
FastAPI dependency injection hub.

This file connects three layers:
1. Middleware (request.state.tenant — set by TenantResolverMiddleware)
2. Database (AsyncSession — from session factory)
3. Routes (receive a properly configured session via Depends())

KEY DEPENDENCIES:
- get_tenant_session: Session with tenant_id set → auto-filters all queries
- get_admin_session: Session with skip_tenant_filter=True → sees ALL data
- get_current_tenant: Returns the resolved tenant dict from middleware
"""

from fastapi import Depends, Header, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db_session


async def get_current_tenant(
    request: Request,
    x_tenant_id: str = Header(
        ...,
        description="UUID of the tenant. Required for all tenant-scoped endpoints.",
        examples=["99b3babb-dbe9-4b64-bfd7-f3aa0986f18f"],
    ),
) -> dict:
    """
    Extract the resolved tenant from request state.
    The tenant was placed there by TenantResolverMiddleware.
    The x_tenant_id Header param makes it visible in Swagger UI.
    """
    tenant = getattr(request.state, "tenant", None)
    if tenant is None:
        raise HTTPException(status_code=403, detail="No tenant in request state")
    return tenant


async def get_tenant_session(
    tenant: dict = Depends(get_current_tenant),
    session: AsyncSession = Depends(get_db_session),
) -> AsyncSession:
    """
    Provides a tenant-scoped database session.

    Sets session.info["tenant_id"] so that the do_orm_execute event listener
    automatically adds WHERE tenant_id = X to every query.

    Uses Depends(get_current_tenant) so the X-Tenant-ID header
    shows up in Swagger UI for ALL endpoints using this dependency.
    """
    session.info["tenant_id"] = tenant["id"]
    yield session


async def get_admin_session(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncSession:
    """
    Provides an admin session that bypasses tenant filtering.

    Sets session.info["skip_tenant_filter"] = True so the do_orm_execute
    event listener skips the with_loader_criteria call.

    Used ONLY by super-admin endpoints that need to see all tenants' data.
    """
    session.info["skip_tenant_filter"] = True
    yield session


async def require_admin(
    x_admin_key: str = Header(
        ...,
        description="Admin API key for super-admin endpoints.",
        examples=["super-secret-admin-key-change-in-production"],
    ),
) -> None:
    """
    Dependency that verifies the request has a valid admin API key.
    Protected endpoints use: Depends(require_admin)
    """
    if not x_admin_key or x_admin_key != settings.ADMIN_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing admin API key",
        )
