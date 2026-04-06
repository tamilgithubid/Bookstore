"""Pydantic schemas for Author."""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AuthorCreate(BaseModel):
    """Input for creating an author. tenant_id comes from middleware, NOT here."""

    name: str = Field(..., min_length=1, max_length=255, examples=["J.K. Rowling"])
    bio: Optional[str] = Field(default="", examples=["British author best known for Harry Potter"])


class AuthorResponse(BaseModel):
    """Output schema for author data."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    bio: Optional[str]
    created_at: datetime
    updated_at: datetime


class AuthorUpdate(BaseModel):
    """Partial update — only provided fields are changed."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    bio: Optional[str] = None
