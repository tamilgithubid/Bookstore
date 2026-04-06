"""
Super-admin routes — cross-tenant access.

These endpoints use get_admin_session which sets skip_tenant_filter=True,
allowing queries across ALL tenants. Protected by X-Admin-Key header.
"""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_admin_session, require_admin
from app.models.book import Book
from app.models.author import Author
from app.schemas.book import BookResponse
from app.schemas.author import AuthorResponse
from app.services import tenant_service

router = APIRouter(prefix="/admin", tags=["Super Admin"])


@router.get(
    "/books",
    response_model=dict,
    dependencies=[Depends(require_admin)],
)
async def list_all_books(
    search: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_admin_session),
):
    """
    List books across ALL tenants (super-admin only).
    The admin session bypasses tenant filtering, so all books are visible.
    Each result includes tenant_id so the admin knows which tenant owns it.
    """
    stmt = select(Book)
    if search:
        stmt = stmt.where(Book.title.ilike(f"%{search}%"))
    stmt = stmt.offset(offset).limit(limit).order_by(Book.created_at.desc())

    result = await session.execute(stmt)
    books = list(result.scalars().all())

    return {
        "items": [BookResponse.model_validate(b) for b in books],
        "offset": offset,
        "limit": limit,
    }


@router.get(
    "/authors",
    response_model=dict,
    dependencies=[Depends(require_admin)],
)
async def list_all_authors(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_admin_session),
):
    """List authors across ALL tenants."""
    stmt = select(Author).offset(offset).limit(limit).order_by(Author.created_at.desc())
    result = await session.execute(stmt)
    authors = list(result.scalars().all())

    return {
        "items": [AuthorResponse.model_validate(a) for a in authors],
        "offset": offset,
        "limit": limit,
    }


@router.get(
    "/stats",
    response_model=dict,
    dependencies=[Depends(require_admin)],
)
async def get_stats(
    session: AsyncSession = Depends(get_admin_session),
):
    """Get aggregate statistics across all tenants."""
    return await tenant_service.get_tenant_stats(session)
