"""
Book service layer — business logic separated from HTTP handling.

WHY A SERVICE LAYER?
- Routes handle HTTP (parsing requests, returning responses)
- Services handle BUSINESS LOGIC (database operations, validation)
- This separation makes the code testable and reusable

NOTICE: No tenant_id filtering in queries!
The do_orm_execute event listener adds WHERE tenant_id = X automatically.
We only need to set tenant_id explicitly when CREATING new records.
"""

import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.book import Book
from app.schemas.book import BookCreate, BookUpdate


async def create_book(
    session: AsyncSession, tenant_id: uuid.UUID, data: BookCreate
) -> Book:
    """Create a new book for the given tenant."""
    book = Book(
        tenant_id=tenant_id,  # Explicitly set — this is the only place we mention tenant_id
        title=data.title,
        isbn=data.isbn,
        description=data.description,
        price=data.price,
        author_id=data.author_id,
        category_id=data.category_id,
    )
    session.add(book)
    await session.commit()
    await session.refresh(book)
    return book


async def get_books(
    session: AsyncSession, offset: int = 0, limit: int = 20
) -> tuple[list[Book], int]:
    """
    List books with pagination. Returns (books, total_count).
    No tenant filter here — the event listener handles it!
    """
    # Count total
    count_stmt = select(func.count()).select_from(Book)
    total = (await session.execute(count_stmt)).scalar()

    # Fetch page
    stmt = select(Book).offset(offset).limit(limit).order_by(Book.created_at.desc())
    result = await session.execute(stmt)
    books = list(result.scalars().all())

    return books, total


async def get_book(session: AsyncSession, book_id: uuid.UUID) -> Book | None:
    """
    Get a single book by ID.
    If the book belongs to a different tenant, the event listener's
    WHERE tenant_id = X filter will exclude it, returning None.
    This makes cross-tenant access impossible.
    """
    stmt = select(Book).where(Book.id == book_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_book(
    session: AsyncSession, book_id: uuid.UUID, data: BookUpdate
) -> Book | None:
    """Update a book. Returns None if book not found (or wrong tenant)."""
    book = await get_book(session, book_id)
    if book is None:
        return None

    # Only update fields that were actually provided
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(book, field, value)

    await session.commit()
    await session.refresh(book)
    return book


async def delete_book(session: AsyncSession, book_id: uuid.UUID) -> bool:
    """Delete a book. Returns False if not found (or wrong tenant)."""
    book = await get_book(session, book_id)
    if book is None:
        return False

    await session.delete(book)
    await session.commit()
    return True
