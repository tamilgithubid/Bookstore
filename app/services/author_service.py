"""Author service — same pattern as book_service."""

import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.author import Author
from app.schemas.author import AuthorCreate, AuthorUpdate


async def create_author(
    session: AsyncSession, tenant_id: uuid.UUID, data: AuthorCreate
) -> Author:
    author = Author(
        tenant_id=tenant_id,
        name=data.name,
        bio=data.bio or "",
    )
    session.add(author)
    await session.commit()
    await session.refresh(author)
    return author


async def get_authors(
    session: AsyncSession, offset: int = 0, limit: int = 20
) -> tuple[list[Author], int]:
    count_stmt = select(func.count()).select_from(Author)
    total = (await session.execute(count_stmt)).scalar()

    stmt = select(Author).offset(offset).limit(limit).order_by(Author.created_at.desc())
    result = await session.execute(stmt)
    authors = list(result.scalars().all())

    return authors, total


async def get_author(session: AsyncSession, author_id: uuid.UUID) -> Author | None:
    stmt = select(Author).where(Author.id == author_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_author(
    session: AsyncSession, author_id: uuid.UUID, data: AuthorUpdate
) -> Author | None:
    author = await get_author(session, author_id)
    if author is None:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(author, field, value)

    await session.commit()
    await session.refresh(author)
    return author


async def delete_author(session: AsyncSession, author_id: uuid.UUID) -> bool:
    author = await get_author(session, author_id)
    if author is None:
        return False

    await session.delete(author)
    await session.commit()
    return True
