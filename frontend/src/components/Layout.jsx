import { NavLink, Outlet } from "react-router-dom";
import {
  BookOpen, Users, FolderOpen, Building2, BarChart3,
  Heart, LogOut, Shield,
} from "lucide-react";
import { useTenant } from "../context/TenantContext";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

function NavItem({ to, icon: Icon, label }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group ${
          isActive
            ? "bg-primary-50 text-primary-700 shadow-sm"
            : "text-gray-500 hover:bg-gray-50 hover:text-gray-800"
        }`
      }
    >
      <Icon size={18} className="transition-transform duration-200 group-hover:scale-110" />
      {label}
    </NavLink>
  );
}

export default function Layout() {
  const { tenantId, tenantName, clearTenant } = useTenant();

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: () => api.health(),
    refetchInterval: 30000,
  });

  return (
    <div className="flex min-h-screen bg-gray-50/80">
      {/* Sidebar */}
      <aside className="w-[270px] bg-white border-r border-gray-100 flex flex-col fixed inset-y-0 left-0 z-30 shadow-xs">
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5 border-b border-gray-100">
          <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-700 rounded-xl flex items-center justify-center shadow-md">
            <BookOpen size={20} className="text-white" />
          </div>
          <div>
            <h1 className="text-[15px] font-bold text-gray-900 tracking-tight">Bookstore</h1>
            <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-widest">Multi-Tenant API</p>
          </div>
        </div>

        {/* Tenant Badge */}
        {tenantId && (
          <div className="mx-4 mt-4 flex items-center gap-2.5 px-3.5 py-2.5 bg-gradient-to-r from-primary-50 to-indigo-50 border border-primary-100 rounded-xl animate-fade-in">
            <Building2 size={14} className="text-primary-600 shrink-0" />
            <span className="flex-1 text-[13px] font-semibold text-primary-700 truncate">{tenantName}</span>
            <button
              onClick={clearTenant}
              className="p-1 rounded-lg hover:bg-primary-100 text-primary-500 transition-colors cursor-pointer"
              title="Switch tenant"
            >
              <LogOut size={13} />
            </button>
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-6 overflow-y-auto">
          <div>
            <p className="px-4 mb-2 text-[10px] font-bold text-gray-400 uppercase tracking-[0.08em]">Tenant Data</p>
            <div className="space-y-1">
              <NavItem to="/books" icon={BookOpen} label="Books" />
              <NavItem to="/authors" icon={Users} label="Authors" />
              <NavItem to="/categories" icon={FolderOpen} label="Categories" />
            </div>
          </div>
          <div>
            <p className="px-4 mb-2 text-[10px] font-bold text-gray-400 uppercase tracking-[0.08em]">
              <Shield size={10} className="inline mr-1 mb-0.5" />Admin
            </p>
            <div className="space-y-1">
              <NavItem to="/tenants" icon={Building2} label="Tenants" />
              <NavItem to="/dashboard" icon={BarChart3} label="Dashboard" />
            </div>
          </div>
        </nav>

        {/* Health Footer */}
        <div className="px-5 py-4 border-t border-gray-100 bg-gray-50/50">
          <div className="flex items-center gap-2 text-xs text-gray-500">
            <span className={`w-2 h-2 rounded-full ${health?.status === "healthy" ? "bg-emerald-500 animate-pulse-dot" : "bg-red-500"}`} />
            <span>System: <strong className={health?.status === "healthy" ? "text-emerald-600" : "text-red-600"}>{health?.status || "..."}</strong></span>
          </div>
          <div className="flex gap-2 mt-2">
            {health?.dependencies && Object.entries(health.dependencies).map(([k, v]) => (
              <span
                key={k}
                className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                  v === "healthy"
                    ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                    : "bg-red-50 text-red-700 border border-red-200"
                }`}
              >
                {k}
              </span>
            ))}
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-[270px] flex-1 p-8 max-w-6xl">
        <Outlet />
      </main>
    </div>
  );
}
