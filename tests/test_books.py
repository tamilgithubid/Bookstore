"""
Book CRUD tests — standard create/read/update/delete operations.
All tests operate within a single tenant.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_and_get_book(client: AsyncClient, tenant_a: dict):
    """Create a book, then retrieve it."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    # First create an author and category
    author = await client.post(
        "/authors/", json={"name": "Test Author"}, headers=headers
    )
    category = await client.post(
        "/categories/", json={"name": "Test Category"}, headers=headers
    )

    # Create a book
    book_data = {
        "title": "Test Book",
        "isbn": "1234567890123",
        "description": "A test book",
        "price": 29.99,
        "author_id": author.json()["id"],
        "category_id": category.json()["id"],
    }
    response = await client.post("/books/", json=book_data, headers=headers)
    assert response.status_code == 201
    book = response.json()
    assert book["title"] == "Test Book"
    assert book["tenant_id"] == str(tenant_a["id"])
    assert float(book["price"]) == 29.99

    # Retrieve by ID
    response = await client.get(f"/books/{book['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Test Book"


@pytest.mark.asyncio
async def test_list_books_with_pagination(client: AsyncClient, tenant_a: dict):
    """Create multiple books and verify pagination works."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    author = await client.post(
        "/authors/", json={"name": "Pagination Author"}, headers=headers
    )
    category = await client.post(
        "/categories/", json={"name": "Pagination Category"}, headers=headers
    )

    # Create 5 books
    for i in range(5):
        await client.post(
            "/books/",
            json={
                "title": f"Book {i}",
                "price": 10.00 + i,
                "author_id": author.json()["id"],
                "category_id": category.json()["id"],
            },
            headers=headers,
        )

    # Get first page (limit=2)
    response = await client.get("/books/?offset=0&limit=2", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] == 5

    # Get second page
    response = await client.get("/books/?offset=2&limit=2", headers=headers)
    assert len(response.json()["items"]) == 2


@pytest.mark.asyncio
async def test_update_book(client: AsyncClient, tenant_a: dict):
    """Update a book's title and price."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    author = await client.post(
        "/authors/", json={"name": "Update Author"}, headers=headers
    )
    category = await client.post(
        "/categories/", json={"name": "Update Category"}, headers=headers
    )

    # Create
    book = await client.post(
        "/books/",
        json={
            "title": "Original Title",
            "price": 19.99,
            "author_id": author.json()["id"],
            "category_id": category.json()["id"],
        },
        headers=headers,
    )
    book_id = book.json()["id"]

    # Update only title (partial update)
    response = await client.put(
        f"/books/{book_id}",
        json={"title": "Updated Title"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Title"
    assert float(response.json()["price"]) == 19.99  # unchanged


@pytest.mark.asyncio
async def test_delete_book(client: AsyncClient, tenant_a: dict):
    """Delete a book and verify it's gone."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    author = await client.post(
        "/authors/", json={"name": "Delete Author"}, headers=headers
    )
    category = await client.post(
        "/categories/", json={"name": "Delete Category"}, headers=headers
    )

    book = await client.post(
        "/books/",
        json={
            "title": "To Delete",
            "price": 9.99,
            "author_id": author.json()["id"],
            "category_id": category.json()["id"],
        },
        headers=headers,
    )
    book_id = book.json()["id"]

    # Delete
    response = await client.delete(f"/books/{book_id}", headers=headers)
    assert response.status_code == 204

    # Verify gone
    response = await client.get(f"/books/{book_id}", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_book_invalid_data_returns_422(client: AsyncClient, tenant_a: dict):
    """Missing required fields should return 422."""
    headers = {"X-Tenant-ID": str(tenant_a["id"])}

    # Missing price (required field)
    response = await client.post(
        "/books/",
        json={"title": "No Price Book"},
        headers=headers,
    )
    assert response.status_code == 422
