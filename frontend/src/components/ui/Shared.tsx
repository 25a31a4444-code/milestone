import React from "react";
import clsx from "clsx";

export function BrandLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#956BFF] via-[#6d7cff] to-[#55D9ED] shadow-glow">
        <svg viewBox="0 0 24 24" className="h-5 w-5 text-white" fill="none" stroke="currentColor" strokeWidth="2.2">
          <path d="M4 17l5-9 4 6 3-4 4 7" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="16" cy="6" r="2" fill="currentColor" stroke="none" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className="text-sm font-extrabold tracking-[0.14em] text-[#F5F7FF]">MILESTONE</div>
          <div className="text-[10px] font-medium tracking-wide text-[#55D9ED]">
            Every Step. A New Possibility.
          </div>
        </div>
      )}
    </div>
  );
}

export function GlassCard({
  children,
  className,
  hover = false,
}: {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
}) {
  return (
    <div className={clsx(hover ? "glass-card-hover" : "glass-card", "rounded-2xl p-5", className)}>
      {children}
    </div>
  );
}

export function Badge({
  children,
  tone = "violet",
  className,
}: {
  children: React.ReactNode;
  tone?: "violet" | "cyan" | "lavender" | "green" | "amber" | "red" | "slate";
  className?: string;
}) {
  const styles: Record<string, string> = {
    violet: "bg-[#956BFF]/18 text-[#CBB8FF] border-[#956BFF]/35",
    cyan: "bg-[#55D9ED]/14 text-[#7BE4F4] border-[#55D9ED]/30",
    lavender: "bg-[#B9A0FF]/15 text-[#D8CAFF] border-[#B9A0FF]/30",
    green: "bg-emerald-500/15 text-emerald-300 border-emerald-400/30",
    amber: "bg-amber-500/15 text-amber-200 border-amber-400/30",
    red: "bg-rose-500/15 text-rose-200 border-rose-400/30",
    slate: "bg-white/5 text-[#A7B0C5] border-white/15",
  };
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium",
        styles[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function ProgressRing({
  value,
  size = 86,
  stroke = 7,
  color = "#55D9ED",
  label,
  sublabel,
}: {
  value: number;
  size?: number;
  stroke?: number;
  color?: string;
  label?: string;
  sublabel?: string;
}) {
  const clamped = Math.max(0, Math.min(100, value));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c - (clamped / 100) * c;

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgba(167,176,197,0.16)" strokeWidth={stroke} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          fill="none"
          style={{ transition: "stroke-dashoffset 0.7s ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-mono text-sm font-bold text-[#F5F7FF]">{label ?? `${Math.round(clamped)}%`}</span>
        {sublabel && <span className="text-[9px] text-[#A7B0C5]">{sublabel}</span>}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="glass-card flex flex-col items-center justify-center rounded-2xl px-6 py-12 text-center">
      <div className="mb-3 h-12 w-12 rounded-2xl bg-[#956BFF]/15 border border-[#956BFF]/30 flex items-center justify-center text-[#B9A0FF]">
        ✦
      </div>
      <h3 className="text-base font-semibold text-[#F5F7FF]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#A7B0C5]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function SourceBadge({ sourceType, sourceName }: { sourceType: string; sourceName: string }) {
  const label =
    sourceType === "live_api"
      ? "Live API"
      : sourceType === "demo_sample"
        ? "Sample Data"
        : "Verified Official";
  const tone =
    sourceType === "live_api" ? "cyan" : sourceType === "demo_sample" ? "amber" : "green";
  return (
    <Badge tone={tone}>
      {label} · {sourceName}
    </Badge>
  );
}
