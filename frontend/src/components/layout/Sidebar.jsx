import { NavLink } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowLeftRight,
  BarChart3,
  FileUp,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../../context/useAuth";

const NAV_GROUPS = [
  {
    label: "Monitoring",
    items: [
      { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
      { to: "/alerts", label: "Alert Queue", icon: AlertTriangle },
      { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
    ],
  },
  {
    label: "Intelligence & Batch",
    items: [
      { to: "/predict", label: "Risk & SHAP XAI", icon: Activity },
      { to: "/import", label: "CSV Import", icon: FileUp },
      { to: "/models", label: "Model Performance", icon: BarChart3 },
    ],
  },
  {
    label: "Administration",
    items: [
      { to: "/users", label: "Users & Roles", icon: Users, adminOnly: true },
      { to: "/settings", label: "Profile & Settings", icon: Settings },
    ],
  },
];

export function Sidebar({ mobileOpen, onClose }) {
  const { isAdmin } = useAuth();

  const renderContent = (isMobile = false) => (
    <div className="flex h-full flex-col bg-slate-900 text-slate-200">
      <div className="flex h-16 items-center justify-between border-b border-slate-800 px-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-white">FraudShield</p>
            <p className="text-[10px] uppercase tracking-widest text-slate-400">
              Risk Intelligence
            </p>
          </div>
        </div>
        {isMobile && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <nav aria-label={isMobile ? "Mobile Navigation" : "Primary"} className="flex-1 space-y-6 overflow-y-auto px-3 py-5">
        {NAV_GROUPS.map((group) => {
          const visibleItems = group.items.filter(
            (item) => !item.adminOnly || isAdmin
          );
          if (visibleItems.length === 0) return null;

          return (
            <div key={group.label}>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {group.label}
              </p>
              <ul className="space-y-1">
                {visibleItems.map((item) => {
                  const Icon = item.icon;
                  return (
                    <li key={item.to}>
                      <NavLink
                        to={item.to}
                        end={item.end}
                        onClick={onClose}
                        className={({ isActive }) =>
                          `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                            isActive
                              ? "bg-blue-600 text-white shadow-xs"
                              : "text-slate-300 hover:bg-slate-800 hover:text-white"
                          }`
                        }
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        <span>{item.label}</span>
                      </NavLink>
                    </li>
                  );
                })}
              </ul>
            </div>
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-4">
        <div className="rounded-lg bg-slate-800/70 px-3 py-2.5 text-xs text-slate-400">
          <p className="font-medium text-slate-200">Decision-Support Mode</p>
          <p className="mt-0.5 text-[11px]">
            Transactions are scored, never auto-blocked.
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-64 shrink-0 lg:block">{renderContent(false)}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-64 max-w-[80vw]">{renderContent(true)}</aside>
        </div>
      )}
    </>
  );
}
