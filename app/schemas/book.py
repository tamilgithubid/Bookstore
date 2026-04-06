"""Pydantic schemas for Book."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.author import AuthorResponse
from app.schemas.category import CategoryResponse


class BookCreate(BaseModel):
    """
    Input for creating a book.
    Note: tenant_id is NOT here — it comes from the middleware/session.
    The client only provides the book's actual data.
    """

    title: str = Field(..., min_length=1, max_length=500, examples=["The Great Gatsby"])
    isbn: Optional[str] = Field(None, max_length=13, examples=["9780743273565"])
    description: Optional[str] = Field(default="", examples=["A novel by F. Scott Fitzgerald"])
    price: Decimal = Field(..., gt=0, decimal_places=2, examples=[29.99])
    author_id: uuid.UUID
    category_id: uuid.UUID


class BookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    title: str
    isbn: Optional[str]
    description: Optional[str]
    price: Decimal
    author_id: uuid.UUID
    category_id: uuid.UUID
    author: Optional[AuthorResponse] = None
    category: Optional[CategoryResponse] = None
    created_at: datetime
    updated_at: datetime


class BookUpdate(BaseModel):
    """Partial update — only provided fields are changed."""

    title: Optional[str] = Field(None, min_length=1, max_length=500)
    isbn: Optional[str] = Field(None, max_length=13)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    author_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
