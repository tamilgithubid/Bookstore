"""
Import all models here so that Base.metadata knows about all tables.

WHY THIS MATTERS:
Alembic reads Base.metadata to auto-generate migrations. If a model class
is never imported, its table won't appear in metadata, and Alembic will
skip it. This file ensures all models are discovered.
"""

from app.models.tenant import Tenant  # noqa: F401
from app.models.author import Author  # noqa: F401
from app.models.category import Category  # noqa: F401
from app.models.book import Book  # noqa: F401
