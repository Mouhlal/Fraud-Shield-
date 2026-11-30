export function StatusBadge({ status }) {
  const styles = {
    OPEN: "border-red-200 bg-red-50 text-red-700",
    UNDER_REVIEW: "border-amber-200 bg-amber-50 text-amber-700",
    CONFIRMED: "border-rose-300 bg-rose-100 text-rose-800",
    DISMISSED: "border-slate-200 bg-slate-100 text-slate-600",
    COMPLETED: "border-emerald-200 bg-emerald-50 text-emerald-700",
    PARTIAL: "border-amber-200 bg-amber-50 text-amber-700",
    PROCESSING: "border-blue-200 bg-blue-50 text-blue-700",
    PENDING: "border-slate-200 bg-slate-100 text-slate-600",
    FAILED: "border-red-200 bg-red-50 text-red-700",
    ACTIVE: "border-emerald-200 bg-emerald-50 text-emerald-700",
    INACTIVE: "border-slate-200 bg-slate-100 text-slate-600",
  };

  const label = status || "UNKNOWN";
  const classes = styles[label] || "border-slate-200 bg-slate-100 text-slate-700";

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${classes}`}
    >
      {label.replaceAll("_", " ")}
    </span>
  );
}
