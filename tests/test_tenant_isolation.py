"""
Tenant Isolation Tests — THE MOST IMPORTANT TESTS.

These prove that cross-tenant data leakage is impossible:
- Tenant A cannot see Tenant B's data
- Tenant A cannot access Tenant B's records by ID
- Missing/invalid tenant headers are rejected
- Deleted tenants get 410 Gone
"""

import uuid

import pytest
from httpx import AsyncClient

from app.config import settings
from app.middleware.tenant_resolver import _tenant_cache

ADMIN_HEADERS = {"X-Admin-Key": settings.ADMIN_API_KEY}


@pytest.mark.asyncio
async def test_missing_tenant_header_returns_403(client: AsyncClient):
    """Requests without X-Tenant-ID must be rejected."""
    response = await client.get("/books/")
    assert response.status_code == 403
    assert "missing" in response.json()["detail"].lower() or "invalid" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_invalid_tenant_id_returns_403(client: AsyncClient):
    """Requests with a non-existent tenant ID must be rejected."""
    fake_id = str(uuid.uuid4())
    response = await client.get("/books/", headers={"X-Tenant-ID": fake_id})
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_tenant_a_cannot_see_tenant_b_authors(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Create an author in Tenant A, verify Tenant B cannot see it."""
    # Create author as Tenant A
    response = await client.post(
        "/authors/",
        json={"name": "Author for A"},
        headers={"X-Tenant-ID": str(tenant_a["id"])},
    )
    assert response.status_code == 201
    author_a_id = response.json()["id"]

    # List authors as Tenant B — should see nothing
    response = await client.get(
        "/authors/",
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    assert response.status_code == 200
    author_ids = [a["id"] for a in response.json()["items"]]
    assert author_a_id not in author_ids


@pytest.mark.asyncio
async def test_tenant_a_cannot_fetch_tenant_b_book_by_id(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Even with the exact book ID, Tenant A cannot access Tenant B's book."""
    # Create author and category for Tenant B
    author_resp = await client.post(
        "/authors/",
        json={"name": "B Author"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    cat_resp = await client.post(
        "/categories/",
        json={"name": "B Category"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )

    # Create book for Tenant B
    book_resp = await client.post(
        "/books/",
        json={
            "title": "Secret Book",
            "price": 29.99,
            "author_id": author_resp.json()["id"],
            "category_id": cat_resp.json()["id"],
        },
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    assert book_resp.status_code == 201
    book_b_id = book_resp.json()["id"]

    # Try to access Tenant B's book as Tenant A — should get 404
    response = await client.get(
        f"/books/{book_b_id}",
        headers={"X-Tenant-ID": str(tenant_a["id"])},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_tenant_a_cannot_update_tenant_b_book(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Tenant A cannot modify Tenant B's book."""
    # Create author and category for Tenant B
    author_resp = await client.post(
        "/authors/",
        json={"name": "B Author 2"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    cat_resp = await client.post(
        "/categories/",
        json={"name": "B Category 2"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )

    # Create book for Tenant B
    book_resp = await client.post(
        "/books/",
        json={
            "title": "Protected Book",
            "price": 19.99,
            "author_id": author_resp.json()["id"],
            "category_id": cat_resp.json()["id"],
        },
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    book_b_id = book_resp.json()["id"]

    # Try to update as Tenant A — should get 404
    response = await client.put(
        f"/books/{book_b_id}",
        json={"title": "Hacked Title"},
        headers={"X-Tenant-ID": str(tenant_a["id"])},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_tenant_a_cannot_delete_tenant_b_book(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Tenant A cannot delete Tenant B's book."""
    # Create author and category for Tenant B
    author_resp = await client.post(
        "/authors/",
        json={"name": "B Author 3"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    cat_resp = await client.post(
        "/categories/",
        json={"name": "B Category 3"},
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )

    # Create book for Tenant B
    book_resp = await client.post(
        "/books/",
        json={
            "title": "Cannot Delete",
            "price": 39.99,
            "author_id": author_resp.json()["id"],
            "category_id": cat_resp.json()["id"],
        },
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    book_b_id = book_resp.json()["id"]

    # Try to delete as Tenant A — should get 404
    response = await client.delete(
        f"/books/{book_b_id}",
        headers={"X-Tenant-ID": str(tenant_a["id"])},
    )
    assert response.status_code == 404

    # Verify book still exists for Tenant B
    response = await client.get(
        f"/books/{book_b_id}",
        headers={"X-Tenant-ID": str(tenant_b["id"])},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_deleted_tenant_returns_410(
    client: AsyncClient, tenant_a: dict
):
    """After offboarding, the tenant should get 410 Gone."""
    # Offboard tenant A
    response = await client.delete(
        f"/tenants/{tenant_a['id']}",
        headers=ADMIN_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False

    # Clear tenant cache so the middleware re-queries the database
    _tenant_cache.clear()

    # Try to use the offboarded tenant — should get 410
    response = await client.get(
        "/books/",
        headers={"X-Tenant-ID": str(tenant_a["id"])},
    )
    assert response.status_code == 410
