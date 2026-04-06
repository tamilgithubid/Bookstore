const API_BASE = "http://localhost:8000";

class ApiClient {
  constructor() {
    this.tenantId = localStorage.getItem("tenantId") || "";
    this.adminKey = "super-secret-admin-key-change-in-production";
  }

  setTenantId(id) {
    this.tenantId = id;
    localStorage.setItem("tenantId", id);
  }

  getTenantId() {
    return this.tenantId;
  }

  async request(path, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...options.headers,
    };

    if (this.tenantId && !options.skipTenant) {
      headers["X-Tenant-ID"] = this.tenantId;
    }

    if (options.admin) {
      headers["X-Admin-Key"] = this.adminKey;
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    // Extract rate limit info
    const rateLimit = {
      limit: res.headers.get("X-RateLimit-Limit"),
      remaining: res.headers.get("X-RateLimit-Remaining"),
    };

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      const err = new Error(error.detail || "API Error");
      err.status = res.status;
      err.rateLimit = rateLimit;
      throw err;
    }

    if (res.status === 204) return { rateLimit };

    const data = await res.json();
    data._rateLimit = rateLimit;
    return data;
  }

  // Health
  health() {
    return this.request("/health", { skipTenant: true });
  }

  // Tenants (Admin)
  listTenants() {
    return this.request("/tenants/?limit=100", { admin: true, skipTenant: true });
  }
  createTenant(data) {
    return this.request("/tenants/", {
      method: "POST",
      body: JSON.stringify(data),
      admin: true,
      skipTenant: true,
    });
  }
  deleteTenant(id) {
    return this.request(`/tenants/${id}`, {
      method: "DELETE",
      admin: true,
      skipTenant: true,
    });
  }

  // Admin
  adminStats() {
    return this.request("/admin/stats", { admin: true, skipTenant: true });
  }
  adminBooks(search = "") {
    const q = search ? `?search=${encodeURIComponent(search)}` : "";
    return this.request(`/admin/books${q}`, { admin: true, skipTenant: true });
  }

  // Books
  listBooks(offset = 0, limit = 20) {
    return this.request(`/books/?offset=${offset}&limit=${limit}`);
  }
  getBook(id) {
    return this.request(`/books/${id}`);
  }
  createBook(data) {
    return this.request("/books/", { method: "POST", body: JSON.stringify(data) });
  }
  updateBook(id, data) {
    return this.request(`/books/${id}`, { method: "PUT", body: JSON.stringify(data) });
  }
  deleteBook(id) {
    return this.request(`/books/${id}`, { method: "DELETE" });
  }

  // Authors
  listAuthors(offset = 0, limit = 100) {
    return this.request(`/authors/?offset=${offset}&limit=${limit}`);
  }
  createAuthor(data) {
    return this.request("/authors/", { method: "POST", body: JSON.stringify(data) });
  }
  updateAuthor(id, data) {
    return this.request(`/authors/${id}`, { method: "PUT", body: JSON.stringify(data) });
  }
  deleteAuthor(id) {
    return this.request(`/authors/${id}`, { method: "DELETE" });
  }

  // Categories
  listCategories(offset = 0, limit = 100) {
    return this.request(`/categories/?offset=${offset}&limit=${limit}`);
  }
  createCategory(data) {
    return this.request("/categories/", { method: "POST", body: JSON.stringify(data) });
  }
  updateCategory(id, data) {
    return this.request(`/categories/${id}`, { method: "PUT", body: JSON.stringify(data) });
  }
  deleteCategory(id) {
    return this.request(`/categories/${id}`, { method: "DELETE" });
  }
}

export const api = new ApiClient();
