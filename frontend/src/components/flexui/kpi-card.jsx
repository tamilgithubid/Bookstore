import { useEffect, useRef } from "react";
import { motion, useInView, useMotionValue, useSpring, useTransform } from "framer-motion";
import { cn } from "../../lib/utils";

function AnimatedNumber({ value, prefix = "", suffix = "" }) {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-40px" });
  const motionVal = useMotionValue(0);
  const spring = useSpring(motionVal, { stiffness: 80, damping: 20, mass: 1 });
  const display = useTransform(spring, (v) =>
    Number.isInteger(value) ? Math.round(v).toLocaleString() : v.toFixed(2)
  );

  useEffect(() => {
    if (isInView) motionVal.set(value);
  }, [isInView, value, motionVal]);

  return (
    <span ref={ref} className="inline-flex items-baseline gap-1">
      {prefix && <span className="text-lg font-semibold text-gray-400">{prefix}</span>}
      <motion.span className="tabular-nums">{display}</motion.span>
      {suffix && <span className="text-lg font-semibold text-gray-400">{suffix}</span>}
    </span>
  );
}

export function KPICard({ title, value, icon: Icon, change, gradient, className }) {
  const isPositive = change !== undefined && change >= 0;
  const isNegative = change !== undefined && change < 0;

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      className={cn(
        "group relative overflow-hidden rounded-2xl border border-gray-200 bg-white",
        "hover:shadow-xl hover:shadow-gray-200/40 transition-shadow duration-500",
        className
      )}
    >
      <div className="p-6">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium text-gray-500">{title}</p>
          {change !== undefined && (
            <span
              className={cn(
                "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold",
                isPositive && "bg-emerald-50 text-emerald-600 ring-1 ring-emerald-200",
                isNegative && "bg-red-50 text-red-500 ring-1 ring-red-200"
              )}
            >
              <svg width="10" height="10" viewBox="0 0 10 10" fill="none" className={cn(isNegative && "rotate-180")}>
                <path d="M5 2L8 6H2L5 2Z" fill="currentColor" />
              </svg>
              {Math.abs(change).toFixed(1)}%
            </span>
          )}
        </div>

        <div className="mt-4 flex items-center gap-4">
          {Icon && (
            <div className={cn("w-14 h-14 rounded-2xl flex items-center justify-center shadow-lg", gradient)}>
              <Icon size={24} className="text-white" />
            </div>
          )}
          <div className="text-3xl font-extrabold tracking-tight text-gray-900">
            <AnimatedNumber value={value ?? 0} />
          </div>
        </div>
      </div>
    </motion.div>
  );
}
