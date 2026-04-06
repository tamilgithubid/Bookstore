"""Category routes — CRUD endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_session, get_current_tenant
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.services import category_service

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("/", response_model=CategoryResponse, status_code=201)
async def create_category(
    data: CategoryCreate,
    tenant: dict = Depends(get_current_tenant),
    session: AsyncSession = Depends(get_tenant_session),
):
    category = await category_service.create_category(session, tenant["id"], data)
    return category


@router.get("/", response_model=dict)
async def list_categories(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_tenant_session),
):
    categories, total = await category_service.get_categories(session, offset, limit)
    return {
        "items": [CategoryResponse.model_validate(c) for c in categories],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    category = await category_service.get_category(session, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    session: AsyncSession = Depends(get_tenant_session),
):
    category = await category_service.update_category(session, category_id, data)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.delete("/{category_id}", status_code=204)
async def delete_category(
    category_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    deleted = await category_service.delete_category(session, category_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
