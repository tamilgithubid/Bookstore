"""
Pydantic schemas for Tenant — separate from SQLAlchemy models.

WHY SEPARATE SCHEMAS?
- SQLAlchemy models define the DATABASE structure (tables, columns, constraints)
- Pydantic schemas define the API CONTRACT (what clients send and receive)

Example: TenantCreate has name/slug/tier (what the client provides).
         TenantResponse has id/api_key/created_at (what the server returns).
         The client never sees internal fields like deleted_at.

from_attributes=True (Pydantic v2):
  Allows Pydantic to read directly from SQLAlchemy model instances.
  tenant_schema = TenantResponse.model_validate(tenant_db_object)
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TenantCreate(BaseModel):
    """Input schema for creating (onboarding) a new tenant."""

    name: str = Field(..., min_length=1, max_length=255, examples=["Acme Books"])
    slug: str = Field(
        ...,
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9-]+$",
        examples=["acme-books"],
        description="URL-safe identifier for subdomain resolution",
    )
    tier: str = Field(
        default="free",
        pattern=r"^(free|pro)$",
        examples=["free"],
        description="Pricing tier: 'free' (100 req/min) or 'pro' (1000 req/min)",
    )


class TenantResponse(BaseModel):
    """Output schema returned to the client after tenant operations."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    tier: str
    api_key: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TenantUpdate(BaseModel):
    """Input schema for updating tenant details. All fields optional."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    tier: Optional[str] = Field(None, pattern=r"^(free|pro)$")
