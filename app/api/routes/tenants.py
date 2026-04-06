"""
Tenant management routes — onboarding and offboarding.

These endpoints are for MANAGING tenants (creating/deleting them),
NOT for operating within a tenant. They are protected by the admin API key
and skip the tenant resolver middleware (no X-Tenant-ID needed).
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_session, require_admin
from app.schemas.tenant import TenantCreate, TenantResponse
from app.services import tenant_service

router = APIRouter(prefix="/tenants", tags=["Tenant Management"])


@router.post(
    "/",
    response_model=TenantResponse,
    status_code=201,
    dependencies=[Depends(require_admin)],
)
async def onboard_tenant(
    data: TenantCreate,
    session: AsyncSession = Depends(get_admin_session),
):
    """
    Onboard a new tenant.
    Creates the tenant, generates an API key, seeds default data.
    The API key is returned ONCE — store it securely!
    """
    tenant = await tenant_service.create_tenant(session, data)
    return tenant


@router.get(
    "/",
    response_model=dict,
    dependencies=[Depends(require_admin)],
)
async def list_tenants(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_admin_session),
):
    """List all tenants (admin only)."""
    tenants, total = await tenant_service.list_tenants(session, offset, limit)
    return {
        "items": [TenantResponse.model_validate(t) for t in tenants],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.get(
    "/{tenant_id}",
    response_model=TenantResponse,
    dependencies=[Depends(require_admin)],
)
async def get_tenant(
    tenant_id: uuid.UUID,
    session: AsyncSession = Depends(get_admin_session),
):
    """Get a specific tenant's details (admin only)."""
    tenant = await tenant_service.get_tenant(session, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant


@router.delete(
    "/{tenant_id}",
    response_model=TenantResponse,
    dependencies=[Depends(require_admin)],
)
async def offboard_tenant(
    tenant_id: uuid.UUID,
    session: AsyncSession = Depends(get_admin_session),
):
    """
    Offboard (soft-delete) a tenant.
    Sets is_active=False and deleted_at=now.
    Future requests with this tenant_id will return 410 Gone.
    """
    tenant = await tenant_service.deactivate_tenant(session, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant
