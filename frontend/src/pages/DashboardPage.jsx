import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { api } from "../api/client";
import { BarChart3, Building2, BookOpen, Users, Activity, Loader2, RefreshCw, CheckCircle2, XCircle } from "lucide-react";
import { TiltCard } from "../components/flexui/tilt-card";
import { SpotlightCard } from "../components/flexui/spotlight-card";
import { AnimatedCounter } from "../components/flexui/animated-counter";
import { BorderBeam } from "../components/flexui/border-beam";

function StatCard({ icon: Icon, label, value, gradient, shadow, delay }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30, rotateX: 15 }}
      animate={{ opacity: 1, y: 0, rotateX: 0 }}
      transition={{ delay, duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
    >
      <TiltCard maxTilt={12}>
        <SpotlightCard>
          <div className="p-6 flex items-center gap-5">
            <div className={`w-16 h-16 ${gradient} rounded-2xl flex items-center justify-center shadow-xl ${shadow}`}>
              <Icon size={28} className="text-white" />
            </div>
            <div>
              <div className="text-4xl font-extrabold text-gray-900 tracking-tight">
                <AnimatedCounter value={value ?? 0} />
              </div>
              <p className="text-xs font-semibold text-gray-500 mt-1 uppercase tracking-wider">{label}</p>
            </div>
          </div>
        </SpotlightCard>
      </TiltCard>
    </motion.div>
  );
}

export default function DashboardPage() {
  const { data: stats, isLoading, dataUpdatedAt } = useQuery({
    queryKey: ["admin-stats"],
    queryFn: () => api.adminStats(),
    refetchInterval: 10000,
  });

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: () => api.health(),
    refetchInterval: 10000,
  });

  const { data: allBooks } = useQuery({
    queryKey: ["admin-books"],
    queryFn: () => api.adminBooks(),
    refetchInterval: 15000,
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-purple-600 rounded-xl flex items-center justify-center shadow-lg shadow-primary-500/25 animate-float">
              <BarChart3 size={20} className="text-white" />
            </div>
            Admin Dashboard
          </h2>
          <p className="text-sm text-gray-500 mt-1 ml-[52px] flex items-center gap-2">
            Cross-tenant overview
            <span className="flex items-center gap-1 px-2 py-0.5 bg-emerald-50 text-emerald-600 rounded-full text-[10px] font-bold border border-emerald-200">
              <RefreshCw size={9} className="animate-spin" style={{ animationDuration: "3s" }} /> Live
            </span>
          </p>
        </div>
        {dataUpdatedAt && (
          <p className="text-[11px] text-gray-400">Updated {new Date(dataUpdatedAt).toLocaleTimeString()}</p>
        )}
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-20 text-gray-400 gap-2"><Loader2 size={20} className="animate-spin" /> Loading...</div>
      ) : (
        <>
          {/* Stats with 3D tilt + spotlight + animated counter */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-5 mb-8">
            <StatCard icon={Building2} label="Total Tenants" value={stats?.total_tenants} gradient="bg-gradient-to-br from-blue-500 to-blue-600" shadow="shadow-blue-500/30" delay={0} />
            <StatCard icon={Activity} label="Active Tenants" value={stats?.active_tenants} gradient="bg-gradient-to-br from-emerald-500 to-emerald-600" shadow="shadow-emerald-500/30" delay={0.1} />
            <StatCard icon={BookOpen} label="Total Books" value={stats?.total_books} gradient="bg-gradient-to-br from-purple-500 to-violet-600" shadow="shadow-purple-500/30" delay={0.2} />
            <StatCard icon={Users} label="Total Authors" value={stats?.total_authors} gradient="bg-gradient-to-br from-orange-500 to-amber-500" shadow="shadow-orange-500/30" delay={0.3} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* System Health with BorderBeam */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4, duration: 0.5 }}
            >
              <BorderBeam color="#22c55e" speed={6 } >
                <div className="p-6">
                  <h3 className="text-sm font-bold text-gray-700 mb-5 flex items-center gap-2">
                    <CheckCircle2 size={16} className="text-emerald-500" /> System Health
                  </h3>
                  <div className="space-y-5">
                    {health?.dependencies && Object.entries(health.dependencies).map(([service, status]) => (
                      <div key={service}>
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-semibold text-gray-700 capitalize flex items-center gap-2">
                            {status === "healthy"
                              ? <CheckCircle2 size={15} className="text-emerald-500" />
                              : <XCircle size={15} className="text-red-500" />
                            }
                            {service}
                          </span>
                          <span className={`text-[11px] font-bold px-2.5 py-1 rounded-full ${
                            status === "healthy"
                              ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                              : "bg-red-50 text-red-700 border border-red-200"
                          }`}>{status}</span>
                        </div>
                        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: status === "healthy" ? "100%" : "20%" }}
                            transition={{ duration: 1.2, ease: "easeOut", delay: 0.5 }}
                            className={`h-full rounded-full ${status === "healthy" ? "bg-gradient-to-r from-emerald-400 to-emerald-500" : "bg-red-400"}`}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="mt-6 pt-4 border-t border-gray-100 flex items-center justify-between">
                    <span className="text-sm font-semibold text-gray-700">Overall</span>
                    <span className={`text-xs font-bold px-3 py-1.5 rounded-full ${
                      health?.status === "healthy"
                        ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                        : "bg-red-50 text-red-700 border border-red-200"
                    }`}>{health?.status || "..."}</span>
                  </div>
                </div>
              </BorderBeam>
            </motion.div>

            {/* Recent Books with TiltCard */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5, duration: 0.5 }}
            >
              <TiltCard maxTilt={5}>
                <SpotlightCard spotlightColor="139,92,246">
                  <div className="p-6">
                    <h3 className="text-sm font-bold text-gray-700 mb-4 flex items-center gap-2">
                      <BookOpen size={16} className="text-purple-500" /> Recent Books (All Tenants)
                    </h3>
                    <div className="space-y-1">
                      {allBooks?.items?.slice(0, 6).map((book, i) => (
                        <motion.div
                          key={book.id}
                          initial={{ opacity: 0, x: -12 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: 0.6 + i * 0.08, duration: 0.35 }}
                          className="flex items-center gap-3 p-3 rounded-xl hover:bg-gray-50/80 transition-colors"
                        >
                          <div className={`w-9 h-9 bg-gradient-to-br from-primary-100 to-violet-100 rounded-lg flex items-center justify-center shrink-0`}>
                            <BookOpen size={14} className="text-primary-600" />
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-semibold text-gray-800 truncate">{book.title}</p>
                            <p className="text-[10px] text-gray-400 font-mono">{book.tenant_id?.slice(0, 8)}...</p>
                          </div>
                          <span className="text-sm font-bold text-emerald-600">${parseFloat(book.price).toFixed(2)}</span>
                        </motion.div>
                      ))}
                      {(!allBooks?.items || allBooks.items.length === 0) && (
                        <div className="flex flex-col items-center py-10 text-gray-400">
                          <BookOpen size={32} className="mb-2 text-gray-200" />
                          <p className="text-sm">No books yet</p>
                        </div>
                      )}
                    </div>
                  </div>
                </SpotlightCard>
              </TiltCard>
            </motion.div>
          </div>
        </>
      )}
    </div>
  );
}
