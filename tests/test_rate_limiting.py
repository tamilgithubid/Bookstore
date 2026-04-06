"""
Rate Limiting Tests.
Verify per-tenant rate limiting with Redis sliding window.
"""

import pytest
from httpx import AsyncClient

from app.config import settings


@pytest.mark.asyncio
async def test_free_tenant_rate_limited(client: AsyncClient, tenant_a: dict):
    """Free tier tenant should be rate limited at configured limit."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}
    limit = settings.DEFAULT_RATE_LIMIT_FREE

    # Send requests up to the limit
    for i in range(limit):
        response = await client.get("/authors/", headers=headers)
        assert response.status_code == 200, f"Request {i+1} failed unexpectedly"

    # The next request should be rate limited
    response = await client.get("/authors/", headers=headers)
    assert response.status_code == 429
    assert "Retry-After" in response.headers


@pytest.mark.asyncio
async def test_rate_limit_headers_present(client: AsyncClient, tenant_a: dict):
    """Successful requests should include rate limit headers."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    response = await client.get("/authors/", headers=headers)
    assert response.status_code == 200
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers


@pytest.mark.asyncio
async def test_different_tenants_have_independent_limits(
    client: AsyncClient, tenant_a: dict, tenant_b: dict
):
    """Exhausting Tenant A's limit should not affect Tenant B."""
    limit = settings.DEFAULT_RATE_LIMIT_FREE

    # Exhaust Tenant A's limit
    for _ in range(limit):
        await client.get(
            "/authors/", headers={"X-Tenant-ID": str(tenant_a["id"])}
        )

    # Tenant A is now rate limited
    response = await client.get(
        "/authors/", headers={"X-Tenant-ID": str(tenant_a["id"])}
    )
    assert response.status_code == 429

    # Tenant B should still work fine
    response = await client.get(
        "/authors/", headers={"X-Tenant-ID": str(tenant_b["id"])}
    )
    assert response.status_code == 200
