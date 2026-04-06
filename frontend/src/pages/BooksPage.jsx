import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { api } from "../api/client";
import { Plus, Pencil, Trash2, BookOpen, Save, DollarSign, Loader2, ChevronLeft, ChevronRight, Search } from "lucide-react";
import toast from "react-hot-toast";
import TenantGuard from "../components/TenantGuard";
import Modal from "../components/Modal";
import { GlowButton } from "../components/flexui/glow-button";
import { useTenant } from "../context/TenantContext";

function BookForm({ book, authors, categories, onSave, onCancel, isLoading }) {
  const [form, setForm] = useState({
    title: book?.title || "",
    isbn: book?.isbn || "",
    description: book?.description || "",
    price: book?.price || "",
    author_id: book?.author_id || "",
    category_id: book?.category_id || "",
  });

  return (
    <Modal
      title={book ? "Edit Book" : "Add New Book"}
      icon={BookOpen}
      onClose={onCancel}
      footer={
        <>
          <button onClick={onCancel} className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer">Cancel</button>
          <button
            onClick={() => onSave({ ...form, price: parseFloat(form.price) })}
            disabled={!form.title || !form.price || !form.author_id || !form.category_id || isLoading}
            className="px-5 py-2 text-sm font-semibold text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 cursor-pointer"
          >
            {isLoading ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
            {book ? "Update" : "Create"}
          </button>
        </>
      }
    >
      <div className="grid grid-cols-2 gap-4">
        <div className="col-span-2">
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Title *</label>
          <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Enter book title" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">ISBN</label>
          <input value={form.isbn} onChange={(e) => setForm({ ...form, isbn: e.target.value })} placeholder="9780747532743" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all font-mono" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Price *</label>
          <input type="number" step="0.01" min="0.01" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} placeholder="29.99" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Author *</label>
          <select value={form.author_id} onChange={(e) => setForm({ ...form, author_id: e.target.value })} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all bg-white">
            <option value="">Select author</option>
            {authors?.items?.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Category *</label>
          <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all bg-white">
            <option value="">Select category</option>
            {categories?.items?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
        <div className="col-span-2">
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Description</label>
          <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Brief description..." rows={3} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all resize-none" />
        </div>
      </div>
    </Modal>
  );
}

export default function BooksPage() {
  const [showForm, setShowForm] = useState(false);
  const [editBook, setEditBook] = useState(null);
  const [page, setPage] = useState(0);
  const queryClient = useQueryClient();
  const { tenantId } = useTenant();
  const limit = 10;

  const { data, isLoading } = useQuery({
    queryKey: ["books", page, tenantId],
    queryFn: () => api.listBooks(page * limit, limit),
    enabled: !!tenantId,
  });
  const { data: authors } = useQuery({ queryKey: ["authors", tenantId], queryFn: () => api.listAuthors(), enabled: !!tenantId });
  const { data: categories } = useQuery({ queryKey: ["categories", tenantId], queryFn: () => api.listCategories(), enabled: !!tenantId });

  const createMut = useMutation({
    mutationFn: (d) => api.createBook(d),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["books"] }); setShowForm(false); toast.success("Book created!"); },
    onError: (e) => toast.error(e.message),
  });
  const updateMut = useMutation({
    mutationFn: ({ id, data }) => api.updateBook(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["books"] }); setEditBook(null); toast.success("Book updated!"); },
    onError: (e) => toast.error(e.message),
  });
  const deleteMut = useMutation({
    mutationFn: (id) => api.deleteBook(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["books"] }); toast.success("Book deleted!"); },
    onError: (e) => toast.error(e.message),
  });

  const rateLimit = data?._rateLimit;
  const totalPages = Math.ceil((data?.total || 0) / limit);

  return (
    <TenantGuard>
      <div className="animate-fade-in-up">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-100 rounded-xl flex items-center justify-center">
                <BookOpen size={20} className="text-blue-600" />
              </div>
              Books
            </h2>
            <p className="text-sm text-gray-500 mt-1 ml-[52px]">{data?.total || 0} books in this tenant</p>
          </div>
          <div className="flex items-center gap-3">
            {rateLimit?.limit && (
              <div className="px-3 py-1.5 bg-amber-50 border border-amber-200 rounded-full text-xs font-semibold text-amber-700">
                {rateLimit.remaining}/{rateLimit.limit} requests left
              </div>
            )}
            <GlowButton onClick={() => setShowForm(true)} glowColor="rgba(59,130,246,0.5)">
              <Plus size={16} /> Add Book
            </GlowButton>
          </div>
        </div>

        {/* Table */}
        {isLoading ? (
          <div className="flex items-center justify-center py-20 text-gray-400 gap-2">
            <Loader2 size={20} className="animate-spin" /> Loading books...
          </div>
        ) : (
          <div className="bg-white border border-gray-200/80 rounded-2xl shadow-xs overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-gray-50/80">
                  <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Title</th>
                  <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Author</th>
                  <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Category</th>
                  <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">ISBN</th>
                  <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Price</th>
                  <th className="text-right px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {data?.items?.map((book, i) => (
                  <tr key={book.id} className="hover:bg-primary-50/30 transition-colors" style={{ animationDelay: `${i * 30}ms` }}>
                    <td className="px-5 py-4 font-semibold text-gray-900 text-sm">{book.title}</td>
                    <td className="px-5 py-4 text-sm text-gray-600">{book.author?.name || "—"}</td>
                    <td className="px-5 py-4">
                      <span className="px-2.5 py-1 bg-gray-100 text-gray-600 rounded-lg text-xs font-medium">{book.category?.name || "—"}</span>
                    </td>
                    <td className="px-5 py-4 text-xs text-gray-400 font-mono">{book.isbn || "—"}</td>
                    <td className="px-5 py-4">
                      <span className="flex items-center gap-0.5 text-emerald-600 font-bold text-sm">
                        <DollarSign size={13} />{parseFloat(book.price).toFixed(2)}
                      </span>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex justify-end gap-1">
                        <button onClick={() => setEditBook(book)} className="p-2 rounded-lg hover:bg-gray-100 text-gray-400 hover:text-primary-600 transition-all cursor-pointer" title="Edit">
                          <Pencil size={15} />
                        </button>
                        <button onClick={() => { if (confirm("Delete this book?")) deleteMut.mutate(book.id); }} className="p-2 rounded-lg hover:bg-red-50 text-gray-400 hover:text-red-500 transition-all cursor-pointer" title="Delete">
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
                {(!data?.items || data.items.length === 0) && (
                  <tr>
                    <td colSpan={6} className="text-center py-16 text-gray-400">
                      <BookOpen size={40} className="mx-auto mb-3 text-gray-200" />
                      <p>No books yet. Click "Add Book" to create one.</p>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between px-5 py-3 border-t border-gray-100 bg-gray-50/50">
                <span className="text-xs text-gray-500">Page {page + 1} of {totalPages}</span>
                <div className="flex gap-2">
                  <button disabled={page === 0} onClick={() => setPage(p => p - 1)} className="p-2 rounded-lg border border-gray-200 hover:bg-white text-gray-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer">
                    <ChevronLeft size={16} />
                  </button>
                  <button disabled={(page + 1) * limit >= data?.total} onClick={() => setPage(p => p + 1)} className="p-2 rounded-lg border border-gray-200 hover:bg-white text-gray-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer">
                    <ChevronRight size={16} />
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {showForm && <BookForm authors={authors} categories={categories} onSave={(d) => createMut.mutate(d)} onCancel={() => setShowForm(false)} isLoading={createMut.isPending} />}
        {editBook && <BookForm book={editBook} authors={authors} categories={categories} onSave={(d) => updateMut.mutate({ id: editBook.id, data: d })} onCancel={() => setEditBook(null)} isLoading={updateMut.isPending} />}
      </div>
    </TenantGuard>
  );
}
