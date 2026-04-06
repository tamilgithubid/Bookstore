import { cn } from "../../lib/utils";

export function BorderBeam({
  children,
  className,
  color = "#6366f1",
  speed = 4,
  borderRadius = "18px",
}) {
  const borderWidth = 3.5;

  return (
    <div className={cn("relative", className)} style={{ borderRadius }}>
      {/* Rotating conic-gradient border */}
      <div
        className="absolute inset-0 overflow-hidden"
        style={{ borderRadius, padding: borderWidth }}
      >
        <div
          className="absolute inset-[-50%]"
          style={{
            animationDuration: `${speed}s`,
            animation: `border-rotate ${speed}s linear infinite`,
            background: `conic-gradient(from 0deg, transparent 0%, transparent 70%, ${color} 78%, transparent 86%, transparent 100%)`,
          }}
        />
        <div
          className="absolute inset-0 bg-white"
          style={{
            borderRadius: `calc(${borderRadius} - ${borderWidth}px)`,
            margin: borderWidth,
          }}
        />
      </div>

      {/* Glow layer */}
      <div
        className="pointer-events-none absolute inset-0 overflow-hidden opacity-40"
        style={{ borderRadius, padding: borderWidth }}
      >
        <div
          className="absolute inset-[-50%] blur-md"
          style={{
            animation: `border-rotate ${speed}s linear infinite`,
            background: `conic-gradient(from 0deg, transparent 0%, transparent 70%, ${color} 78%, transparent 86%, transparent 100%)`,
          }}
        />
        <div
          className="absolute inset-0 bg-white"
          style={{
            borderRadius: `calc(${borderRadius} - ${borderWidth}px)`,
            margin: borderWidth,
          }}
        />
      </div>

      {/* Content */}
      <div className="relative z-10" style={{ borderRadius, padding: borderWidth }}>
        <div className="bg-white" style={{ borderRadius: `calc(${borderRadius} - ${borderWidth}px)` }}>
          {children}
        </div>
      </div>
    </div>
  );
}
