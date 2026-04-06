import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { api } from "../api/client";
import { Plus, Pencil, Trash2, FolderOpen, Save, Loader2, Tag } from "lucide-react";
import toast from "react-hot-toast";
import TenantGuard from "../components/TenantGuard";
import Modal from "../components/Modal";
import { TiltCard } from "../components/flexui/tilt-card";
import { BorderBeam } from "../components/flexui/border-beam";
import { GlowButton } from "../components/flexui/glow-button";
import { useTenant } from "../context/TenantContext";

function CatForm({ category, onSave, onCancel, isLoading }) {
  const [form, setForm] = useState({ name: category?.name || "", description: category?.description || "" });

  return (
    <Modal title={category ? "Edit Category" : "Add New Category"} icon={FolderOpen} onClose={onCancel}
      footer={
        <>
          <button onClick={onCancel} className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer">Cancel</button>
          <button onClick={() => onSave(form)} disabled={!form.name || isLoading} className="px-5 py-2 text-sm font-semibold text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors disabled:opacity-50 flex items-center gap-2 cursor-pointer">
            {isLoading ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
            {category ? "Update" : "Create"}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Name *</label>
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Category name" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Description</label>
          <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Description..." rows={2} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all resize-none" />
        </div>
      </div>
    </Modal>
  );
}

const colors = [
  { beam: "#6366f1", icon: "from-indigo-500 to-violet-600", spotlight: "99,102,241" },
  { beam: "#10b981", icon: "from-emerald-500 to-teal-600", spotlight: "16,185,129" },
  { beam: "#f59e0b", icon: "from-amber-500 to-orange-500", spotlight: "245,158,11" },
  { beam: "#ec4899", icon: "from-pink-500 to-rose-500", spotlight: "236,72,153" },
  { beam: "#8b5cf6", icon: "from-purple-500 to-violet-600", spotlight: "139,92,246" },
];

export default function CategoriesPage() {
  const [showForm, setShowForm] = useState(false);
  const [editCat, setEditCat] = useState(null);
  const qc = useQueryClient();
  const { tenantId } = useTenant();

  const { data, isLoading } = useQuery({ queryKey: ["categories", tenantId], queryFn: () => api.listCategories(), enabled: !!tenantId });
  const createMut = useMutation({ mutationFn: (d) => api.createCategory(d), onSuccess: () => { qc.invalidateQueries({ queryKey: ["categories"] }); setShowForm(false); toast.success("Category created!"); }, onError: (e) => toast.error(e.message) });
  const updateMut = useMutation({ mutationFn: ({ id, data }) => api.updateCategory(id, data), onSuccess: () => { qc.invalidateQueries({ queryKey: ["categories"] }); setEditCat(null); toast.success("Category updated!"); }, onError: (e) => toast.error(e.message) });
  const deleteMut = useMutation({ mutationFn: (id) => api.deleteCategory(id), onSuccess: () => { qc.invalidateQueries({ queryKey: ["categories"] }); toast.success("Category deleted!"); }, onError: (e) => toast.error(e.message) });

  return (
    <TenantGuard>
      <div className="animate-fade-in-up">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl flex items-center justify-center shadow-lg shadow-emerald-500/25 animate-float">
                <FolderOpen size={20} className="text-white" />
              </div>
              Categories
            </h2>
            <p className="text-sm text-gray-500 mt-1 ml-[52px]">{data?.total || 0} categories</p>
          </div>
          <GlowButton onClick={() => setShowForm(true)} glowColor="rgba(16,185,129,0.5)">
            <Plus size={16} /> Add Category
          </GlowButton>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-20 text-gray-400 gap-2"><Loader2 size={20} className="animate-spin" /> Loading...</div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {data?.items?.map((cat, i) => {
              const c = colors[i % colors.length];
              return (
                <motion.div
                  key={cat.id}
                  initial={{ opacity: 0, y: 30 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.1, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                >
                  <TiltCard maxTilt={10}>
                    <BorderBeam color={c.beam} speed={6}>
                      <div className="p-5">
                        <div className="flex items-center gap-3 mb-3">
                          <div className={`w-11 h-11 bg-gradient-to-br ${c.icon} rounded-xl flex items-center justify-center shrink-0 shadow-lg`}>
                            <Tag size={18} className="text-white" />
                          </div>
                          <h3 className="font-bold text-gray-900 text-[15px]">{cat.name}</h3>
                        </div>
                        <p className="text-sm text-gray-500 line-clamp-2 min-h-[40px]">{cat.description || "No description"}</p>
                      </div>
                      <div className="flex justify-end gap-1 px-4 py-2.5 border-t border-gray-100">
                        <button onClick={() => setEditCat(cat)} className="p-2 rounded-lg hover:bg-gray-50 text-gray-400 hover:text-primary-600 transition-all cursor-pointer"><Pencil size={14} /></button>
                        <button onClick={() => { if (confirm("Delete?")) deleteMut.mutate(cat.id); }} className="p-2 rounded-lg hover:bg-red-50 text-gray-400 hover:text-red-500 transition-all cursor-pointer"><Trash2 size={14} /></button>
                      </div>
                    </BorderBeam>
                  </TiltCard>
                </motion.div>
              );
            })}
            {(!data?.items || data.items.length === 0) && (
              <div className="col-span-full flex flex-col items-center py-16 text-gray-400">
                <FolderOpen size={40} className="mb-3 text-gray-200" /> No categories yet.
              </div>
            )}
          </div>
        )}

        {showForm && <CatForm onSave={(d) => createMut.mutate(d)} onCancel={() => setShowForm(false)} isLoading={createMut.isPending} />}
        {editCat && <CatForm category={editCat} onSave={(d) => updateMut.mutate({ id: editCat.id, data: d })} onCancel={() => setEditCat(null)} isLoading={updateMut.isPending} />}
      </div>
    </TenantGuard>
  );
}
