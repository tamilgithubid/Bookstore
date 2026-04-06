"""
Book routes — CRUD endpoints for books.

NOTICE: Zero tenant filtering logic in this file!
The tenant_id is:
- Set automatically on queries via the do_orm_execute event listener
- Set explicitly on creation via the service layer
- Never visible to the route handler for filtering purposes
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tenant_session, get_current_tenant
from app.schemas.book import BookCreate, BookResponse, BookUpdate
from app.services import book_service

router = APIRouter(prefix="/books", tags=["Books"])


@router.post("/", response_model=BookResponse, status_code=201)
async def create_book(
    data: BookCreate,
    tenant: dict = Depends(get_current_tenant),
    session: AsyncSession = Depends(get_tenant_session),
):
    """Create a new book for the current tenant."""
    book = await book_service.create_book(session, tenant["id"], data)
    return book


@router.get("/", response_model=dict)
async def list_books(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_tenant_session),
):
    """List books for the current tenant with pagination."""
    books, total = await book_service.get_books(session, offset, limit)
    return {
        "items": [BookResponse.model_validate(b) for b in books],
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.get("/{book_id}", response_model=BookResponse)
async def get_book(
    book_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    """
    Get a book by ID.
    Returns 404 if not found OR if the book belongs to a different tenant
    (the auto-filter makes them indistinguishable — by design).
    """
    book = await book_service.get_book(session, book_id)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.put("/{book_id}", response_model=BookResponse)
async def update_book(
    book_id: uuid.UUID,
    data: BookUpdate,
    session: AsyncSession = Depends(get_tenant_session),
):
    """Update a book. Only provided fields are changed."""
    book = await book_service.update_book(session, book_id, data)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.delete("/{book_id}", status_code=204)
async def delete_book(
    book_id: uuid.UUID,
    session: AsyncSession = Depends(get_tenant_session),
):
    """Delete a book."""
    deleted = await book_service.delete_book(session, book_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Book not found")
