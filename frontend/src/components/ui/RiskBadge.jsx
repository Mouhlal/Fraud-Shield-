export function RiskBadge({ level }) {
  const styles = {
    LOW: "border-emerald-200 bg-emerald-50 text-emerald-700",
    MEDIUM: "border-amber-200 bg-amber-50 text-amber-700",
    HIGH: "border-orange-200 bg-orange-50 text-orange-700",
    CRITICAL: "border-red-200 bg-red-50 text-red-700",
  };

  const label = level || "UNKNOWN";
  const classes = styles[label] || "border-slate-200 bg-slate-100 text-slate-700";

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${classes}`}
    >
      {label}
    </span>
  );
}
