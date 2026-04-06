"""Category service — same pattern as book_service."""

import uuid

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate


async def create_category(
    session: AsyncSession, tenant_id: uuid.UUID, data: CategoryCreate
) -> Category:
    category = Category(
        tenant_id=tenant_id,
        name=data.name,
        description=data.description or "",
    )
    session.add(category)
    await session.commit()
    await session.refresh(category)
    return category


async def get_categories(
    session: AsyncSession, offset: int = 0, limit: int = 20
) -> tuple[list[Category], int]:
    count_stmt = select(func.count()).select_from(Category)
    total = (await session.execute(count_stmt)).scalar()

    stmt = select(Category).offset(offset).limit(limit).order_by(Category.created_at.desc())
    result = await session.execute(stmt)
    categories = list(result.scalars().all())

    return categories, total


async def get_category(session: AsyncSession, category_id: uuid.UUID) -> Category | None:
    stmt = select(Category).where(Category.id == category_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def update_category(
    session: AsyncSession, category_id: uuid.UUID, data: CategoryUpdate
) -> Category | None:
    category = await get_category(session, category_id)
    if category is None:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(category, field, value)

    await session.commit()
    await session.refresh(category)
    return category


async def delete_category(session: AsyncSession, category_id: uuid.UUID) -> bool:
    category = await get_category(session, category_id)
    if category is None:
        return False

    await session.delete(category)
    await session.commit()
    return True
