import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { api } from "../api/client";
import { Plus, Pencil, Trash2, Users, Save, Loader2, User } from "lucide-react";
import toast from "react-hot-toast";
import TenantGuard from "../components/TenantGuard";
import Modal from "../components/Modal";
import { TiltCard } from "../components/flexui/tilt-card";
import { SpotlightCard } from "../components/flexui/spotlight-card";
import { GlowButton } from "../components/flexui/glow-button";
import { useTenant } from "../context/TenantContext";

function AuthorForm({ author, onSave, onCancel, isLoading }) {
  const [form, setForm] = useState({ name: author?.name || "", bio: author?.bio || "" });

  return (
    <Modal title={author ? "Edit Author" : "Add New Author"} icon={Users} onClose={onCancel}
      footer={
        <>
          <button onClick={onCancel} className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer">Cancel</button>
          <button onClick={() => onSave(form)} disabled={!form.name || isLoading} className="px-5 py-2 text-sm font-semibold text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors disabled:opacity-50 flex items-center gap-2 cursor-pointer">
            {isLoading ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
            {author ? "Update" : "Create"}
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Name *</label>
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Author name" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
        </div>
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Bio</label>
          <textarea value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} placeholder="Brief biography..." rows={3} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all resize-none" />
        </div>
      </div>
    </Modal>
  );
}

const gradients = [
  "from-violet-500 to-purple-600",
  "from-blue-500 to-cyan-500",
  "from-pink-500 to-rose-500",
  "from-amber-500 to-orange-500",
  "from-emerald-500 to-teal-500",
];

export default function AuthorsPage() {
  const [showForm, setShowForm] = useState(false);
  const [editAuthor, setEditAuthor] = useState(null);
  const qc = useQueryClient();
  const { tenantId } = useTenant();

  const { data, isLoading } = useQuery({ queryKey: ["authors", tenantId], queryFn: () => api.listAuthors(), enabled: !!tenantId });
  const createMut = useMutation({ mutationFn: (d) => api.createAuthor(d), onSuccess: () => { qc.invalidateQueries({ queryKey: ["authors"] }); setShowForm(false); toast.success("Author created!"); }, onError: (e) => toast.error(e.message) });
  const updateMut = useMutation({ mutationFn: ({ id, data }) => api.updateAuthor(id, data), onSuccess: () => { qc.invalidateQueries({ queryKey: ["authors"] }); setEditAuthor(null); toast.success("Author updated!"); }, onError: (e) => toast.error(e.message) });
  const deleteMut = useMutation({ mutationFn: (id) => api.deleteAuthor(id), onSuccess: () => { qc.invalidateQueries({ queryKey: ["authors"] }); toast.success("Author deleted!"); }, onError: (e) => toast.error(e.message) });

  return (
    <TenantGuard>
      <div className="animate-fade-in-up">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-br from-violet-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-violet-500/25 animate-float">
                <Users size={20} className="text-white" />
              </div>
              Authors
            </h2>
            <p className="text-sm text-gray-500 mt-1 ml-[52px]">{data?.total || 0} authors</p>
          </div>
          <GlowButton onClick={() => setShowForm(true)} glowColor="rgba(139,92,246,0.5)">
            <Plus size={16} /> Add Author
          </GlowButton>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-20 text-gray-400 gap-2"><Loader2 size={20} className="animate-spin" /> Loading...</div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {data?.items?.map((author, i) => (
              <motion.div
                key={author.id}
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1, duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
              >
                <TiltCard maxTilt={8}>
                  <SpotlightCard spotlightColor={["139,92,246", "59,130,246", "236,72,153", "245,158,11", "16,185,129"][i % 5]}>
                    <div className="p-5">
                      <div className="flex items-start gap-3.5">
                        <div className={`w-12 h-12 bg-gradient-to-br ${gradients[i % 5]} rounded-xl flex items-center justify-center shrink-0 shadow-lg`}>
                          <User size={22} className="text-white" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <h3 className="font-bold text-gray-900 text-[15px] truncate">{author.name}</h3>
                          <p className="text-sm text-gray-500 mt-1 line-clamp-2">{author.bio || "No bio provided"}</p>
                        </div>
                      </div>
                      <p className="text-[11px] text-gray-400 mt-4 pt-3 border-t border-gray-100">
                        Created {new Date(author.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex justify-end gap-1 px-4 py-2.5 border-t border-gray-100">
                      <button onClick={() => setEditAuthor(author)} className="p-2 rounded-lg hover:bg-gray-50 text-gray-400 hover:text-primary-600 transition-all cursor-pointer"><Pencil size={14} /></button>
                      <button onClick={() => { if (confirm("Delete?")) deleteMut.mutate(author.id); }} className="p-2 rounded-lg hover:bg-red-50 text-gray-400 hover:text-red-500 transition-all cursor-pointer"><Trash2 size={14} /></button>
                    </div>
                  </SpotlightCard>
                </TiltCard>
              </motion.div>
            ))}
            {(!data?.items || data.items.length === 0) && (
              <div className="col-span-full flex flex-col items-center py-16 text-gray-400">
                <Users size={40} className="mb-3 text-gray-200" /> No authors yet.
              </div>
            )}
          </div>
        )}

        {showForm && <AuthorForm onSave={(d) => createMut.mutate(d)} onCancel={() => setShowForm(false)} isLoading={createMut.isPending} />}
        {editAuthor && <AuthorForm author={editAuthor} onSave={(d) => updateMut.mutate({ id: editAuthor.id, data: d })} onCancel={() => setEditAuthor(null)} isLoading={updateMut.isPending} />}
      </div>
    </TenantGuard>
  );
}
