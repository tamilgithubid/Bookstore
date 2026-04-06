# Multi-Tenant Bookstore API -- Complete Documentation & Interview Preparation Guide

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Project Structure](#2-project-structure)
3. [Setup & Installation](#3-setup--installation)
4. [Connection Details](#4-connection-details)
5. [Architecture Deep Dive](#5-architecture-deep-dive)
6. [API Reference](#6-api-reference)
7. [Database Schema](#7-database-schema)
8. [Testing Guide](#8-testing-guide)
9. [CLI Commands Reference](#9-cli-commands-reference)
10. [Interview Preparation](#10-interview-preparation)
11. [Troubleshooting](#11-troubleshooting)

---

## 1. Project Overview

### What Is This Project?

A **production-grade multi-tenant REST API** for managing bookstores. Multiple organizations (tenants) share a single application and database, but each tenant's data is completely isolated from every other tenant. Think of it as Shopify for bookstores: one codebase, one database, many independent stores.

### Architecture: Row-Level Multi-Tenancy

This project implements the **row-level multi-tenancy** pattern. Every tenant-scoped table (books, authors, categories) has a `tenant_id` column. A SQLAlchemy event listener automatically injects `WHERE tenant_id = X` into every ORM query, making cross-tenant data leakage architecturally impossible without explicit admin bypass.

### Tech Stack

| Technology | Version | Why It Was Chosen |
|---|---|---|
| **FastAPI** | 0.115.12 | Async-native Python web framework. Built-in OpenAPI docs, dependency injection, type validation via Pydantic. Fastest Python framework for I/O-bound workloads. |
| **SQLAlchemy** | 2.0.49 (async) | The industry-standard Python ORM. Version 2.0 introduced native async support. The `do_orm_execute` event listener enables automatic tenant filtering at the ORM layer. |
| **asyncpg** | 0.30.0 | The fastest PostgreSQL driver for Python. Written in C/Cython, supports binary protocol for zero-copy data transfer. Required by SQLAlchemy's async engine. |
| **PostgreSQL** | 16 (Alpine) | Enterprise-grade relational database. Native UUID support (`gen_random_uuid()`), advanced indexing (composite indexes), and ACID guarantees for tenant data isolation. |
| **Redis** | 7 (Alpine) | In-memory data store for rate limiting. Sorted sets enable sliding-window rate limiting. Lua scripting provides atomic operations. Sub-millisecond latency. |
| **Pydantic** / **pydantic-settings** | 2.9.1 | Type-safe configuration and request/response validation. `BaseSettings` loads from `.env` with type coercion. Schemas define the API contract separately from database models. |
| **Alembic** | 1.15.2 | Database migration tool for SQLAlchemy. Supports async engines. Auto-generates migrations by comparing model metadata against the live database schema. |
| **Uvicorn** | 0.34.2 | ASGI server that runs FastAPI. Supports hot-reload in development. Backed by `uvloop` (C-based event loop) for production performance. |
| **pytest** + **pytest-asyncio** | 8.3.5 / 0.26.0 | Testing framework with native async test support. `asyncio_mode = auto` means no `@pytest.mark.asyncio` boilerplate (though the project uses it explicitly for clarity). |
| **httpx** | 0.28.1 | Async HTTP client used in tests. `ASGITransport` allows testing FastAPI without starting a real server -- tests run in-process, making them fast and deterministic. |
| **Docker** / **Docker Compose** | Latest | Containerization for PostgreSQL, Redis, and the API. Health checks ensure services start in the correct order. Volume mounts enable live-reload in development. |

---

## 2. Project Structure

```
multi-tenant-bookstore/
|
|-- app/                            # Application source code
|   |-- __init__.py                 # Package marker
|   |-- main.py                     # FastAPI app entry point, lifespan events, middleware registration
|   |-- config.py                   # Pydantic BaseSettings -- all environment variables
|   |-- database.py                 # Async engine, session factory, Base model, tenant filter event listener, Redis pool
|   |
|   |-- models/                     # SQLAlchemy ORM models (database tables)
|   |   |-- __init__.py             # Imports all models so Base.metadata discovers them
|   |   |-- base.py                 # TenantMixin -- adds tenant_id column to any model
|   |   |-- tenant.py               # Tenant model (id, name, slug, tier, api_key, is_active, deleted_at)
|   |   |-- book.py                 # Book model (tenant-scoped, belongs to author + category)
|   |   |-- author.py               # Author model (tenant-scoped)
|   |   |-- category.py             # Category model (tenant-scoped)
|   |
|   |-- schemas/                    # Pydantic schemas (API request/response contracts)
|   |   |-- __init__.py             # Package marker
|   |   |-- tenant.py               # TenantCreate, TenantResponse, TenantUpdate
|   |   |-- book.py                 # BookCreate, BookResponse, BookUpdate
|   |   |-- author.py               # AuthorCreate, AuthorResponse, AuthorUpdate
|   |   |-- category.py             # CategoryCreate, CategoryResponse, CategoryUpdate
|   |
|   |-- middleware/                  # Starlette middleware (runs on every request)
|   |   |-- __init__.py             # Package marker
|   |   |-- tenant_resolver.py      # Resolves tenant from X-Tenant-ID header or subdomain
|   |   |-- rate_limiter.py         # Per-tenant rate limiting using Redis sliding window
|   |
|   |-- services/                   # Business logic layer (separated from HTTP handling)
|   |   |-- __init__.py             # Package marker
|   |   |-- tenant_service.py       # Tenant onboarding, offboarding, stats
|   |   |-- book_service.py         # Book CRUD operations
|   |   |-- author_service.py       # Author CRUD operations
|   |   |-- category_service.py     # Category CRUD operations
|   |   |-- rate_limiter.py         # Redis sliding window algorithm + Lua script
|   |
|   |-- api/                        # FastAPI route handlers and dependencies
|   |   |-- __init__.py             # Package marker
|   |   |-- deps.py                 # Dependency injection: get_tenant_session, get_admin_session, require_admin
|   |   |-- routes/
|   |       |-- __init__.py         # Package marker
|   |       |-- books.py            # POST/GET/PUT/DELETE /books
|   |       |-- authors.py          # POST/GET/PUT/DELETE /authors
|   |       |-- categories.py       # POST/GET/PUT/DELETE /categories
|   |       |-- tenants.py          # POST/GET/DELETE /tenants (admin-only)
|   |       |-- admin.py            # GET /admin/books, /admin/authors, /admin/stats (super-admin)
|   |
|   |-- core/                       # Cross-cutting concerns
|       |-- __init__.py             # Package marker
|       |-- exceptions.py           # Custom exceptions (TenantNotFoundError, RateLimitExceededError, etc.)
|
|-- tests/                          # Test suite
|   |-- __init__.py                 # Package marker
|   |-- conftest.py                 # Fixtures: test DB, test client, tenant factories, Redis cleanup
|   |-- test_books.py               # Book CRUD tests
|   |-- test_tenant_isolation.py    # Cross-tenant data leakage prevention tests (MOST IMPORTANT)
|   |-- test_rate_limiting.py       # Rate limit enforcement tests
|   |-- test_admin.py               # Admin endpoint access control tests
|
|-- alembic/                        # Database migrations
|   |-- env.py                      # Async migration runner, imports all models
|   |-- script.py.mako              # Migration file template
|   |-- versions/
|       |-- 4a05880daf62_initial_schema_...py  # Initial migration: all 4 tables
|
|-- alembic.ini                     # Alembic configuration
|-- docker-compose.yml              # PostgreSQL 16, Redis 7, FastAPI app containers
|-- Dockerfile                      # Python 3.12-slim, layer-cached dependency install
|-- requirements.txt                # All Python dependencies with pinned versions
|-- pytest.ini                      # pytest config: asyncio_mode=auto, testpaths=tests
|-- .env                            # Environment variables (local development)
|-- .env.example                    # Template for .env (safe to commit)
|-- .gitignore                      # Ignores __pycache__, .env, .venv, .pytest_cache
```

---

## 3. Setup & Installation

### Prerequisites

- Python 3.12+
- PostgreSQL 16+
- Redis 7+
- Docker & Docker Compose (optional, for containerized setup)

### Option A: Local Development Setup

```bash
# 1. Clone the repository
git clone <repository-url>
cd multi-tenant-bookstore

# 2. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env if your PostgreSQL/Redis settings differ from defaults

# 5. Start PostgreSQL and Redis (if not using Docker)
# Ensure PostgreSQL is running on localhost:5432
# Ensure Redis is running on localhost:6379

# 6. Create the database
createdb bookstore_db

# 7. Run database migrations
alembic upgrade head

# 8. Start the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option B: Docker Setup (Recommended)

```bash
# 1. Clone the repository
git clone <repository-url>
cd multi-tenant-bookstore

# 2. Build and start all services
docker-compose up --build

# This starts:
#   - PostgreSQL on port 5433 (mapped from container's 5432)
#   - Redis on port 6379
#   - FastAPI app on port 8000 (with live reload)

# 3. In a separate terminal, run migrations
docker-compose exec api alembic upgrade head
```

### Environment Variables Explanation

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://bookstore:bookstore123@localhost:5432/bookstore_db` | Async PostgreSQL connection string. Uses `asyncpg` driver for SQLAlchemy async engine. |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string. Database 0 is used for rate limiting sorted sets. |
| `ADMIN_API_KEY` | `super-secret-admin-key-change-in-production` | API key required for super-admin endpoints (`/tenants/*`, `/admin/*`). **Change in production.** |
| `SECRET_KEY` | `change-this-to-a-random-secret-key` | Reserved for future JWT/signing use. **Change in production.** |
| `DEFAULT_RATE_LIMIT_FREE` | `100` | Requests per minute for free-tier tenants. |
| `DEFAULT_RATE_LIMIT_PRO` | `1000` | Requests per minute for pro-tier tenants. |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Sliding window duration in seconds. |

---

## 4. Connection Details

| Service | Local URL | Docker URL | Credentials |
|---|---|---|---|
| **PostgreSQL** | `localhost:5432` | `localhost:5433` (mapped) | User: `bookstore`, Password: `bookstore123`, DB: `bookstore_db` |
| **Redis** | `localhost:6379` | `localhost:6379` | No authentication (default) |
| **Swagger UI** | `http://localhost:8000/docs` | `http://localhost:8000/docs` | N/A |
| **ReDoc** | `http://localhost:8000/redoc` | `http://localhost:8000/redoc` | N/A |
| **OpenAPI JSON** | `http://localhost:8000/openapi.json` | `http://localhost:8000/openapi.json` | N/A |
| **Health Check** | `http://localhost:8000/health` | `http://localhost:8000/health` | N/A |
| **Admin Endpoints** | Any `/tenants/*` or `/admin/*` | Same | Header: `X-Admin-Key: super-secret-admin-key-change-in-production` |

---

## 5. Architecture Deep Dive

### 5.1 Request Flow

```
                         MULTI-TENANT BOOKSTORE -- REQUEST FLOW
 ========================================================================================

  Client Request
  (with X-Tenant-ID header)
       |
       v
 +------------------------------+
 | TenantResolverMiddleware     |  1. Extracts X-Tenant-ID from header (or subdomain)
 | (outermost middleware)       |  2. Looks up tenant in cache (60s TTL) or database
 |                              |  3. Validates: exists? active? not deleted?
 |                              |  4. Stores tenant dict in request.state.tenant
 |                              |  5. Rejects with 403 (invalid) or 410 (deactivated)
 +------------------------------+
       |
       v
 +------------------------------+
 | RateLimitMiddleware          |  1. Reads request.state.tenant (set above)
 | (inner middleware)           |  2. Calls RedisRateLimiter.check_rate_limit()
 |                              |  3. Executes Lua script on Redis sorted set
 |                              |  4. Rejects with 429 if over limit
 |                              |  5. Adds X-RateLimit-* headers to response
 +------------------------------+
       |
       v
 +------------------------------+
 | FastAPI Router               |  Matches URL path to route handler
 | (path matching)              |  e.g., GET /books/ -> books.list_books
 +------------------------------+
       |
       v
 +------------------------------+
 | Dependency Injection         |  get_current_tenant(request)
 |                              |    -> extracts tenant from request.state
 |                              |  get_tenant_session(tenant, session)
 |                              |    -> sets session.info["tenant_id"] = tenant["id"]
 +------------------------------+
       |
       v
 +------------------------------+
 | Service Layer                |  book_service.get_books(session)
 | (business logic)             |  Executes: SELECT * FROM books
 |                              |  (no tenant filter here!)
 +------------------------------+
       |
       v
 +------------------------------+
 | do_orm_execute Event         |  SQLAlchemy event listener fires BEFORE query execution
 | (database.py)                |  Reads session.info["tenant_id"]
 |                              |  Injects: with_loader_criteria(TenantMixin,
 |                              |           lambda cls: cls.tenant_id == tenant_id)
 |                              |  Result: SELECT * FROM books WHERE tenant_id = :id
 +------------------------------+
       |
       v
 +------------------------------+
 | PostgreSQL                   |  Executes the filtered query
 | (with composite indexes)     |  Uses ix_books_tenant_title index
 +------------------------------+
       |
       v
  JSON Response (with rate limit headers)
```

### 5.2 Multi-Tenancy Architecture

#### Row-Level Tenancy Explained

In row-level multi-tenancy, all tenants share the same database and tables. Each row in a tenant-scoped table has a `tenant_id` column that indicates which tenant owns it. The application layer is responsible for always filtering by `tenant_id`.

```
+------------------------------------------------------------------+
|                        books table                                |
+----------+----------------+----------+-----------+----------------+
| id       | tenant_id      | title    | price     | author_id      |
+----------+----------------+----------+-----------+----------------+
| uuid-1   | tenant-A-uuid  | Book A1  | 29.99     | author-A1-uuid |
| uuid-2   | tenant-A-uuid  | Book A2  | 19.99     | author-A2-uuid |
| uuid-3   | tenant-B-uuid  | Book B1  | 39.99     | author-B1-uuid |
| uuid-4   | tenant-C-uuid  | Book C1  | 9.99      | author-C1-uuid |
+----------+----------------+----------+-----------+----------------+

When Tenant A queries: SELECT * FROM books WHERE tenant_id = 'tenant-A-uuid'
  -> Only sees Book A1 and Book A2

When Tenant B queries: SELECT * FROM books WHERE tenant_id = 'tenant-B-uuid'
  -> Only sees Book B1
```

#### TenantMixin Pattern

The `TenantMixin` class (in `app/models/base.py`) is a reusable mixin that adds a `tenant_id` column to any model:

```python
class TenantMixin:
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id"),
        nullable=False,
        index=True,
    )
```

Any model that inherits from both `TenantMixin` and `Base` becomes tenant-scoped:

```python
class Book(TenantMixin, Base):    # Has tenant_id automatically
class Author(TenantMixin, Base):  # Has tenant_id automatically
class Category(TenantMixin, Base): # Has tenant_id automatically
class Tenant(Base):                # Does NOT have tenant_id (it IS a tenant)
```

#### do_orm_execute Event Listener -- Automatic WHERE Clause

This is the **architectural centerpiece** of the project. In `app/database.py`:

```python
@event.listens_for(AsyncSession.sync_session_class, "do_orm_execute")
def _apply_tenant_filter(orm_execute_state):
    from app.models.base import TenantMixin

    if orm_execute_state.is_column_load or orm_execute_state.is_relationship_load:
        return

    tenant_id = orm_execute_state.session.info.get("tenant_id")
    skip_filter = orm_execute_state.session.info.get("skip_tenant_filter", False)

    if tenant_id is not None and not skip_filter:
        orm_execute_state.statement = orm_execute_state.statement.options(
            with_loader_criteria(
                TenantMixin,
                lambda cls: cls.tenant_id == tenant_id,
                include_aliases=True,
            )
        )
```

**How it works step by step:**
1. Every time SQLAlchemy executes an ORM query (SELECT, UPDATE, DELETE), this event fires
2. It reads `tenant_id` from `session.info` (set by `get_tenant_session` dependency)
3. If `tenant_id` exists and `skip_tenant_filter` is not set, it modifies the query
4. `with_loader_criteria` adds `WHERE tenant_id = X` to the statement
5. `include_aliases=True` ensures the filter applies to JOINed tables and subqueries too
6. `is_column_load` and `is_relationship_load` checks prevent double-filtering on lazy loads

**Why this is powerful:**
- Service layer code never mentions `tenant_id` in queries
- It is **impossible** to forget the tenant filter -- it is automatic
- Relationship loads (e.g., `book.author`) are also filtered
- Admin sessions bypass it with `skip_tenant_filter=True`

#### Why Row-Level vs Schema-Per-Tenant vs DB-Per-Tenant?

| Approach | Pros | Cons | When to Use |
|---|---|---|---|
| **Row-Level** (this project) | Simple deployment, easy migrations, efficient connection pooling, low cost per tenant | Noisy neighbor risk (one tenant's heavy queries affect others), requires careful filtering | < 1000 tenants, similar data shapes, cost-sensitive |
| **Schema-Per-Tenant** | Stronger isolation, per-tenant schema customization | Migration complexity (N schemas to update), connection pool per schema | 10-100 tenants, need schema customization |
| **Database-Per-Tenant** | Complete isolation, per-tenant backup/restore, no noisy neighbor | High infrastructure cost, connection pool per DB, complex routing | Enterprise/regulated, < 50 tenants, strict compliance |

### 5.3 Rate Limiting Architecture

#### Sliding Window Algorithm (Step by Step)

The rate limiter uses Redis **sorted sets** where each request is stored as a member with its timestamp as the score.

```
Redis Key: ratelimit:{tenant-uuid}
Sorted Set Members:
  Score (timestamp ms)    Member
  1712345000000          "1712345000000:482937"
  1712345001000          "1712345001000:129384"
  1712345002500          "1712345002500:738291"
  ...
```

**For each incoming request (all steps run atomically via Lua script):**

```
Step 1: ZREMRANGEBYSCORE key 0 (now - 60_000ms)
   Remove all entries older than 60 seconds
   (Slides the window forward)

Step 2: ZCARD key
   Count remaining entries = current request count in window

Step 3: IF count >= limit THEN
   Calculate retry_after = oldest_entry_timestamp + 60s - now
   RETURN [rejected, count, retry_after]

Step 4: ZADD key now_ms "now_ms:random_suffix"
   Add this request to the sorted set
   Random suffix makes each member unique (Redis sets require unique members)

Step 5: EXPIRE key 61
   Set TTL = window + 1 second (auto-cleanup if tenant stops sending requests)
   RETURN [allowed, count+1, 0]
```

#### Why Redis Sorted Sets (Not INCR)?

**INCR approach (fixed window):**
```
INCR ratelimit:tenant-123    -> count = 1
EXPIRE ratelimit:tenant-123 60

Problem: Window resets at a fixed boundary
|------ Window 1 ------|------ Window 2 ------|
                 99 reqs|100 reqs
                 ^      ^
           second 59  second 61
           = 199 requests in 2 seconds!
```

**Sorted set approach (sliding window):**
```
Each request is tracked individually by timestamp.
The window always looks back exactly 60 seconds from NOW.

|=====sliding window=====|
       now - 60s         now
Any requests older than (now - 60s) are removed.
No boundary to exploit. Truly smooth rate limiting.
```

#### Lua Script Atomicity

**The problem without Lua:**
```
Thread 1: ZCARD = 99 (under limit)       Thread 2: ZCARD = 99 (under limit)
Thread 1: ZADD (count = 100)             Thread 2: ZADD (count = 101!)
                                         ^^ exceeded limit!
```

**With Lua:** Redis executes the entire script as a single atomic operation (Redis is single-threaded). No other command can interleave between ZCARD and ZADD.

```lua
-- The Lua script (runs atomically in Redis)
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_start = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local window_ttl = tonumber(ARGV[4])

-- Step 1: Remove expired entries
redis.call('ZREMRANGEBYSCORE', key, 0, window_start)

-- Step 2: Count remaining
local current_count = redis.call('ZCARD', key)

-- Step 3: Reject if over limit
if current_count >= limit then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_after_ms = 0
    if #oldest > 0 then
        retry_after_ms = tonumber(oldest[2]) + (window_ttl * 1000) - now_ms
    end
    return {0, current_count, retry_after_ms}
end

-- Step 4: Allow -- add this request
redis.call('ZADD', key, now_ms, now_ms .. ':' .. math.random(1000000))

-- Step 5: Set TTL for auto-cleanup
redis.call('EXPIRE', key, window_ttl + 1)

return {1, current_count + 1, 0}
```

**Script SHA caching:** The script is loaded once via `SCRIPT LOAD` and subsequently called via `EVALSHA` (using the SHA hash), avoiding the overhead of sending the full script text on every request. If Redis evicts the script, a `NoScriptError` is caught and the script is re-loaded.

### 5.4 Middleware Pipeline

#### LIFO Ordering

FastAPI/Starlette uses **LIFO (Last In, First Out)** for middleware ordering. The last middleware added is the outermost and runs first.

```python
# In main.py:
app.add_middleware(RateLimitMiddleware)       # Added first  -> inner (runs second)
app.add_middleware(TenantResolverMiddleware)  # Added second -> outer (runs first)
```

**Execution order:**
```
Request  -->  TenantResolver (outer)  -->  RateLimiter (inner)  -->  Route Handler
Response <--  TenantResolver (outer)  <--  RateLimiter (inner)  <--  Route Handler
```

This ordering is critical: `RateLimitMiddleware` needs `request.state.tenant` which is set by `TenantResolverMiddleware`. If the order were reversed, `request.state.tenant` would be `None` when the rate limiter runs.

#### Why Middleware vs Dependency Injection?

| Concern | Middleware | Dependency Injection |
|---|---|---|
| Runs on | **Every** request | Only routes that declare `Depends()` |
| Scope | Cross-cutting (auth, logging, rate limiting) | Route-specific (session, permissions) |
| Access to | Raw request/response | Parsed parameters, typed dependencies |
| Can short-circuit? | Yes (return response before route runs) | Yes (raise HTTPException) |
| Used for | Tenant resolution, rate limiting | Tenant-scoped sessions, admin verification |

Tenant resolution and rate limiting are **cross-cutting concerns** -- they must apply to every tenant-scoped request regardless of the specific route. Middleware is the right choice because:
- You cannot forget to add `Depends()` to a new route
- Middleware can reject requests before any route code runs (saving processing time)
- Middleware can modify the response (adding rate limit headers)

### 5.5 Dependency Injection Chain

```
Route Handler
   |
   +-- Depends(get_current_tenant)
   |       |
   |       +-- Reads request.state.tenant (set by middleware)
   |       +-- Makes X-Tenant-ID visible in Swagger UI
   |       +-- Returns tenant dict
   |
   +-- Depends(get_tenant_session)
           |
           +-- Depends(get_current_tenant) [chained]
           +-- Depends(get_db_session) [creates AsyncSession]
           +-- Sets session.info["tenant_id"] = tenant["id"]
           +-- Yields session (auto-closed after request)
           +-- The do_orm_execute listener reads this tenant_id
```

**Admin bypass pattern:**
```
Admin Route Handler
   |
   +-- Depends(require_admin)
   |       |
   |       +-- Reads X-Admin-Key header
   |       +-- Compares with settings.ADMIN_API_KEY
   |       +-- Raises 403 if invalid
   |
   +-- Depends(get_admin_session)
           |
           +-- Depends(get_db_session) [creates AsyncSession]
           +-- Sets session.info["skip_tenant_filter"] = True
           +-- do_orm_execute listener sees this flag and SKIPS filtering
           +-- Admin sees ALL tenants' data
```

---

## 6. API Reference

### Health Check

| Method | Path | Description | Auth | Rate Limited |
|---|---|---|---|---|
| `GET` | `/health` | Health check for API and dependencies | None | No |

**Response (200):**
```json
{
  "status": "healthy",
  "dependencies": {
    "database": "healthy",
    "redis": "healthy"
  }
}
```

---

### Books (Tenant-Scoped)

All book endpoints require the `X-Tenant-ID` header.

#### Create Book

| Method | Path | Description |
|---|---|---|
| `POST` | `/books/` | Create a new book for the current tenant |

**Headers:**
```
X-Tenant-ID: <tenant-uuid>
Content-Type: application/json
```

**Request Body:**
```json
{
  "title": "The Great Gatsby",
  "isbn": "9780743273565",
  "description": "A novel by F. Scott Fitzgerald",
  "price": 29.99,
  "author_id": "author-uuid-here",
  "category_id": "category-uuid-here"
}
```

**Response (201):**
```json
{
  "id": "generated-uuid",
  "tenant_id": "tenant-uuid",
  "title": "The Great Gatsby",
  "isbn": "9780743273565",
  "description": "A novel by F. Scott Fitzgerald",
  "price": 29.99,
  "author_id": "author-uuid",
  "category_id": "category-uuid",
  "author": {
    "id": "author-uuid",
    "tenant_id": "tenant-uuid",
    "name": "F. Scott Fitzgerald",
    "bio": "American novelist",
    "created_at": "2026-04-05T10:00:00Z",
    "updated_at": "2026-04-05T10:00:00Z"
  },
  "category": {
    "id": "category-uuid",
    "tenant_id": "tenant-uuid",
    "name": "Fiction",
    "description": "Fiction books",
    "created_at": "2026-04-05T10:00:00Z",
    "updated_at": "2026-04-05T10:00:00Z"
  },
  "created_at": "2026-04-05T10:00:00Z",
  "updated_at": "2026-04-05T10:00:00Z"
}
```

**Status Codes:** `201` Created, `403` Missing/invalid tenant, `422` Validation error, `429` Rate limited

---

#### List Books

| Method | Path | Description |
|---|---|---|
| `GET` | `/books/?offset=0&limit=20` | List books for the current tenant with pagination |

**Headers:**
```
X-Tenant-ID: <tenant-uuid>
```

**Query Parameters:** `offset` (default: 0, min: 0), `limit` (default: 20, min: 1, max: 100)

**Response (200):**
```json
{
  "items": [
    {
      "id": "book-uuid",
      "tenant_id": "tenant-uuid",
      "title": "The Great Gatsby",
      "isbn": "9780743273565",
      "description": "A novel",
      "price": 29.99,
      "author_id": "author-uuid",
      "category_id": "category-uuid",
      "author": { "..." },
      "category": { "..." },
      "created_at": "2026-04-05T10:00:00Z",
      "updated_at": "2026-04-05T10:00:00Z"
    }
  ],
  "total": 42,
  "offset": 0,
  "limit": 20
}
```

---

#### Get Book

| Method | Path | Description |
|---|---|---|
| `GET` | `/books/{book_id}` | Get a single book by ID |

**Headers:** `X-Tenant-ID: <tenant-uuid>`

**Response (200):** Single book object (same structure as in list)

**Status Codes:** `200` OK, `404` Not found (or belongs to different tenant), `403` Missing tenant

---

#### Update Book

| Method | Path | Description |
|---|---|---|
| `PUT` | `/books/{book_id}` | Update a book (partial update supported) |

**Headers:**
```
X-Tenant-ID: <tenant-uuid>
Content-Type: application/json
```

**Request Body (all fields optional):**
```json
{
  "title": "Updated Title",
  "price": 39.99
}
```

**Response (200):** Updated book object

**Status Codes:** `200` OK, `404` Not found, `403` Missing tenant, `422` Validation error

---

#### Delete Book

| Method | Path | Description |
|---|---|---|
| `DELETE` | `/books/{book_id}` | Delete a book |

**Headers:** `X-Tenant-ID: <tenant-uuid>`

**Response:** `204` No Content (empty body)

**Status Codes:** `204` Deleted, `404` Not found, `403` Missing tenant

---

### Authors (Tenant-Scoped)

All author endpoints require the `X-Tenant-ID` header.

| Method | Path | Description | Status Codes |
|---|---|---|---|
| `POST` | `/authors/` | Create an author | `201`, `403`, `422`, `429` |
| `GET` | `/authors/?offset=0&limit=20` | List authors (paginated) | `200`, `403`, `429` |
| `GET` | `/authors/{author_id}` | Get author by ID | `200`, `404`, `403` |
| `PUT` | `/authors/{author_id}` | Update author | `200`, `404`, `403`, `422` |
| `DELETE` | `/authors/{author_id}` | Delete author | `204`, `404`, `403` |

**Create Author Request:**
```json
{
  "name": "J.K. Rowling",
  "bio": "British author best known for Harry Potter"
}
```

**Author Response:**
```json
{
  "id": "author-uuid",
  "tenant_id": "tenant-uuid",
  "name": "J.K. Rowling",
  "bio": "British author best known for Harry Potter",
  "created_at": "2026-04-05T10:00:00Z",
  "updated_at": "2026-04-05T10:00:00Z"
}
```

---

### Categories (Tenant-Scoped)

All category endpoints require the `X-Tenant-ID` header.

| Method | Path | Description | Status Codes |
|---|---|---|---|
| `POST` | `/categories/` | Create a category | `201`, `403`, `422`, `429` |
| `GET` | `/categories/?offset=0&limit=20` | List categories (paginated) | `200`, `403`, `429` |
| `GET` | `/categories/{category_id}` | Get category by ID | `200`, `404`, `403` |
| `PUT` | `/categories/{category_id}` | Update category | `200`, `404`, `403`, `422` |
| `DELETE` | `/categories/{category_id}` | Delete category | `204`, `404`, `403` |

**Create Category Request:**
```json
{
  "name": "Fiction",
  "description": "Fiction books and novels"
}
```

---

### Tenant Management (Admin-Only)

All tenant management endpoints require the `X-Admin-Key` header.

| Method | Path | Description | Status Codes |
|---|---|---|---|
| `POST` | `/tenants/` | Onboard a new tenant | `201`, `403`, `422` |
| `GET` | `/tenants/?offset=0&limit=20` | List all tenants | `200`, `403` |
| `GET` | `/tenants/{tenant_id}` | Get tenant details | `200`, `404`, `403` |
| `DELETE` | `/tenants/{tenant_id}` | Offboard (soft-delete) tenant | `200`, `404`, `403` |

**Onboard Tenant Request:**
```json
{
  "name": "Acme Books",
  "slug": "acme-books",
  "tier": "pro"
}
```

**Headers:**
```
X-Admin-Key: super-secret-admin-key-change-in-production
Content-Type: application/json
```

**Tenant Response (201):**
```json
{
  "id": "generated-uuid",
  "name": "Acme Books",
  "slug": "acme-books",
  "tier": "pro",
  "api_key": "generated-api-key-shown-only-once",
  "is_active": true,
  "created_at": "2026-04-05T10:00:00Z",
  "updated_at": "2026-04-05T10:00:00Z"
}
```

**Offboard Response (200):**
```json
{
  "id": "tenant-uuid",
  "name": "Acme Books",
  "slug": "acme-books",
  "tier": "pro",
  "api_key": "...",
  "is_active": false,
  "created_at": "...",
  "updated_at": "..."
}
```

---

### Super Admin

All super-admin endpoints require the `X-Admin-Key` header. These bypass tenant filtering to see all data.

| Method | Path | Description | Status Codes |
|---|---|---|---|
| `GET` | `/admin/books?search=&offset=0&limit=20` | List books across ALL tenants | `200`, `403` |
| `GET` | `/admin/authors?offset=0&limit=20` | List authors across ALL tenants | `200`, `403` |
| `GET` | `/admin/stats` | Aggregate statistics | `200`, `403` |

**Stats Response (200):**
```json
{
  "total_tenants": 5,
  "active_tenants": 4,
  "inactive_tenants": 1,
  "total_books": 150,
  "total_authors": 30
}
```

---

## 7. Database Schema

### Tables

#### tenants
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, default: `gen_random_uuid()` | Primary key, prevents enumeration attacks |
| `name` | `VARCHAR(255)` | UNIQUE, NOT NULL | Human-readable tenant name |
| `slug` | `VARCHAR(100)` | UNIQUE, NOT NULL | URL-safe identifier for subdomain resolution |
| `tier` | `VARCHAR(20)` | NOT NULL, default: `"free"` | `"free"` (100 req/min) or `"pro"` (1000 req/min) |
| `api_key` | `VARCHAR(255)` | UNIQUE, NOT NULL | Cryptographically generated (secrets.token_urlsafe) |
| `is_active` | `BOOLEAN` | NOT NULL, default: `true` | Soft-delete flag |
| `deleted_at` | `TIMESTAMP WITH TZ` | NULLABLE | When tenant was offboarded |
| `created_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Row creation timestamp |
| `updated_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Last modification timestamp |

#### books
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, default: `gen_random_uuid()` | Primary key |
| `tenant_id` | `UUID` | FK -> `tenants.id`, NOT NULL, INDEXED | Owner tenant |
| `title` | `VARCHAR(500)` | NOT NULL | Book title |
| `isbn` | `VARCHAR(13)` | NULLABLE | International Standard Book Number |
| `description` | `TEXT` | NULLABLE | Book description |
| `price` | `NUMERIC(10,2)` | NOT NULL | Price (precise decimal, never float) |
| `author_id` | `UUID` | FK -> `authors.id`, NOT NULL | Book author |
| `category_id` | `UUID` | FK -> `categories.id`, NOT NULL | Book category |
| `created_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Row creation timestamp |
| `updated_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Last modification timestamp |

#### authors
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, default: `gen_random_uuid()` | Primary key |
| `tenant_id` | `UUID` | FK -> `tenants.id`, NOT NULL, INDEXED | Owner tenant |
| `name` | `VARCHAR(255)` | NOT NULL | Author name |
| `bio` | `TEXT` | NULLABLE | Author biography |
| `created_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Row creation timestamp |
| `updated_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Last modification timestamp |

#### categories
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, default: `gen_random_uuid()` | Primary key |
| `tenant_id` | `UUID` | FK -> `tenants.id`, NOT NULL, INDEXED | Owner tenant |
| `name` | `VARCHAR(255)` | NOT NULL | Category name |
| `description` | `TEXT` | NULLABLE | Category description |
| `created_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Row creation timestamp |
| `updated_at` | `TIMESTAMP WITH TZ` | NOT NULL, default: `now()` | Last modification timestamp |

### Relationships (ASCII Diagram)

```
+------------------+
|     tenants      |
|------------------|
| id (PK)          |<---------+-------------------+-------------------+
| name             |          |                   |                   |
| slug             |          |                   |                   |
| tier             |          |                   |                   |
| api_key          |          |                   |                   |
| is_active        |          |                   |                   |
| deleted_at       |          |                   |                   |
+------------------+          |                   |                   |
                              |                   |                   |
+------------------+   +------------------+   +------------------+
|     authors      |   |   categories     |   |      books       |
|------------------|   |------------------|   |------------------|
| id (PK)          |<--|---               |   | id (PK)          |
| tenant_id (FK)---+   | id (PK)         |<--|---               |
| name             |   | tenant_id (FK)--+   | tenant_id (FK)---+
| bio              |   | name            |   | title            |
+------------------+   | description     |   | isbn             |
                       +------------------+   | description      |
                                              | price            |
                                              | author_id (FK)---+-> authors.id
                                              | category_id (FK)-+-> categories.id
                                              +------------------+
```

### Index Strategy

| Index Name | Table | Columns | Purpose |
|---|---|---|---|
| `ix_books_tenant_id` | books | `tenant_id` | Fast tenant-scoped queries (auto-added by TenantMixin) |
| `ix_books_tenant_title` | books | `tenant_id, title` | Composite index for filtered title searches within a tenant |
| `ix_authors_tenant_id` | authors | `tenant_id` | Fast tenant-scoped queries |
| `ix_authors_tenant_name` | authors | `tenant_id, name` | Composite index for name lookups within a tenant |
| `ix_categories_tenant_id` | categories | `tenant_id` | Fast tenant-scoped queries |
| `ix_categories_tenant_name` | categories | `tenant_id, name` | Composite index for name lookups within a tenant |

**Why composite indexes?** The most common query pattern is "all X for tenant Y." A single-column index on `tenant_id` helps, but a composite index on `(tenant_id, title)` is even better because PostgreSQL can satisfy the query entirely from the index without touching the table (index-only scan) when the query filters by both columns.

---

## 8. Testing Guide

### How to Run Tests

```bash
# Run all tests
pytest

# Run all tests with verbose output
pytest -v

# Run a specific test file
pytest tests/test_tenant_isolation.py

# Run a specific test
pytest tests/test_tenant_isolation.py::test_tenant_a_cannot_see_tenant_b_authors

# Run with print output visible
pytest -s

# Run with coverage report
pytest --cov=app --cov-report=term-missing
```

### Test Configuration

The `pytest.ini` file sets:
- `asyncio_mode = auto` -- all async test functions automatically run in the event loop
- `testpaths = tests` -- pytest only looks in the `tests/` directory

### Test Categories

| Test File | What It Tests | Why It Matters |
|---|---|---|
| `test_tenant_isolation.py` | Cross-tenant data leakage prevention | **THE MOST IMPORTANT TESTS.** Proves that Tenant A cannot see/modify/delete Tenant B's data under any circumstance. |
| `test_books.py` | Book CRUD operations (create, read, update, delete, pagination) | Verifies basic API functionality works correctly within a single tenant. |
| `test_rate_limiting.py` | Rate limit enforcement, header presence, independent tenant limits | Proves that the Redis sliding window algorithm correctly limits requests per tenant. |
| `test_admin.py` | Admin onboarding, cross-tenant visibility, stats, access control | Verifies that admin endpoints work and non-admins are blocked. |

### What Each Test File Covers

**test_tenant_isolation.py (7 tests):**
- `test_missing_tenant_header_returns_403` -- No X-Tenant-ID header = 403
- `test_invalid_tenant_id_returns_403` -- Non-existent tenant UUID = 403
- `test_tenant_a_cannot_see_tenant_b_authors` -- List isolation
- `test_tenant_a_cannot_fetch_tenant_b_book_by_id` -- Direct ID access isolation
- `test_tenant_a_cannot_update_tenant_b_book` -- Update isolation
- `test_tenant_a_cannot_delete_tenant_b_book` -- Delete isolation + verify book still exists for owner
- `test_deleted_tenant_returns_410` -- Offboarded tenant = 410 Gone

**test_books.py (5 tests):**
- `test_create_and_get_book` -- Full lifecycle: create author + category + book, retrieve by ID
- `test_list_books_with_pagination` -- Create 5 books, verify offset/limit pagination
- `test_update_book` -- Partial update (only title), verify unchanged fields
- `test_delete_book` -- Delete and verify 404 on subsequent GET
- `test_create_book_invalid_data_returns_422` -- Missing required fields

**test_rate_limiting.py (3 tests):**
- `test_free_tenant_rate_limited` -- Send `limit` requests, verify `limit+1` gets 429
- `test_rate_limit_headers_present` -- Verify X-RateLimit-Limit and X-RateLimit-Remaining
- `test_different_tenants_have_independent_limits` -- Exhaust Tenant A, verify Tenant B still works

**test_admin.py (5 tests):**
- `test_admin_can_onboard_tenant` -- POST /tenants/ with admin key
- `test_admin_can_list_all_books_across_tenants` -- Admin sees books from multiple tenants
- `test_admin_can_get_stats` -- /admin/stats returns aggregate data
- `test_non_admin_cannot_access_admin_routes` -- Missing header = 422, wrong key = 403
- `test_non_admin_cannot_onboard_tenant` -- Non-admins cannot create tenants

### Why Tenant Isolation Tests Are the Most Important

In a multi-tenant system, **data leakage between tenants is the worst possible bug** -- it violates customer trust, may breach contracts, and can trigger legal action. The tenant isolation tests exhaustively prove that:

1. **Listing** data only returns the current tenant's records
2. **Direct access by ID** returns 404 (not 403) for another tenant's record -- this prevents information disclosure (the attacker cannot tell whether the record exists)
3. **Modification** (update/delete) of another tenant's record is impossible
4. **Offboarded tenants** get 410 Gone (not a generic 403), clearly communicating their status

### Fixtures (conftest.py)

| Fixture | Scope | Purpose |
|---|---|---|
| `event_loop` | session | Single event loop for all tests |
| `setup_database` | function (autouse) | Creates tables before each test, drops and recreates after |
| `db_session` | function | Fresh database session per test |
| `tenant_a` | function | Creates a free-tier test tenant |
| `tenant_b` | function | Creates a pro-tier test tenant |
| `client` | function | httpx.AsyncClient with dependency overrides |
| `clear_redis` | function (autouse) | Clears rate limit keys before and after each test |

---

## 9. CLI Commands Reference

### Server Commands

```bash
# Start development server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start production server (no reload, multiple workers)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Test Commands

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest tests/test_tenant_isolation.py

# Run a specific test function
pytest tests/test_books.py::test_create_and_get_book

# Run with stdout/print output
pytest -s

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run only tests matching a keyword
pytest -k "tenant"
```

### Alembic (Database Migration) Commands

```bash
# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Rollback all migrations
alembic downgrade base

# Auto-generate a new migration from model changes
alembic revision --autogenerate -m "description of changes"

# Create a manual (empty) migration
alembic revision -m "manual migration"

# Show current migration version
alembic current

# Show migration history
alembic history

# Show pending migrations
alembic heads
```

### curl -- API Testing

```bash
# Health check
curl http://localhost:8000/health

# Onboard a new tenant (admin)
curl -X POST http://localhost:8000/tenants/ \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production" \
  -d '{"name": "Acme Books", "slug": "acme-books", "tier": "free"}'

# List all tenants (admin)
curl http://localhost:8000/tenants/ \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production"

# Create an author (as tenant)
curl -X POST http://localhost:8000/authors/ \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid-from-onboard>" \
  -d '{"name": "J.K. Rowling", "bio": "British author"}'

# Create a category (as tenant)
curl -X POST http://localhost:8000/categories/ \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid>" \
  -d '{"name": "Fiction", "description": "Fiction books"}'

# Create a book (as tenant)
curl -X POST http://localhost:8000/books/ \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid>" \
  -d '{
    "title": "Harry Potter",
    "isbn": "9780747532743",
    "description": "A young wizard",
    "price": 24.99,
    "author_id": "<author-uuid>",
    "category_id": "<category-uuid>"
  }'

# List books (as tenant)
curl http://localhost:8000/books/ \
  -H "X-Tenant-ID: <tenant-uuid>"

# Get a specific book
curl http://localhost:8000/books/<book-uuid> \
  -H "X-Tenant-ID: <tenant-uuid>"

# Update a book
curl -X PUT http://localhost:8000/books/<book-uuid> \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid>" \
  -d '{"title": "Updated Title", "price": 34.99}'

# Delete a book
curl -X DELETE http://localhost:8000/books/<book-uuid> \
  -H "X-Tenant-ID: <tenant-uuid>"

# Offboard a tenant (admin)
curl -X DELETE http://localhost:8000/tenants/<tenant-uuid> \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production"

# Admin: list all books across tenants
curl http://localhost:8000/admin/books \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production"

# Admin: search books across tenants
curl "http://localhost:8000/admin/books?search=harry" \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production"

# Admin: get statistics
curl http://localhost:8000/admin/stats \
  -H "X-Admin-Key: super-secret-admin-key-change-in-production"
```

### Redis Commands

```bash
# Connect to Redis CLI
redis-cli

# View all rate limit keys
redis-cli KEYS "ratelimit:*"

# View sorted set for a specific tenant
redis-cli ZRANGE "ratelimit:<tenant-uuid>" 0 -1 WITHSCORES

# Count entries in a tenant's rate limit window
redis-cli ZCARD "ratelimit:<tenant-uuid>"

# Clear rate limit for a specific tenant
redis-cli DEL "ratelimit:<tenant-uuid>"

# Clear all rate limit keys
redis-cli KEYS "ratelimit:*" | xargs redis-cli DEL

# Check TTL of a rate limit key
redis-cli TTL "ratelimit:<tenant-uuid>"

# Monitor Redis commands in real-time
redis-cli MONITOR
```

### PostgreSQL Commands

```bash
# Connect to database
psql -U bookstore -d bookstore_db

# Connect to Docker PostgreSQL (port 5433)
psql -h localhost -p 5433 -U bookstore -d bookstore_db

# List tables
\dt

# Describe a table
\d books

# Count books per tenant
SELECT tenant_id, COUNT(*) FROM books GROUP BY tenant_id;

# List all tenants
SELECT id, name, slug, tier, is_active FROM tenants;

# Check indexes
\di
```

### Docker Commands

```bash
# Start all services
docker-compose up --build

# Start in detached mode
docker-compose up -d --build

# Stop all services
docker-compose down

# Stop and remove volumes (deletes data)
docker-compose down -v

# View logs
docker-compose logs -f api
docker-compose logs -f db
docker-compose logs -f redis

# Run migrations inside container
docker-compose exec api alembic upgrade head

# Run tests inside container
docker-compose exec api pytest -v

# Open a shell in the API container
docker-compose exec api bash

# Rebuild only the API container
docker-compose up --build api
```

---

## 10. Interview Preparation

### 10.1 Concept Questions (30+ Questions with Answers)

#### Multi-Tenancy (10 Questions)

**Q1: What is multi-tenancy and why did you choose it for this project?**

Multi-tenancy is an architecture where a single instance of software serves multiple customers (tenants). Each tenant's data is isolated, but they share the same application and infrastructure.

I chose it because it is the standard architecture for SaaS platforms. It reduces costs (one deployment serves all tenants), simplifies operations (one database to backup/monitor), and scales easily (adding a tenant is just an INSERT, not a new deployment).

**Q2: What are the three main multi-tenancy strategies? Why did you pick row-level?**

1. **Database-per-tenant**: Each tenant gets their own database. Maximum isolation but high infrastructure cost and complex connection management.
2. **Schema-per-tenant**: Each tenant gets their own schema within a shared database. Good isolation with moderate cost, but migrations are complex (one per schema).
3. **Row-level** (my choice): All tenants share the same tables, distinguished by a `tenant_id` column. Low cost, simple migrations, efficient connection pooling, but requires careful application-level filtering.

I chose row-level because it is the most practical for a bookstore API with potentially hundreds of tenants. The trade-off is that data isolation depends on the application layer -- which I addressed with the automatic `do_orm_execute` event listener that makes it impossible to forget the filter.

**Q3: How do you prevent Tenant A from seeing Tenant B's data?**

Three layers of protection:
1. **Middleware** (`TenantResolverMiddleware`): Resolves tenant from the `X-Tenant-ID` header and stores it in `request.state.tenant`. Rejects requests without a valid tenant.
2. **Dependency injection** (`get_tenant_session`): Sets `session.info["tenant_id"]` on the database session.
3. **SQLAlchemy event listener** (`do_orm_execute`): Automatically injects `WHERE tenant_id = X` into every ORM query. This is the critical layer -- even if a developer writes `select(Book).where(Book.id == some_id)`, the event listener adds the tenant filter automatically.

The tenant isolation tests prove this works for listing, direct ID access, update, and delete operations.

**Q4: Why do you return 404 instead of 403 when Tenant A tries to access Tenant B's book by ID?**

This is a security best practice called **information hiding**. If we returned 403 ("Forbidden -- this book belongs to another tenant"), we would be confirming that the book exists. An attacker could enumerate valid book IDs.

By returning 404, the response is identical whether:
- The book does not exist at all
- The book exists but belongs to another tenant

The attacker learns nothing. This is the same pattern AWS S3 uses for private objects.

**Q5: What is the TenantMixin and why is it a mixin instead of a base class?**

`TenantMixin` is a Python class that adds a `tenant_id` column (with a foreign key to `tenants.id` and an index) to any model that inherits from it. It is a mixin (not a base class) because:

- Python supports multiple inheritance: `class Book(TenantMixin, Base)` inherits from both
- `Base` must be `DeclarativeBase` for SQLAlchemy to recognize it as a model
- Not all models need tenant scoping (e.g., the `Tenant` model itself does not have a `tenant_id`)
- The `do_orm_execute` event listener targets `TenantMixin` specifically, so any model that inherits from it gets automatic filtering

**Q6: How does the automatic tenant filtering actually work at the SQLAlchemy level?**

The `do_orm_execute` event fires before every ORM query execution. Here is the flow:

1. Route handler calls `book_service.get_books(session)`, which executes `select(Book)`
2. Before the SQL reaches PostgreSQL, the `_apply_tenant_filter` function runs
3. It reads `session.info["tenant_id"]` (set by `get_tenant_session`)
4. It applies `with_loader_criteria(TenantMixin, lambda cls: cls.tenant_id == tenant_id, include_aliases=True)` to the query
5. This transforms `SELECT * FROM books` into `SELECT * FROM books WHERE tenant_id = :tenant_id`
6. `include_aliases=True` ensures the filter also applies to JOINed tables, subqueries, and relationship loads

The service layer has zero awareness of tenant filtering -- it simply writes standard SQLAlchemy queries.

**Q7: How does the admin bypass tenant filtering?**

Admin endpoints use `get_admin_session` instead of `get_tenant_session`. This dependency sets `session.info["skip_tenant_filter"] = True`. The event listener checks this flag:

```python
skip_filter = orm_execute_state.session.info.get("skip_tenant_filter", False)
if tenant_id is not None and not skip_filter:
    # Apply filter...
```

When `skip_filter` is `True`, the filter is not applied, and the admin sees all tenants' data.

**Q8: What happens when you onboard a new tenant?**

The `create_tenant` service function:
1. Generates a cryptographically secure API key using `secrets.token_urlsafe(32)`
2. Creates the `Tenant` record with `is_active=True`
3. Calls `session.flush()` to get the tenant's auto-generated UUID without committing
4. Seeds a default "General" category for the tenant (so they can immediately create books)
5. Commits the transaction (tenant + category are created atomically)
6. Returns the tenant, including the API key (shown only once to the admin)

**Q9: How do you offboard a tenant?**

Soft-delete pattern:
1. Set `is_active = False`
2. Set `deleted_at = datetime.now(UTC)`
3. The `TenantResolverMiddleware` checks `is_active` and returns **410 Gone** for deactivated tenants

The data is retained for audit/compliance. A hard delete would be irreversible and could break foreign key constraints. The middleware blocks all API access, effectively "disabling" the tenant without destroying data.

**Q10: How do you handle tenant caching in the middleware?**

The `TenantResolverMiddleware` uses a simple in-memory dictionary cache with a 60-second TTL:

```python
_tenant_cache: dict[str, tuple[dict, float]] = {}  # {identifier: (tenant_dict, timestamp)}
```

On each request:
1. Check if the tenant identifier (UUID or slug) is in the cache
2. If cached and within TTL (60s), return the cached dict
3. If cache miss or expired, query the database
4. Convert the SQLAlchemy model to a plain dict (to avoid detached instance errors)
5. Store in the cache with the current timestamp

This means at most one database query per tenant per minute, regardless of request volume.

---

#### FastAPI & Middleware (7 Questions)

**Q11: Why did you choose FastAPI over Flask or Django?**

- **Async-native**: FastAPI runs on ASGI (Uvicorn), making it naturally async. Critical for I/O-bound workloads (database queries, Redis calls). Flask is synchronous; Django's async support is still maturing.
- **Built-in validation**: Pydantic schemas validate request/response data with zero extra code. Flask requires Marshmallow or manual validation.
- **Automatic OpenAPI docs**: Swagger UI and ReDoc are generated from type hints. No manual API documentation needed.
- **Dependency injection**: The `Depends()` system is cleaner and more composable than Flask's `g` object or Django's middleware.
- **Performance**: FastAPI + Uvicorn is one of the fastest Python web frameworks (comparable to Go/Node.js for I/O-bound tasks).

**Q12: Explain the middleware execution order. Why does it matter?**

FastAPI/Starlette uses LIFO ordering. The last middleware added is the outermost (runs first):

```python
app.add_middleware(RateLimitMiddleware)       # Added first = inner = runs second
app.add_middleware(TenantResolverMiddleware)  # Added last  = outer = runs first
```

This matters because `RateLimitMiddleware` reads `request.state.tenant`, which is set by `TenantResolverMiddleware`. If the order were reversed, `request.state.tenant` would be `None` when the rate limiter runs, and rate limiting would silently fail.

**Q13: Why do you use middleware for tenant resolution instead of a dependency?**

Tenant resolution is a **cross-cutting concern** -- it must happen on every tenant-scoped request, regardless of which route is being called. If I used a dependency:
- Every route would need `Depends(resolve_tenant)` -- easy to forget on new routes
- Rate limiting middleware needs the tenant (for per-tenant limits) -- middleware cannot use `Depends()`
- Middleware can short-circuit the request (return 403/410 before any route code runs)

The hybrid approach uses middleware for resolution and rate limiting, but dependencies for session configuration. This gives each pattern the right tool.

**Q14: What is the lifespan context manager and why did you use it?**

The lifespan context manager replaces the deprecated `@app.on_event("startup")` and `@app.on_event("shutdown")` decorators. It is an async context manager:

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: verify DB and Redis connections
    yield
    # Shutdown: close connection pools
```

Advantages over the old decorators:
- Code before `yield` runs on startup, code after runs on shutdown -- clear structure
- Guarantees cleanup even if the app crashes (context manager protocol)
- Can share state between startup and shutdown (though we don't need to here)
- The old decorators are deprecated since FastAPI 0.109

**Q15: How does dependency injection work in your project?**

FastAPI's `Depends()` system creates a dependency chain. When a route declares `session: AsyncSession = Depends(get_tenant_session)`, FastAPI:

1. Calls `get_tenant_session`, which in turn depends on `get_current_tenant` and `get_db_session`
2. `get_current_tenant` extracts the tenant from `request.state` (set by middleware)
3. `get_db_session` creates a new `AsyncSession` from the session factory
4. `get_tenant_session` combines them: sets `session.info["tenant_id"]` and yields the session
5. After the route handler finishes, the session is automatically closed (yield-based cleanup)

This chain is resolved at request time, and each request gets its own session and tenant context.

**Q16: Why did you use `yield` in your dependency functions instead of `return`?**

The `yield` pattern enables **cleanup logic**. When a dependency yields a value:
1. FastAPI sends the yielded value to the route handler
2. The route handler executes
3. Control returns to the dependency after `yield` for cleanup

For database sessions, this is crucial:
```python
async def get_db_session():
    async with async_session_factory() as session:
        yield session  # Session is used here
    # Session is automatically closed after this block
```

The `async with` context manager ensures the session is closed even if the route handler raises an exception. Without `yield`, we would need manual try/finally blocks.

**Q17: How do you handle custom error responses?**

Three custom exceptions are defined in `app/core/exceptions.py`:

| Exception | HTTP Code | When Used |
|---|---|---|
| `TenantNotFoundError` | 403 | Invalid or missing tenant (not 404 to prevent enumeration) |
| `TenantExpiredError` | 410 Gone | Tenant has been offboarded |
| `RateLimitExceededError` | 429 | Rate limit exceeded (includes Retry-After header) |

These are registered via `register_exception_handlers(app)` in `main.py`. FastAPI's exception handler system converts raised exceptions into JSON responses with the correct status code and headers.

Currently, the middleware handles these cases directly (returning JSONResponse), but the exception classes exist for use in service-layer code if needed.

---

#### SQLAlchemy & Database (7 Questions)

**Q18: Why did you use SQLAlchemy 2.0 async instead of raw SQL?**

- **Model-based**: Tables are defined as Python classes. Changes are tracked automatically.
- **Event system**: The `do_orm_execute` event enables automatic tenant filtering at the ORM level -- impossible with raw SQL.
- **Relationship loading**: `selectin` loading fetches related objects in a single additional query (no N+1 problem).
- **Migration support**: Alembic reads model metadata to auto-generate migration scripts.
- **Safety**: Parameterized queries prevent SQL injection. ORM operations are type-checked.
- **Async support**: SQLAlchemy 2.0 natively supports async engines and sessions via `asyncpg`.

**Q19: What is `expire_on_commit=False` and why is it needed?**

After `session.commit()`, SQLAlchemy normally "expires" all loaded attributes. The next attribute access triggers a lazy reload from the database.

In async mode, this lazy reload fails because async sessions do not support implicit I/O (you cannot `await` inside a property access). Setting `expire_on_commit=False` keeps attributes in memory after commit, preventing this error.

The trade-off is that committed objects might become stale if another process modifies them. We accept this because each request has its own session with a short lifetime.

**Q20: Explain the connection pool configuration.**

```python
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,      # 20 connections kept ready
    max_overflow=10,   # 10 extra connections allowed under heavy load
)
```

- **pool_size=20**: The engine maintains 20 persistent connections to PostgreSQL. Requests that need a connection borrow one from the pool and return it when done. This is much faster than creating a new TCP connection per request.
- **max_overflow=10**: Under heavy load, up to 10 additional connections can be created temporarily (total max: 30). These overflow connections are closed after use.
- **Total max connections**: 20 + 10 = 30 concurrent database connections.

**Q21: Why UUID primary keys instead of auto-incrementing integers?**

- **Security**: UUIDs prevent enumeration attacks. With integers, an attacker can guess valid IDs (1, 2, 3...). With UUIDs, they cannot.
- **Distributed systems**: UUIDs can be generated client-side without coordinating with the database. This matters for horizontal scaling and batch inserts.
- **Multi-tenancy**: UUIDs are globally unique. If tenants' data were ever merged (e.g., for analytics), there would be no ID collisions.
- **PostgreSQL support**: PostgreSQL has native UUID type and `gen_random_uuid()` function for server-side generation.

**Q22: Why `Numeric(10, 2)` for price instead of Float?**

Floating-point numbers have precision issues:
```python
>>> 0.1 + 0.2
0.30000000000000004  # Not exactly 0.3!
```

For currency, even a tiny precision error can compound over thousands of transactions. `Numeric(10, 2)` stores exact decimal values:
- Up to 10 digits total, 2 after the decimal point
- Max value: 99,999,999.99
- Precision is exact (no rounding errors)

Pydantic's `Decimal` type matches this, ensuring precision throughout the stack.

**Q23: How does Alembic work with async SQLAlchemy?**

Alembic's `env.py` is configured for async:

1. It imports `Base` and all models (so `Base.metadata` contains all table definitions)
2. It overrides `sqlalchemy.url` from `app.config.settings` (not `alembic.ini`)
3. The `run_migrations_online()` function creates an async engine and runs migrations in `asyncio.run()`
4. `connection.run_sync(do_run_migrations)` bridges async and sync -- Alembic's migration engine is synchronous, but we use an async connection

When you run `alembic revision --autogenerate`, Alembic compares `Base.metadata` (from your Python models) against the actual database schema and generates a migration script with the differences.

**Q24: What is `selectin` loading and why did you choose it for relationships?**

```python
author = relationship("Author", lazy="selectin")
```

SQLAlchemy offers several relationship loading strategies:
- **lazy** (default): Executes a SELECT for each access (N+1 problem)
- **joined**: Uses JOIN in the original query (bloats result set)
- **subquery**: Uses a subquery (one extra query)
- **selectin**: Uses `SELECT ... WHERE id IN (...)` (one extra query, most efficient)

`selectin` was chosen because:
- It avoids the N+1 problem (one query fetches all related authors for all books in the result)
- It does not bloat the original query with JOINs
- It works well with async sessions (no lazy loading issues)
- It is the recommended strategy for async SQLAlchemy

---

#### Rate Limiting (7 Questions)

**Q25: Why did you implement rate limiting? Why per-tenant?**

Rate limiting prevents abuse and ensures fair resource allocation. In a multi-tenant system, a single tenant could send millions of requests and degrade the service for everyone (noisy neighbor problem).

Per-tenant rate limiting means each tenant gets an independent quota. If Tenant A exhausts their limit, Tenant B is unaffected. This is demonstrated in `test_different_tenants_have_independent_limits`.

**Q26: Explain the sliding window algorithm vs fixed window.**

**Fixed window (INCR + EXPIRE):**
```
Window 1: [0s ..... 60s]   Window 2: [60s ..... 120s]
                     ^                ^
              99 reqs at 59s   100 reqs at 61s
              = 199 requests in 2 seconds!
```
The boundary between windows can be exploited. A client can send their entire quota at the end of one window and the beginning of the next, effectively doubling their allowed rate.

**Sliding window (sorted sets):**
```
At any moment, the window is [now - 60s ... now]
|============== 60 seconds ==============|
          The window slides with time
No fixed boundary = no burst exploitation
```
The window moves with the current time. Requests are tracked individually by timestamp. This provides a truly smooth rate limit without exploitable boundaries.

**Q27: Walk me through the Lua script line by line.**

```lua
local key = KEYS[1]                    -- "ratelimit:<tenant-uuid>"
local now_ms = tonumber(ARGV[1])       -- Current time in milliseconds
local window_start = tonumber(ARGV[2]) -- now_ms - 60000 (60 seconds ago)
local limit = tonumber(ARGV[3])        -- 100 (free) or 1000 (pro)
local window_ttl = tonumber(ARGV[4])   -- 60 (seconds)

-- Remove all entries with score (timestamp) older than window start
redis.call('ZREMRANGEBYSCORE', key, 0, window_start)

-- Count how many requests remain in the current window
local current_count = redis.call('ZCARD', key)

-- If at or over limit, reject
if current_count >= limit then
    -- Find the oldest entry to calculate when the client can retry
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_after_ms = 0
    if #oldest > 0 then
        -- Retry after = when the oldest entry will expire
        retry_after_ms = tonumber(oldest[2]) + (window_ttl * 1000) - now_ms
    end
    return {0, current_count, retry_after_ms}  -- {rejected, count, retry_ms}
end

-- Under limit: add this request with current timestamp as score
-- Random suffix makes the member unique (sorted sets need unique members)
redis.call('ZADD', key, now_ms, now_ms .. ':' .. math.random(1000000))

-- Set expiry on the key so it auto-cleans if tenant stops sending requests
redis.call('EXPIRE', key, window_ttl + 1)

return {1, current_count + 1, 0}  -- {allowed, new_count, no_retry}
```

**Q28: Why does the member need a random suffix?**

Redis sorted sets require unique members. If two requests arrive at the exact same millisecond, they would have the same member value. `ZADD` would overwrite the first entry instead of adding a second one, causing us to under-count requests.

By appending `:random_number`, each entry is unique: `"1712345000000:482937"` vs `"1712345000000:129384"`.

**Q29: What happens if Redis goes down?**

The rate limiter wraps Redis operations in a try/except. If Redis is unreachable:
1. The `EVALSHA` call will throw a connection error
2. The middleware currently does not catch this -- it would propagate as a 500 Internal Server Error

**In production, you would want to:**
- Catch the Redis error and either **allow** the request (fail open) or **reject** it (fail closed)
- Fail open is usually preferred for rate limiting -- it is better to temporarily allow unlimited requests than to block all requests
- Add a health check that monitors Redis connectivity
- Use Redis Sentinel or Redis Cluster for high availability

**Q30: How do you handle the `NoScriptError` case?**

Redis can evict the Lua script from its cache (e.g., after `SCRIPT FLUSH` or memory pressure). When `EVALSHA` is called with a SHA that Redis does not recognize, it throws `NoScriptError`.

The `check_rate_limit` method catches this:
```python
except aioredis.exceptions.NoScriptError:
    self._script_sha = None          # Clear cached SHA
    script_sha = await self._ensure_script()  # Re-load script
    result = await self.redis.evalsha(...)     # Retry
```

This makes the rate limiter self-healing -- it automatically recovers from script eviction without manual intervention.

**Q31: Why did you set the EXPIRE to `window_ttl + 1` instead of `window_ttl`?**

If the TTL equals the window size exactly, there is a race condition: the key might expire just before the cleanup step (`ZREMRANGEBYSCORE`) runs, causing Redis to delete the entire sorted set. Adding 1 second of buffer ensures the key outlives the window, giving the cleanup step a chance to run first.

---

#### Security (5 Questions)

**Q32: How is the admin API key validated?**

The `require_admin` dependency in `app/api/deps.py`:
```python
async def require_admin(x_admin_key: str = Header(...)):
    if not x_admin_key or x_admin_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing admin API key")
```

This is a simple shared secret. The key is stored in environment variables (not hardcoded in source). Endpoints use it as `dependencies=[Depends(require_admin)]`.

**In production, you would:**
- Use JWT tokens with expiration
- Implement role-based access control (RBAC)
- Use OAuth2 or OpenID Connect
- Hash the API key instead of comparing plaintext

**Q33: How are tenant API keys generated?**

```python
api_key = secrets.token_urlsafe(32)
```

`secrets.token_urlsafe(32)` generates 32 random bytes, base64url-encoded (43 characters). It uses the operating system's cryptographically secure random number generator (`/dev/urandom` on Linux, `CryptGenRandom` on Windows).

The API key is shown **once** when the tenant is created. It should be stored securely by the admin. Currently, the key is stored in plaintext in the database -- in production, it should be hashed (like passwords).

**Q34: Why do you use 403 for missing tenant instead of 401?**

- **401 Unauthorized**: "I do not know who you are" (authentication failure -- typically requires a `WWW-Authenticate` header)
- **403 Forbidden**: "I know who you are, but you are not allowed" (authorization failure)

We use 403 because the tenant header is not an authentication mechanism -- it identifies which tenant context to use. A missing tenant header means the request cannot be processed (no tenant context), which is an authorization/access issue, not an authentication one.

**Q35: What security risks exist and how would you address them in production?**

| Risk | Current State | Production Fix |
|---|---|---|
| Admin API key in plaintext | Stored in .env | Use secret manager (AWS Secrets Manager, HashiCorp Vault) |
| Tenant API key in plaintext DB | Stored as-is in `tenants` table | Hash with bcrypt/argon2 before storing |
| No request authentication | Any request with a valid tenant ID works | Add JWT/OAuth2 authentication |
| No HTTPS | Running on HTTP | Add TLS termination via reverse proxy (nginx, Cloudflare) |
| SQL injection | Mitigated by SQLAlchemy ORM | Continue using parameterized queries, add input sanitization |
| No CORS configuration | Not configured | Add CORSMiddleware with specific origins |
| Admin search has raw `ilike` | `Book.title.ilike(f"%{search}%")` | Validate/sanitize search input |

**Q36: Why do you use UUID for tenant_id in the header instead of the API key?**

The `X-Tenant-ID` header identifies *which* tenant to operate as. The API key is for *authentication* (proving you are authorized to act as that tenant). Currently, the project only implements identification, not authentication.

In a production system:
- `X-Tenant-ID` or subdomain would identify the tenant
- `Authorization: Bearer <jwt>` would authenticate the user
- The JWT would contain the tenant_id claim, eliminating the need for a separate header

---

#### Testing (5 Questions)

**Q37: Why do you use real databases in tests instead of mocks?**

- **Integration confidence**: Mocking SQLAlchemy would not test actual SQL generation, including the `do_orm_execute` event listener (the critical tenant isolation mechanism)
- **The event listener is the core feature**: Testing it with mocks would be testing the mock, not the feature
- **Redis Lua scripts**: Cannot be unit-tested -- they only run inside Redis
- **Database constraints**: Foreign keys, unique constraints, and indexes are only enforced by the real database
- **Trade-off**: Slower tests, but much higher confidence that the system actually works

**Q38: How do test fixtures ensure isolation between tests?**

1. **`setup_database` (autouse)**: Before each test, creates all tables. After each test, drops and recreates all tables. This guarantees a clean slate.
2. **`clear_redis` (autouse)**: Deletes all `ratelimit:*` keys before and after each test.
3. **`client`**: Clears the tenant cache (`_tenant_cache.clear()`) and dependency overrides after each test.
4. **Unique names**: Tenant fixtures use `uuid.uuid4().hex[:6]` suffixes to avoid name collisions.

**Q39: How does `dependency_overrides` work in tests?**

FastAPI allows replacing any dependency at runtime:
```python
app.dependency_overrides[get_db_session] = override_get_db
```

When the app calls `Depends(get_db_session)`, it gets `override_get_db` instead. This lets tests inject the test database session without modifying application code. Overrides are cleared after each test with `app.dependency_overrides.clear()`.

**Q40: Why are tenant isolation tests the most important?**

In a multi-tenant system, data leakage is catastrophic:
- **Legal liability**: Exposing one customer's data to another can violate GDPR, HIPAA, or contractual agreements
- **Trust destruction**: A single leakage incident can destroy customer trust permanently
- **The bug is silent**: Unlike a crash, a data leak might go undetected for months

The isolation tests exhaustively cover every access pattern: listing, direct ID access, update, and delete. They prove that even with the exact ID of another tenant's record, cross-tenant access returns 404 (indistinguishable from "does not exist").

**Q41: How would you add more tests to this project?**

Priority additions:
- **Load testing** with Locust: verify rate limits under concurrent load
- **Fuzzing**: send malformed UUIDs, SQL injection payloads, extremely long strings
- **Tenant cache tests**: verify cache TTL behavior, cache invalidation on tenant update
- **Migration tests**: verify `alembic upgrade head` and `alembic downgrade base` are reversible
- **Error handling tests**: database disconnection, Redis timeout, concurrent tenant deletion

---

#### Docker & Deployment (5 Questions)

**Q42: Explain your Docker setup.**

Three services defined in `docker-compose.yml`:

1. **db** (PostgreSQL 16 Alpine): Persistent volume for data, health check with `pg_isready`, exposed on port 5433 (to avoid conflicts with local PostgreSQL on 5432)
2. **redis** (Redis 7 Alpine): Health check with `redis-cli ping`, exposed on port 6379
3. **api** (Python 3.12 slim): Built from Dockerfile, depends on db and redis (with health check conditions), source code mounted as volume for live reload, runs Uvicorn with `--reload`

**Q43: Why does the Dockerfile copy requirements.txt before the source code?**

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

Docker caches each layer. By copying `requirements.txt` first and installing dependencies in a separate layer:
- If only source code changes (not dependencies), Docker reuses the cached dependency layer
- `pip install` only runs when `requirements.txt` changes
- This dramatically speeds up rebuilds during development (from minutes to seconds)

**Q44: Why `depends_on` with `condition: service_healthy`?**

```yaml
depends_on:
  db:
    condition: service_healthy
```

Without health checks, Docker only waits for the container to *start*, not for the service inside to be *ready*. PostgreSQL takes a few seconds to initialize. Without the health check condition, the API container would crash trying to connect to a PostgreSQL that is still starting up.

The health checks (`pg_isready` for PostgreSQL, `redis-cli ping` for Redis) verify the service is actually accepting connections before starting the API.

**Q45: How would you deploy this in production?**

1. **Container orchestration**: Kubernetes (EKS/GKE) or AWS ECS for auto-scaling and rolling deployments
2. **Database**: AWS RDS or Cloud SQL for managed PostgreSQL (automated backups, failover)
3. **Redis**: AWS ElastiCache or Memorystore for managed Redis (with replication)
4. **Reverse proxy**: nginx or AWS ALB for TLS termination, load balancing
5. **CI/CD**: GitHub Actions or GitLab CI for automated testing and deployment
6. **Monitoring**: Prometheus + Grafana for metrics, Sentry for error tracking
7. **Secrets**: AWS Secrets Manager or HashiCorp Vault for API keys and database credentials
8. **Environment**: Separate staging and production environments with different .env files

**Q46: Why Python 3.12-slim and not 3.12-alpine for the Dockerfile?**

Alpine uses `musl` libc instead of `glibc`. Many Python packages (especially those with C extensions like `asyncpg`, `hiredis`) compile against `glibc`. Using Alpine would require installing build tools and compiling from source, resulting in:
- Larger build times
- Potential compatibility issues
- Larger final image (after installing build dependencies)

`python:3.12-slim` is a Debian-based image with `glibc`, pre-built wheels install instantly, and the image is still reasonably small (~150MB).

---

### 10.2 "Explain Your Project" (2-Minute Pitch)

> "I built a multi-tenant bookstore API -- think of it as the backend for a platform like Shopify, but for bookstores. Multiple organizations share the same API and database, but each one's data is completely isolated from the others.
>
> The tech stack is **FastAPI** with **async SQLAlchemy** and **PostgreSQL** for the API and data layer, plus **Redis** for per-tenant rate limiting. Everything runs in **Docker Compose** with health checks.
>
> The architectural centerpiece is how I handle tenant isolation. I use **row-level multi-tenancy** -- all tenants share the same tables, with a `tenant_id` column on every tenant-scoped table. Instead of manually adding `WHERE tenant_id = X` to every query (which is error-prone), I built a **SQLAlchemy event listener** that automatically injects the tenant filter into every ORM query before it hits the database. The service layer has zero awareness of multi-tenancy -- it just writes standard queries, and the filter is applied transparently.
>
> For rate limiting, I implemented a **sliding window algorithm using Redis sorted sets and a Lua script**. Each tenant gets an independent rate limit based on their pricing tier -- free gets 100 requests per minute, pro gets 1000. The Lua script executes atomically in Redis, preventing race conditions under concurrent load.
>
> The middleware pipeline runs in a specific order: first, the tenant resolver identifies which tenant the request belongs to (from the `X-Tenant-ID` header), then the rate limiter checks their quota. FastAPI's dependency injection system then creates a tenant-scoped database session that the event listener uses for automatic filtering.
>
> I wrote comprehensive tests, with the most important ones proving **tenant isolation** -- that Tenant A cannot list, access by ID, update, or delete Tenant B's data under any circumstance. There are also tests for the rate limiter proving that exhausting one tenant's limit does not affect others.
>
> The project also has admin endpoints that bypass tenant filtering for cross-tenant visibility, and a tenant management API for onboarding/offboarding with soft-delete."

---

### 10.3 "Walk Me Through the Code"

**Step-by-step walkthrough for: "What happens when Tenant A sends `GET /books/`?"**

1. **Request arrives** at `localhost:8000/books/` with header `X-Tenant-ID: <tenant-A-uuid>`

2. **TenantResolverMiddleware** (`app/middleware/tenant_resolver.py`):
   - Checks if `/books/` is a public path -- it is not
   - Extracts `X-Tenant-ID` from headers
   - Calls `_resolve_tenant(tenant_id)`:
     - Checks in-memory cache -- cache miss on first request
     - Creates a new session, queries `SELECT * FROM tenants WHERE id = :id`
     - Converts result to a dict, caches it with current timestamp
   - Validates tenant is active and not deleted
   - Sets `request.state.tenant = {"id": uuid, "name": "...", "tier": "free", ...}`

3. **RateLimitMiddleware** (`app/middleware/rate_limiter.py`):
   - Reads `request.state.tenant` (set above)
   - Calls `RedisRateLimiter.check_rate_limit(tenant_id, "free")`
   - Executes Lua script on Redis sorted set `ratelimit:<tenant-A-uuid>`:
     - Removes entries older than 60 seconds
     - Counts remaining: e.g., 42 requests
     - 42 < 100 (free limit) -- allowed
     - Adds current timestamp to the sorted set
   - Returns `RateLimitResult(allowed=True, current_count=43, limit=100)`
   - Calls `await call_next(request)` to proceed to the route

4. **FastAPI Router** matches `GET /books/` to `books.list_books`

5. **Dependency Resolution** (`app/api/deps.py`):
   - `get_current_tenant(request)` -- extracts tenant dict from `request.state`
   - `get_tenant_session(tenant, session)`:
     - Creates `AsyncSession` from factory
     - Sets `session.info["tenant_id"] = tenant["id"]`
     - Yields the session

6. **Route Handler** (`app/api/routes/books.py: list_books`):
   - Calls `book_service.get_books(session, offset=0, limit=20)`

7. **Service Layer** (`app/services/book_service.py: get_books`):
   - Executes `select(func.count()).select_from(Book)` and `select(Book).offset(0).limit(20)`

8. **do_orm_execute Event Listener** (`app/database.py: _apply_tenant_filter`):
   - Fires before the query executes
   - Reads `session.info["tenant_id"]` = Tenant A's UUID
   - Applies `with_loader_criteria(TenantMixin, lambda cls: cls.tenant_id == tenant_a_id)`
   - Query becomes: `SELECT * FROM books WHERE tenant_id = :tenant_a_id LIMIT 20`

9. **PostgreSQL** executes the filtered query, returns only Tenant A's books

10. **Response**: Service returns `(books, total)`. Route handler serializes via `BookResponse.model_validate()`. RateLimitMiddleware adds headers:
    ```
    X-RateLimit-Limit: 100
    X-RateLimit-Remaining: 57
    X-RateLimit-Window: 60s
    ```

---

### 10.4 Common Follow-up Questions

**"What would you do differently?"**

> - **Authentication**: The current project uses API keys for tenant identification, not true authentication. I would add JWT-based authentication with refresh tokens, so individual users within a tenant can be identified.
> - **Caching**: The in-memory tenant cache does not sync across multiple API instances. I would use Redis for tenant caching instead.
> - **Rate limiter resilience**: Currently, if Redis is down, requests fail with a 500. I would add a fail-open circuit breaker.
> - **API key storage**: Tenant API keys are stored in plaintext. I would hash them with bcrypt.
> - **Observability**: I would add structured logging (structlog), distributed tracing (OpenTelemetry), and metrics (Prometheus).
> - **Pagination**: I would switch from offset-based to cursor-based pagination for better performance on large datasets.

**"How would you scale this?"**

> - **Horizontal scaling**: Run multiple Uvicorn workers behind a load balancer. The app is stateless (all state is in PostgreSQL and Redis).
> - **Database read replicas**: Route read queries to replicas, write queries to the primary.
> - **Redis Cluster**: Shard rate limit keys across multiple Redis nodes for higher throughput.
> - **Connection pooling**: Use PgBouncer between the app and PostgreSQL to multiplex connections.
> - **Sharding**: If row-level tenancy becomes a bottleneck (millions of rows), shard large tenants to dedicated databases.
> - **CDN/Caching**: For read-heavy workloads, add HTTP caching (ETag, Cache-Control) and a CDN.

**"What are the trade-offs?"**

> - **Row-level vs schema-per-tenant**: Simpler operations vs stronger isolation. Row-level has noisy neighbor risk.
> - **Automatic tenant filtering**: Impossible to forget, but also impossible to do a cross-tenant query without the admin bypass pattern.
> - **Sliding window vs fixed window rate limiting**: More accurate but uses more memory (one sorted set entry per request vs one counter per window).
> - **In-memory tenant cache**: Fast but does not sync across instances. A stale cache could allow a deactivated tenant to make requests for up to 60 seconds.
> - **Soft-delete for tenants**: Preserves data but never frees storage. Need a separate data retention policy.

**"How do you handle X edge case?"**

> - **Concurrent tenant creation with same slug**: The `slug` column has a UNIQUE constraint. PostgreSQL will reject the second INSERT with an IntegrityError, which FastAPI converts to a 500. In production, I would catch this and return a 409 Conflict.
> - **Very large sorted sets**: If a pro tenant sends 1000 requests per minute continuously, the sorted set has 1000 entries max (old entries are pruned). Memory is bounded.
> - **Clock skew between app servers**: The rate limiter uses `time.time()` from the app server, not Redis's clock. With multiple servers, minor clock skew could cause slightly inconsistent rate limiting. Using `redis.call('TIME')` inside the Lua script would fix this.

---

### 10.5 Scenario-Based Questions

**"What happens when Tenant A tries to access Tenant B's data?"**

> The request arrives with `X-Tenant-ID: <tenant-A-uuid>`. The middleware resolves Tenant A and stores it in `request.state.tenant`. The dependency injection sets `session.info["tenant_id"] = tenant_A_uuid`.
>
> When the service layer executes `select(Book).where(Book.id == tenant_b_book_id)`, the `do_orm_execute` event listener transforms it into:
> ```sql
> SELECT * FROM books WHERE id = :book_id AND tenant_id = :tenant_a_uuid
> ```
>
> Since the book belongs to Tenant B (`tenant_id = tenant_b_uuid`), the `AND tenant_id = tenant_a_uuid` filter excludes it. The query returns zero rows. The route handler receives `None` and returns **404 Not Found**.
>
> Critically, the response is identical to querying a book that does not exist at all -- the attacker cannot distinguish between "wrong tenant" and "nonexistent book."

**"What happens when Redis goes down?"**

> Currently, the `check_rate_limit` method will throw a `ConnectionError` when trying to execute `EVALSHA`. This exception propagates through the middleware and results in a **500 Internal Server Error** for all tenant-scoped requests.
>
> The health check endpoint (`/health`) would report `redis: unhealthy`.
>
> **To fix this**, I would add a try/except in the rate limit middleware:
> ```python
> try:
>     result = await _rate_limiter.check_rate_limit(...)
> except Exception:
>     # Fail open: allow the request when Redis is unavailable
>     return await call_next(request)
> ```
>
> This is the "fail open" pattern -- it is better to temporarily allow unlimited requests than to block all requests. You would also want alerting so the operations team knows Redis is down.

**"How do you add a new tenant-scoped model?"**

> 1. Create the model class inheriting from `TenantMixin` and `Base`:
>    ```python
>    class Review(TenantMixin, Base):
>        __tablename__ = "reviews"
>        id = mapped_column(UUID, primary_key=True)
>        # ... other columns
>    ```
> 2. Import it in `app/models/__init__.py` so Alembic discovers it
> 3. Create Pydantic schemas (ReviewCreate, ReviewResponse, ReviewUpdate)
> 4. Create a service layer (review_service.py)
> 5. Create route handlers (reviews.py)
> 6. Register the router in `main.py`
> 7. Generate and apply migration: `alembic revision --autogenerate -m "add reviews table" && alembic upgrade head`
>
> The new model automatically gets tenant filtering from the `do_orm_execute` event listener because it inherits from `TenantMixin`. No additional filtering code needed.

**"How would you add authentication?"**

> 1. Add a `users` table (with `tenant_id` from TenantMixin) for per-tenant user accounts
> 2. Implement password hashing with bcrypt/argon2
> 3. Add a `POST /auth/login` endpoint that validates credentials and returns a JWT
> 4. The JWT payload would include `tenant_id`, `user_id`, and `role`
> 5. Replace the `X-Tenant-ID` header with JWT-based tenant resolution:
>    ```python
>    async def get_current_user(token: str = Depends(oauth2_scheme)):
>        payload = jwt.decode(token)
>        return {"tenant_id": payload["tenant_id"], "user_id": payload["user_id"]}
>    ```
> 6. The tenant_id comes from the JWT, not a header -- so users cannot impersonate other tenants
> 7. Add role-based access control (RBAC) for fine-grained permissions within a tenant

---

### 10.6 Code Review Questions

**"Show me where tenant isolation happens"**

> Tenant isolation is enforced at three levels:
>
> 1. **Middleware** -- `app/middleware/tenant_resolver.py`, line 64-105: resolves tenant and rejects invalid/inactive tenants
> 2. **Dependency injection** -- `app/api/deps.py`, line 41-55: `get_tenant_session` sets `session.info["tenant_id"]`
> 3. **ORM event listener** -- `app/database.py`, line 72-100: `_apply_tenant_filter` injects `WHERE tenant_id = X` into every query
>
> The critical code is the event listener in `database.py`:
> ```python
> @event.listens_for(AsyncSession.sync_session_class, "do_orm_execute")
> def _apply_tenant_filter(orm_execute_state):
>     from app.models.base import TenantMixin
>     if orm_execute_state.is_column_load or orm_execute_state.is_relationship_load:
>         return
>     tenant_id = orm_execute_state.session.info.get("tenant_id")
>     skip_filter = orm_execute_state.session.info.get("skip_tenant_filter", False)
>     if tenant_id is not None and not skip_filter:
>         orm_execute_state.statement = orm_execute_state.statement.options(
>             with_loader_criteria(TenantMixin, lambda cls: cls.tenant_id == tenant_id, include_aliases=True)
>         )
> ```

**"Explain this Lua script line by line"**

See Question Q27 above for a complete line-by-line explanation.

**"Why did you use sorted sets?"**

> Redis sorted sets are the perfect data structure for sliding window rate limiting because:
>
> 1. **Each member has a score**: We use the timestamp as both the score and part of the member. This lets us query "all requests in the last 60 seconds" with `ZRANGEBYSCORE`.
> 2. **Efficient range deletion**: `ZREMRANGEBYSCORE key 0 window_start` removes all expired entries in O(log(N) + M) time (M = number removed).
> 3. **O(1) cardinality**: `ZCARD` returns the count of entries in constant time.
> 4. **Ordered**: Elements are sorted by score (timestamp), so `ZRANGE key 0 0` gives us the oldest entry (needed for calculating `retry_after`).
> 5. **No boundary exploitation**: Unlike `INCR + EXPIRE` (fixed window), sorted sets track individual request timestamps, providing a truly sliding window.
>
> The alternative (INCR + EXPIRE) is simpler but has a fundamental flaw: the window boundary can be exploited to double the effective rate limit.

---

## 11. Troubleshooting

### Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `connection refused` on startup | PostgreSQL or Redis not running | Start services: `docker-compose up db redis` or start locally |
| `relation "tenants" does not exist` | Migrations not applied | Run `alembic upgrade head` |
| `asyncpg.InvalidCatalogNameError: database "bookstore_db" does not exist` | Database not created | Run `createdb bookstore_db` (local) or check docker-compose |
| `403 Missing X-Tenant-ID header` | Forgot the tenant header in request | Add `-H "X-Tenant-ID: <uuid>"` to your curl command |
| `403 Invalid tenant identifier` | Tenant UUID does not exist in database | Create a tenant first via `POST /tenants/` |
| `410 Tenant has been deactivated` | Tenant was offboarded | Create a new tenant or reactivate the old one in the database |
| `422 Unprocessable Entity` | Request body validation failed | Check required fields and data types in the schema |
| `429 Too Many Requests` | Rate limit exceeded | Wait for the `Retry-After` seconds, or upgrade tenant to pro tier |
| `500 Internal Server Error` from Redis | Redis connection lost or Lua script evicted | Check Redis connectivity; the script auto-reloads on `NoScriptError` |
| `ModuleNotFoundError` | Virtual environment not activated or dependencies not installed | Activate venv and run `pip install -r requirements.txt` |
| `sqlalchemy.exc.IntegrityError` on tenant creation | Duplicate name, slug, or api_key | Use unique values for name and slug |
| Tenant cache serving stale data | Tenant was modified but cache TTL hasn't expired | Wait 60 seconds, or clear `_tenant_cache` manually (in tests, this is done automatically) |
| Tests fail with `connection refused` | Test database or Redis not running | Tests use the real database. Ensure PostgreSQL and Redis are running. |
| Alembic `Target database is not up to date` | Unapplied migrations exist | Run `alembic upgrade head` before generating new migrations |
| `asyncpg` connection pool exhausted | More than 30 concurrent connections | Increase `pool_size` / `max_overflow` or use PgBouncer |
| Docker compose port conflict on 5432 | Local PostgreSQL already using port 5432 | Docker maps to 5433 for this reason. Use `localhost:5433` for Docker PostgreSQL. |

### Debugging Tips

```bash
# Check if PostgreSQL is accepting connections
pg_isready -h localhost -p 5432

# Check if Redis is running
redis-cli ping

# View SQLAlchemy generated SQL (already enabled with echo=True)
# Look for SQL output in the terminal where uvicorn is running

# Check current Alembic migration version
alembic current

# View rate limit state for a tenant
redis-cli ZRANGE "ratelimit:<tenant-uuid>" 0 -1 WITHSCORES
redis-cli ZCARD "ratelimit:<tenant-uuid>"

# Reset rate limit for a tenant
redis-cli DEL "ratelimit:<tenant-uuid>"

# Check Docker container health
docker-compose ps
docker-compose logs db
docker-compose logs redis
```

---

*This documentation covers the complete codebase of the Multi-Tenant Bookstore API project. Every file, pattern, and design decision is explained to serve as both a reference guide and interview preparation material.*
