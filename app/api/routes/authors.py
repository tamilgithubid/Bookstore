"""Author routes — CRUD endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_session, get_current_tenant
from app.schemas.author import AuthorCreate, AuthorResponse, AuthorUpdate
from app.services import author_service

router = APIRouter(prefix="/authors", tags=["Authors"])


@router.post("/", response_model=AuthorResponse, status_code=201)
async def create_author(
    data: AuthorCreate,
    tenant: dict = Depends(get_current_tenant),
    session: AsyncSession = Depends(get_tenant_session),
):
    author = await author_service.create_author(session, tenant["id"], data)
    return author


@router.get("/", response_model=dict)
async def list_authors(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_tenant_session),
):
    authors, total = await author_service.get_authors(session, offset, limit)
    return {
        "items": [AuthorResponse.model_validate(a) for a in authors],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.get("/{author_id}", response_model=AuthorResponse)
async def get_author(
    author_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    author = await author_service.get_author(session, author_id)
    if author is None:
        raise HTTPException(status_code=404, detail="Author not found")
    return author


@router.put("/{author_id}", response_model=AuthorResponse)
async def update_author(
    author_id: uuid.UUID,
    data: AuthorUpdate,
    session: AsyncSession = Depends(get_tenant_session),
):
    author = await author_service.update_author(session, author_id, data)
    if author is None:
        raise HTTPException(status_code=404, detail="Author not found")
    return author


@router.delete("/{author_id}", status_code=204)
async def delete_author(
    author_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    deleted = await author_service.delete_author(session, author_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Author not found")
