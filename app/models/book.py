"""
Book model — tenant-scoped.

Each book belongs to one tenant, one author, and one category.
The composite index on (tenant_id, title) speeds up the most common
query pattern: "list all books for this tenant, optionally filtered by title."
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, String, Text, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TenantMixin


class Book(TenantMixin, Base):
    __tablename__ = "books"

    __table_args__ = (
        Index("ix_books_tenant_title", "tenant_id", "title"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    isbn: Mapped[str] = mapped_column(String(13), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True, default="")
    # Numeric(10, 2) = up to 99999999.99 — precise for currency (never use float!)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Foreign keys to author and category (within the same tenant)
    author_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("authors.id"),
        nullable=False,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships — for convenient access (book.author.name)
    author = relationship("Author", lazy="selectin")
    category = relationship("Category", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Book(title={self.title!r}, price={self.price})>"
