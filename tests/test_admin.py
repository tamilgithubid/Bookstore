"""
Admin endpoint tests.
Verify super-admin can see all data and non-admins are blocked.
"""

import pytest
from httpx import AsyncClient

from app.config import settings

ADMIN_HEADERS = {"X-Admin-Key": settings.ADMIN_API_KEY}


@pytest.mark.asyncio
async def test_admin_can_onboard_tenant(client: AsyncClient):
    """Admin can create a new tenant via POST /tenants/."""
    response = await client.post(
        "/tenants/",
        json={"name": "New Tenant", "slug": "new-tenant", "tier": "pro"},
        headers=ADMIN_HEADERS,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "New Tenant"
    assert data["tier"] == "pro"
    assert "api_key" in data
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_admin_can_list_all_books_across_tenants(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Admin should see books from all tenants."""
    # Create author + category + book for each tenant
    for tenant in [tenant_a, tenant_b]:
        headers = {"X-Tenant-ID": str(tenant["id"])}
        author = await client.post(
            "/authors/", json={"name": f"Author {tenant['name']}"}, headers=headers
        )
        category = await client.post(
            "/categories/", json={"name": f"Cat {tenant['name']}"}, headers=headers
        )
        await client.post(
            "/books/",
            json={
                "title": f"Book by {tenant['name']}",
                "price": 10.00,
                "author_id": author.json()["id"],
                "category_id": category.json()["id"],
            },
            headers=headers,
        )

    # Admin sees all books
    response = await client.get("/admin/books", headers=ADMIN_HEADERS)
    assert response.status_code == 200
    books = response.json()["items"]
    # Should see books from both tenants
    tenant_ids = {b["tenant_id"] for b in books}
    assert str(tenant_a["id"]) in tenant_ids
    assert str(tenant_b["id"]) in tenant_ids


@pytest.mark.asyncio
async def test_admin_can_get_stats(client: AsyncClient, tenant_a: dict):
    """Admin stats endpoint should return aggregate data."""
    response = await client.get("/admin/stats", headers=ADMIN_HEADERS)
    assert response.status_code == 200
    stats = response.json()
    assert "total_tenants" in stats
    assert "active_tenants" in stats
    assert "total_books" in stats


@pytest.mark.asyncio
async def test_non_admin_cannot_access_admin_routes(client: AsyncClient):
    """Requests without admin key should be rejected (422 missing header or 403 wrong key)."""
    response = await client.get("/admin/books")
    assert response.status_code == 422  # missing required X-Admin-Key header

    response = await client.get(
        "/admin/books", headers={"X-Admin-Key": "wrong-key"}
    )
    assert response.status_code == 403  # wrong key


@pytest.mark.asyncio
async def test_non_admin_cannot_onboard_tenant(client: AsyncClient):
    """Non-admins cannot create tenants."""
    response = await client.post(
        "/tenants/",
        json={"name": "Hacker Tenant", "slug": "hacker", "tier": "free"},
    )
    assert response.status_code == 422  # missing required X-Admin-Key header
