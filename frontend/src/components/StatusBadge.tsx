interface StatusBadgeProps {
  status: string;
  label?: string;
}

export function StatusBadge({ status, label }: StatusBadgeProps) {
  const normalized = status.toLowerCase();
  let styles = "border-slate-700 bg-slate-800/70 text-slate-300";
  let dot = "bg-slate-400";

  if (["live", "online", "connected", "ok", "success", "gemini", "observed"].includes(normalized)) {
    styles = "border-emerald-500/30 bg-emerald-500/10 text-emerald-300";
    dot = "bg-emerald-400";
  } else if (
    ["cached_reference", "cached", "demonstration_fallback", "deterministic_fallback", "fallback", "synthetic_educational"].includes(
      normalized,
    )
  ) {
    styles = "border-amber-500/30 bg-amber-500/10 text-amber-200";
    dot = "bg-amber-400";
  } else if (["error", "unavailable", "offline"].includes(normalized)) {
    styles = "border-rose-500/30 bg-rose-500/10 text-rose-300";
    dot = "bg-rose-400";
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      <span>{label ?? status.replaceAll("_", " ")}</span>
    </span>
  );
}
