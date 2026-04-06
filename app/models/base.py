"""
TenantMixin — a reusable mixin for all tenant-scoped models.

WHY A MIXIN?
Instead of adding `tenant_id` to every model manually, this mixin provides it
once. Any model that inherits from TenantMixin gets:
  - A `tenant_id` UUID column with a foreign key to the tenants table
  - An index on tenant_id for fast lookups

This also enables the automatic tenant filtering in database.py —
the do_orm_execute event listener targets TenantMixin, so ALL models
inheriting from it get automatic WHERE tenant_id = X filtering.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


class TenantMixin:
    """Mixin that adds tenant_id to any model. Inherit alongside Base."""

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id"),
        nullable=False,
        index=True,
    )
