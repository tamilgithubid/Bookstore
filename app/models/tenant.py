"""
Tenant model — represents a company/organization using the bookstore.

KEY DESIGN DECISIONS:
- UUID primary key: prevents enumeration attacks (can't guess tenant_id=1, 2, 3)
- slug: used for subdomain-based tenant resolution (e.g., acme.bookstore.com)
- tier: determines rate limit quota (free=100 req/min, pro=1000 req/min)
- is_active + deleted_at: soft-delete pattern for offboarding
  (data retained for audit/compliance, but tenant can't make API calls)
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        # server_default uses PostgreSQL's built-in UUID generator
        server_default=func.gen_random_uuid(),
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    tier: Mapped[str] = mapped_column(
        String(20), nullable=False, default="free"
    )  # "free" or "pro"
    api_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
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

    def __repr__(self) -> str:
        return f"<Tenant(name={self.name!r}, tier={self.tier!r}, active={self.is_active})>"
