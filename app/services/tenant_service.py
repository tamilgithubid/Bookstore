"""
Tenant service — handles tenant lifecycle (onboarding, offboarding).

ONBOARDING: Creates a tenant record, generates an API key, seeds default data.
OFFBOARDING: Soft-deletes the tenant (is_active=False, deleted_at=now).

WHY SOFT-DELETE?
- Data retention for compliance/audit requirements
- Ability to restore accidentally offboarded tenants
- Cascading hard delete is dangerous and irreversible
"""

import secrets
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.category import Category
from app.schemas.tenant import TenantCreate


async def create_tenant(session: AsyncSession, data: TenantCreate) -> Tenant:
    """
    Onboard a new tenant:
    1. Generate a cryptographically secure API key
    2. Create the tenant record
    3. Seed default data (a "General" category)
    4. Return the tenant (including the API key — only shown once!)
    """
    # Generate API key using secrets module (cryptographically secure)
    api_key = secrets.token_urlsafe(32)

    tenant = Tenant(
        name=data.name,
        slug=data.slug,
        tier=data.tier,
        api_key=api_key,
    )
    session.add(tenant)
    await session.flush()  # Get the tenant.id without committing

    # Seed default category for this tenant
    default_category = Category(
        tenant_id=tenant.id,
        name="General",
        description="Default category",
    )
    session.add(default_category)

    await session.commit()
    await session.refresh(tenant)
    return tenant


async def get_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    """Get a single tenant by ID (admin use)."""
    stmt = select(Tenant).where(Tenant.id == tenant_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_tenants(
    session: AsyncSession, offset: int = 0, limit: int = 20
) -> tuple[list[Tenant], int]:
    """List all tenants with pagination (admin use)."""
    count_stmt = select(func.count()).select_from(Tenant)
    total = (await session.execute(count_stmt)).scalar()

    stmt = select(Tenant).offset(offset).limit(limit).order_by(Tenant.created_at.desc())
    result = await session.execute(stmt)
    tenants = list(result.scalars().all())

    return tenants, total


async def deactivate_tenant(
    session: AsyncSession, tenant_id: uuid.UUID
) -> Tenant | None:
    """
    Offboard a tenant (soft-delete):
    1. Set is_active = False
    2. Set deleted_at = now
    3. Cascade: soft-delete doesn't cascade in DB — the tenant middleware
       blocks all requests for inactive tenants (returns 410 Gone)
    """
    tenant = await get_tenant(session, tenant_id)
    if tenant is None:
        return None

    tenant.is_active = False
    tenant.deleted_at = datetime.now(timezone.utc)

    await session.commit()
    await session.refresh(tenant)
    return tenant


async def get_tenant_stats(session: AsyncSession) -> dict:
    """Get aggregate statistics across all tenants."""
    from app.models.book import Book
    from app.models.author import Author

    total_tenants = (
        await session.execute(select(func.count()).select_from(Tenant))
    ).scalar()
    active_tenants = (
        await session.execute(
            select(func.count()).select_from(Tenant).where(Tenant.is_active == True)  # noqa: E712
        )
    ).scalar()
    total_books = (
        await session.execute(select(func.count()).select_from(Book))
    ).scalar()
    total_authors = (
        await session.execute(select(func.count()).select_from(Author))
    ).scalar()

    return {
        "total_tenants": total_tenants,
        "active_tenants": active_tenants,
        "inactive_tenants": total_tenants - active_tenants,
        "total_books": total_books,
        "total_authors": total_authors,
    }
