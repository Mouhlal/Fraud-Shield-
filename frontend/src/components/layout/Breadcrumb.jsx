import { ChevronRight, Home } from "lucide-react";
import { Link, useLocation } from "react-router-dom";

const ROUTE_LABELS = {
  "": "Dashboard",
  transactions: "Transactions",
  import: "CSV Import",
  predict: "Risk Analysis & XAI",
  alerts: "Alert Queue",
  models: "Model Performance",
  users: "User Management",
  settings: "Profile & Settings",
};

export function Breadcrumb() {
  const location = useLocation();
  const segments = location.pathname.split("/").filter(Boolean);

  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-slate-500">
      <Link to="/" className="flex items-center gap-1 hover:text-slate-900">
        <Home className="h-3.5 w-3.5" />
        <span>FraudShield</span>
      </Link>
      {segments.length === 0 ? (
        <>
          <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
          <span className="font-medium text-slate-800">Dashboard</span>
        </>
      ) : (
        segments.map((segment, index) => {
          const href = `/${segments.slice(0, index + 1).join("/")}`;
          const isLast = index === segments.length - 1;
          const label =
            ROUTE_LABELS[segment] ||
            (segment.length > 16 ? `${segment.slice(0, 8)}...` : segment);

          return (
            <span key={href} className="flex items-center gap-1.5">
              <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
              {isLast ? (
                <span className="font-medium text-slate-800">{label}</span>
              ) : (
                <Link to={href} className="hover:text-slate-900">
                  {label}
                </Link>
              )}
            </span>
          );
        })
      )}
    </nav>
  );
}
