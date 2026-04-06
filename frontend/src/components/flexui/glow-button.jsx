import { motion } from "framer-motion";
import { cn } from "../../lib/utils";

export function GlowButton({
  children,
  className,
  glowColor = "rgba(99,102,241,0.5)",
  onClick,
  disabled = false,
}) {
  return (
    <motion.button
      whileHover={disabled ? undefined : { scale: 1.04, y: -2 }}
      whileTap={disabled ? undefined : { scale: 0.97 }}
      transition={{ type: "spring", stiffness: 400, damping: 17 }}
      disabled={disabled}
      onClick={onClick}
      className={cn(
        "relative px-6 py-2.5 text-sm font-semibold rounded-xl cursor-pointer",
        "bg-primary-600 text-white",
        "transition-all duration-300",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        className
      )}
      style={{
        boxShadow: disabled
          ? undefined
          : `0 0 20px ${glowColor}, 0 0 60px ${glowColor.replace(/[\d.]+\)$/, "0.15)")}`,
        animation: disabled ? undefined : "glow-pulse 2s ease-in-out infinite",
        "--glow-color": glowColor,
        "--glow-color-intense": glowColor.replace(/[\d.]+\)$/, "0.8)"),
        "--glow-color-soft": glowColor.replace(/[\d.]+\)$/, "0.15)"),
      }}
    >
      <span className="relative z-10 flex items-center gap-2">{children}</span>
    </motion.button>
  );
}
