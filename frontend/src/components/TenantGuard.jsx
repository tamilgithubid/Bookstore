import { useTenant } from "../context/TenantContext";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { Building2, ArrowRight, Loader2 } from "lucide-react";

export default function TenantGuard({ children }) {
  const { tenantId, selectTenant } = useTenant();

  const { data: tenants, isLoading } = useQuery({
    queryKey: ["tenants"],
    queryFn: () => api.listTenants(),
  });

  if (!tenantId) {
    return (
      <div className="flex items-center justify-center min-h-[70vh] animate-fade-in">
        <div className="text-center max-w-md">
          <div className="w-20 h-20 bg-gradient-to-br from-primary-500 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-6 shadow-lg shadow-primary-500/25">
            <Building2 size={36} className="text-white" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Select a Tenant</h2>
          <p className="text-gray-500 mb-8">Choose a tenant to manage their bookstore data</p>

          {isLoading ? (
            <div className="flex items-center justify-center gap-2 text-gray-400 py-8">
              <Loader2 size={20} className="animate-spin" />
              <span>Loading tenants...</span>
            </div>
          ) : (
            <div className="space-y-3">
              {tenants?.items?.filter((t) => t.is_active).map((t, i) => (
                <button
                  key={t.id}
                  className="w-full flex items-center justify-between px-5 py-4 bg-white border border-gray-200 rounded-2xl hover:border-primary-300 hover:shadow-lg hover:shadow-primary-500/10 transition-all duration-200 group cursor-pointer"
                  onClick={() => selectTenant(t.id, t.name)}
                  style={{ animationDelay: `${i * 80}ms` }}
                >
                  <div className="flex items-center gap-3 text-left">
                    <div className="w-10 h-10 bg-gray-100 rounded-xl flex items-center justify-center group-hover:bg-primary-50 transition-colors">
                      <Building2 size={18} className="text-gray-400 group-hover:text-primary-600 transition-colors" />
                    </div>
                    <div>
                      <p className="font-semibold text-gray-900">{t.name}</p>
                      <span className={`text-[11px] font-bold uppercase tracking-wider ${
                        t.tier === "pro" ? "text-primary-600" : "text-gray-400"
                      }`}>{t.tier} tier</span>
                    </div>
                  </div>
                  <ArrowRight size={18} className="text-gray-300 group-hover:text-primary-500 group-hover:translate-x-1 transition-all" />
                </button>
              ))}
              {(!tenants?.items || tenants.items.filter((t) => t.is_active).length === 0) && (
                <div className="py-8 text-gray-400 text-sm">
                  No active tenants. Go to <strong>Tenants</strong> page to create one.
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    );
  }

  return children;
}
