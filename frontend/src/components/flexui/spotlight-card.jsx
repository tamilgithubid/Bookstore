import { useRef, useCallback } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { cn } from "../../lib/utils";

export function SpotlightCard({
  children,
  className,
  spotlightColor = "99,102,241",
  spotlightSize = 350,
}) {
  const containerRef = useRef(null);
  const mouseX = useMotionValue(-1000);
  const mouseY = useMotionValue(-1000);
  const springX = useSpring(mouseX, { stiffness: 200, damping: 30, mass: 0.5 });
  const springY = useSpring(mouseY, { stiffness: 200, damping: 30, mass: 0.5 });
  const spotlightOpacity = useMotionValue(0);
  const springOpacity = useSpring(spotlightOpacity, { stiffness: 200, damping: 25 });

  const spotlightBg = useTransform(
    [springX, springY],
    ([x, y]) =>
      `radial-gradient(${spotlightSize}px circle at ${x}px ${y}px, rgba(${spotlightColor},0.12), transparent 65%)`
  );

  const handleMouseMove = useCallback(
    (e) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      mouseX.set(e.clientX - rect.left);
      mouseY.set(e.clientY - rect.top);
    },
    [mouseX, mouseY]
  );

  return (
    <motion.div
      ref={containerRef}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => spotlightOpacity.set(1)}
      onMouseLeave={() => spotlightOpacity.set(0)}
      className={cn(
        "group relative overflow-hidden rounded-2xl border border-gray-200 bg-white transition-shadow duration-500 hover:border-gray-300 hover:shadow-xl hover:shadow-gray-200/40",
        className
      )}
    >
      <motion.div
        className="pointer-events-none absolute inset-0 z-10"
        style={{ opacity: springOpacity, background: spotlightBg }}
      />
      <div className="relative z-20">{children}</div>
    </motion.div>
  );
}
