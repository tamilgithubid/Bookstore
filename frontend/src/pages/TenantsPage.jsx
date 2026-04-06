import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { Building2, Plus, Trash2, Save, Shield, Key, ArrowRight, Loader2, Copy, CheckCircle2 } from "lucide-react";
import toast from "react-hot-toast";
import { useTenant } from "../context/TenantContext";
import Modal from "../components/Modal";
import { GlowButton } from "../components/flexui/glow-button";

function TenantForm({ onSave, onCancel, isLoading }) {
  const [form, setForm] = useState({ name: "", slug: "", tier: "free" });

  return (
    <Modal title="Onboard New Tenant" icon={Building2} onClose={onCancel}
      footer={
        <>
          <button onClick={onCancel} className="px-4 py-2 text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-xl hover:bg-gray-50 transition-colors cursor-pointer">Cancel</button>
          <button onClick={() => onSave(form)} disabled={!form.name || !form.slug || isLoading} className="px-5 py-2 text-sm font-semibold text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors disabled:opacity-50 flex items-center gap-2 cursor-pointer">
            {isLoading ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
            Onboard
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="block text-xs font-semibold text-gray-500 mb-1.5">Company Name *</label>
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Acme Books" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-gray-500 mb-1.5">Slug *</label>
            <input value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, "") })} placeholder="acme-books" className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm font-mono focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-500 mb-1.5">Tier</label>
            <select value={form.tier} onChange={(e) => setForm({ ...form, tier: e.target.value })} className="w-full px-3.5 py-2.5 border border-gray-200 rounded-xl text-sm bg-white focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 transition-all">
              <option value="free">Free (100 req/min)</option>
              <option value="pro">Pro (1000 req/min)</option>
            </select>
          </div>
        </div>
      </div>
    </Modal>
  );
}

export default function TenantsPage() {
  const [showForm, setShowForm] = useState(false);
  const [showKey, setShowKey] = useState(null);
  const [copied, setCopied] = useState(false);
  const qc = useQueryClient();
  const { selectTenant } = useTenant();

  const { data, isLoading } = useQuery({ queryKey: ["tenants"], queryFn: () => api.listTenants() });
  const createMut = useMutation({
    mutationFn: (d) => api.createTenant(d),
    onSuccess: (data) => { qc.invalidateQueries({ queryKey: ["tenants"] }); setShowForm(false); setShowKey(data); toast.success("Tenant onboarded!"); },
    onError: (e) => toast.error(e.message),
  });
  const deleteMut = useMutation({
    mutationFn: (id) => api.deleteTenant(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["tenants"] }); toast.success("Tenant offboarded!"); },
    onError: (e) => toast.error(e.message),
  });

  const copyKey = () => {
    navigator.clipboard.writeText(showKey.api_key);
    setCopied(true);
    toast.success("Copied!");
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="animate-fade-in-up">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
            <div className="w-10 h-10 bg-amber-100 rounded-xl flex items-center justify-center"><Building2 size={20} className="text-amber-600" /></div>
            Tenant Management
          </h2>
          <p className="text-sm text-gray-500 mt-1 ml-[52px] flex items-center gap-1.5"><Shield size={13} className="text-amber-500" /> Admin-only area</p>
        </div>
        <GlowButton onClick={() => setShowForm(true)} glowColor="rgba(245,158,11,0.5)">
          <Plus size={16} /> Onboard Tenant
        </GlowButton>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-20 text-gray-400 gap-2"><Loader2 size={20} className="animate-spin" /> Loading...</div>
      ) : (
        <div className="bg-white border border-gray-200/80 rounded-2xl shadow-xs overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="bg-gray-50/80">
                <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Name</th>
                <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Slug</th>
                <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Tier</th>
                <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Status</th>
                <th className="text-left px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Created</th>
                <th className="text-right px-5 py-3 text-[11px] font-bold text-gray-400 uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {data?.items?.map((t, i) => (
                <tr key={t.id} className={`hover:bg-primary-50/30 transition-colors ${!t.is_active ? "opacity-50" : ""}`}>
                  <td className="px-5 py-4 font-semibold text-gray-900 text-sm">{t.name}</td>
                  <td className="px-5 py-4 text-xs text-gray-400 font-mono">{t.slug}</td>
                  <td className="px-5 py-4">
                    <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold uppercase tracking-wide ${
                      t.tier === "pro" ? "bg-primary-50 text-primary-700 border border-primary-200" : "bg-gray-100 text-gray-500"
                    }`}>{t.tier}</span>
                  </td>
                  <td className="px-5 py-4">
                    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      t.is_active ? "bg-emerald-50 text-emerald-700 border border-emerald-200" : "bg-red-50 text-red-600 border border-red-200"
                    }`}>
                      <span className={`w-1.5 h-1.5 rounded-full ${t.is_active ? "bg-emerald-500" : "bg-red-500"}`} />
                      {t.is_active ? "Active" : "Offboarded"}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-sm text-gray-500">{new Date(t.created_at).toLocaleDateString()}</td>
                  <td className="px-5 py-4">
                    {t.is_active && (
                      <div className="flex justify-end gap-2">
                        <button onClick={() => selectTenant(t.id, t.name)} className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-primary-700 bg-primary-50 border border-primary-200 rounded-lg hover:bg-primary-100 transition-colors cursor-pointer">
                          <ArrowRight size={12} /> Use
                        </button>
                        <button onClick={() => { if (confirm(`Offboard "${t.name}"?`)) deleteMut.mutate(t.id); }} className="p-2 rounded-lg hover:bg-red-50 text-gray-400 hover:text-red-500 transition-all cursor-pointer">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showForm && <TenantForm onSave={(d) => createMut.mutate(d)} onCancel={() => setShowForm(false)} isLoading={createMut.isPending} />}

      {showKey && (
        <Modal title="API Key Generated" icon={Key} onClose={() => setShowKey(null)}
          footer={
            <button onClick={() => { selectTenant(showKey.id, showKey.name); setShowKey(null); }} className="flex items-center gap-2 px-5 py-2 text-sm font-semibold text-white bg-primary-600 rounded-xl hover:bg-primary-700 transition-colors cursor-pointer">
              <ArrowRight size={15} /> Use This Tenant
            </button>
          }
        >
          <div className="space-y-4">
            <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
              <p className="text-sm font-semibold text-amber-800">Save this key now. It will not be shown again!</p>
            </div>
            <div className="flex gap-2 items-center bg-gray-50 border border-gray-200 rounded-xl p-3">
              <code className="flex-1 text-xs font-mono text-gray-700 break-all select-all">{showKey.api_key}</code>
              <button onClick={copyKey} className="shrink-0 p-2 rounded-lg hover:bg-white text-gray-400 hover:text-primary-600 transition-all cursor-pointer">
                {copied ? <CheckCircle2 size={16} className="text-emerald-500" /> : <Copy size={16} />}
              </button>
            </div>
            <p className="text-[11px] text-gray-400 font-mono">Tenant ID: {showKey.id}</p>
          </div>
        </Modal>
      )}
    </div>
  );
}
