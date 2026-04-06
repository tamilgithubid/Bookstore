import { motion } from "framer-motion";
import { cn } from "../../lib/utils";

export function ShimmerButton({
  children,
  className,
  shimmerColor = "#6366f1",
  borderRadius = "12px",
  disabled = false,
  onClick,
}) {
  return (
    <motion.button
      whileHover={disabled ? undefined : { scale: 1.02 }}
      whileTap={disabled ? undefined : { scale: 0.97 }}
      disabled={disabled}
      onClick={onClick}
      className={cn(
        "group relative overflow-hidden px-6 py-2.5 text-sm font-semibold",
        "bg-primary-600 text-white",
        "transition-all duration-300",
        "hover:shadow-[0_0_30px_rgba(99,102,241,0.3)]",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        className
      )}
      style={{ borderRadius }}
    >
      <div className="absolute inset-0 overflow-hidden" style={{ borderRadius }}>
        <div
          className="absolute inset-0"
          style={{
            background: `linear-gradient(105deg, transparent 40%, ${shimmerColor}20 45%, ${shimmerColor}40 50%, ${shimmerColor}20 55%, transparent 60%)`,
            backgroundSize: "200px",
            animation: "shimmer 2s linear infinite",
          }}
        />
      </div>
      <span className="relative z-10 flex items-center gap-2">{children}</span>
    </motion.button>
  );
}
