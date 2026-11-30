import { useCallback, useEffect, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowLeftRight,
  CheckCircle2,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import "../utils/chartSetup";
import { dashboardApi } from "../api/dashboardApi";
import { extractApiError } from "../api/client";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { KpiCard } from "../components/ui/KpiCard";
import { RiskBadge } from "../components/ui/RiskBadge";
import { Skeleton } from "../components/ui/Skeleton";
import { StatusBadge } from "../components/ui/StatusBadge";
import { formatCurrency, formatDateTime, formatNumber, shortUuid } from "../utils/formatters";

export default function DashboardPage() {
  const navigate = useNavigate();
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchOverview = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const payload = await dashboardApi.getOverview(days);
      setData(payload);
    } catch (err) {
      setError(extractApiError(err, "Failed to load dashboard overview."));
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    fetchOverview();
  }, [fetchOverview]);

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="rounded-xl border border-slate-200 bg-white p-5">
              <Skeleton className="h-3 w-28" />
              <Skeleton className="mt-3 h-7 w-20" />
              <Skeleton className="mt-2 h-3 w-36" />
            </div>
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
            <Skeleton className="h-64 w-full" />
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <Skeleton className="h-64 w-full" />
          </div>
        </div>
      </div>
    );
  }

  if (error && !data) {
    return <ErrorState title="Dashboard unavailable" message={error} onRetry={fetchOverview} />;
  }

  const kpis = data?.kpis || {};
  const riskDist = data?.risk_distribution || {};
  const alertDist = data?.alert_status_distribution || {};
  const txTrends = data?.transaction_trends || [];
  const recentTransactions = data?.recent_transactions || [];
  const recentAlerts = data?.recent_alerts || [];

  const trendChartData = {
    labels: txTrends.map((item) => item.date),
    datasets: [
      {
        label: "Total Transactions",
        data: txTrends.map((item) => item.total_count),
        borderColor: "#2563eb",
        backgroundColor: "rgba(37, 99, 235, 0.12)",
        fill: true,
        tension: 0.3,
      },
      {
        label: "Model-Suspected",
        data: txTrends.map((item) => item.suspicious_count),
        borderColor: "#dc2626",
        backgroundColor: "rgba(220, 38, 38, 0.12)",
        fill: true,
        tension: 0.3,
      },
    ],
  };

  const riskChartData = {
    labels: ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
    datasets: [
      {
        data: [
          riskDist.LOW || 0,
          riskDist.MEDIUM || 0,
          riskDist.HIGH || 0,
          riskDist.CRITICAL || 0,
        ],
        backgroundColor: ["#10b981", "#f59e0b", "#f97316", "#ef4444"],
        borderWidth: 0,
      },
    ],
  };

  const alertStatusChartData = {
    labels: ["Open", "Under Review", "Confirmed", "Dismissed"],
    datasets: [
      {
        label: "Alerts",
        data: [
          alertDist.OPEN || 0,
          alertDist.UNDER_REVIEW || 0,
          alertDist.CONFIRMED || 0,
          alertDist.DISMISSED || 0,
        ],
        backgroundColor: ["#ef4444", "#f59e0b", "#be123c", "#64748b"],
        borderRadius: 6,
      },
    ],
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Fraud Analytics Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Live operational risk monitoring — recorded volume:{" "}
            <span className="font-medium text-slate-700">
              {formatCurrency(kpis.total_recorded_amount)}
            </span>{" "}
            (not confirmed fraud loss).
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <label htmlFor="trend-days" className="text-xs font-medium text-slate-600">
            Window
          </label>
          <select
            id="trend-days"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 outline-none focus:border-blue-600"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
          <button
            type="button"
            onClick={fetchOverview}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <KpiCard
          title="Total Transactions"
          value={formatNumber(kpis.total_transactions)}
          subtitle={`Recorded volume: ${formatCurrency(kpis.total_recorded_amount)}`}
          icon={ArrowLeftRight}
          tone="blue"
        />
        <KpiCard
          title="Suspicious Transactions"
          value={formatNumber(kpis.suspicious_transactions)}
          subtitle={`Model flag rate: ${kpis.suspicious_rate ?? 0}% (requires review)`}
          icon={ShieldAlert}
          tone="amber"
        />
        <KpiCard
          title="Confirmed Frauds"
          value={formatNumber(kpis.confirmed_frauds)}
          subtitle={`Analyst-verified (${formatNumber(kpis.dismissed_alerts)} dismissed)`}
          icon={CheckCircle2}
          tone="red"
        />
        <KpiCard
          title="Open Alerts"
          value={formatNumber(kpis.open_alerts)}
          subtitle={`${formatNumber(kpis.under_review_alerts)} currently under review`}
          icon={AlertTriangle}
          tone="amber"
        />
        <KpiCard
          title="Critical Alerts"
          value={formatNumber(kpis.critical_alerts)}
          subtitle={`${formatNumber(kpis.critical_total_alerts)} total critical generated`}
          icon={AlertOctagon}
          tone="red"
        />
        <KpiCard
          title="Average Risk Score"
          value={`${kpis.average_risk_score ?? 0} / 100`}
          subtitle="Hybrid RF (90%) + Isolation Forest (10%) index"
          icon={Activity}
          tone="emerald"
        />
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Transaction &amp; Suspicion Trends
              </h2>
              <p className="text-xs text-slate-500">
                Grouped by ingestion date (server UTC timestamp)
              </p>
            </div>
          </div>
          {txTrends.length === 0 ? (
            <EmptyState
              title="No trend data yet"
              description="Submit or import transactions to populate daily volume trends."
            />
          ) : (
            <div className="h-64">
              <Line
                data={trendChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { position: "bottom" } },
                  scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
                }}
              />
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Risk Level Distribution
          </h2>
          <p className="mb-4 text-xs text-slate-500">
            All scored predictions by risk band
          </p>
          <div className="h-64">
            <Doughnut
              data={riskChartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "bottom" } },
              }}
            />
          </div>
        </div>
      </div>

      {/* Alert Distribution & Recent Tables */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Alert Status Distribution
          </h2>
          <p className="mb-4 text-xs text-slate-500">
            Human-in-the-loop triage breakdown
          </p>
          <div className="h-60">
            <Bar
              data={alertStatusChartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
              }}
            />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent Alerts</h2>
            <Link
              to="/alerts"
              className="text-xs font-semibold text-blue-600 hover:text-blue-700"
            >
              View all alerts →
            </Link>
          </div>
          {recentAlerts.length === 0 ? (
            <EmptyState
              title="No alerts generated"
              description="Suspicious predictions above threshold automatically create alerts here."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2.5">Alert</th>
                    <th className="px-3 py-2.5">Amount</th>
                    <th className="px-3 py-2.5">Score</th>
                    <th className="px-3 py-2.5">Risk</th>
                    <th className="px-3 py-2.5">Status</th>
                    <th className="px-3 py-2.5">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {recentAlerts.map((alert) => (
                    <tr
                      key={alert.id}
                      onClick={() => navigate(`/alerts?selected=${alert.id}`)}
                      className="cursor-pointer hover:bg-blue-50/40"
                    >
                      <td className="px-3 py-2.5 font-mono text-slate-700">
                        {shortUuid(alert.id)}
                      </td>
                      <td className="px-3 py-2.5 font-medium text-slate-900">
                        {formatCurrency(alert.transaction_amount)}
                      </td>
                      <td className="px-3 py-2.5 font-semibold text-slate-900">
                        {alert.risk_score}
                      </td>
                      <td className="px-3 py-2.5">
                        <RiskBadge level={alert.risk_level} />
                      </td>
                      <td className="px-3 py-2.5">
                        <StatusBadge status={alert.status} />
                      </td>
                      <td className="px-3 py-2.5 text-slate-500">
                        {formatDateTime(alert.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Recent Transactions */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">
            Recent Transactions
          </h2>
          <Link
            to="/transactions"
            className="text-xs font-semibold text-blue-600 hover:text-blue-700"
          >
            Explore all transactions →
          </Link>
        </div>
        {recentTransactions.length === 0 ? (
          <EmptyState
            title="No transactions recorded"
            description="Run a single prediction or upload a CSV file to see recent transactions."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2.5">Transaction</th>
                  <th className="px-3 py-2.5">Amount</th>
                  <th className="px-3 py-2.5">Risk Score</th>
                  <th className="px-3 py-2.5">Risk Level</th>
                  <th className="px-3 py-2.5">Prediction</th>
                  <th className="px-3 py-2.5">Recorded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recentTransactions.map((tx) => {
                  const pred = tx.latest_prediction;
                  return (
                    <tr
                      key={tx.id}
                      onClick={() => navigate(`/transactions?selected=${tx.id}`)}
                      className="cursor-pointer hover:bg-blue-50/40"
                    >
                      <td className="px-3 py-2.5 font-mono text-slate-700">
                        {shortUuid(tx.id)}
                      </td>
                      <td className="px-3 py-2.5 font-medium text-slate-900">
                        {formatCurrency(tx.amount)}
                      </td>
                      <td className="px-3 py-2.5 font-semibold text-slate-900">
                        {pred ? pred.risk_score : "—"}
                      </td>
                      <td className="px-3 py-2.5">
                        {pred ? <RiskBadge level={pred.risk_level} /> : "—"}
                      </td>
                      <td className="px-3 py-2.5 text-slate-700">
                        {pred ? (pred.prediction === 1 ? "Suspected" : "Normal") : "—"}
                      </td>
                      <td className="px-3 py-2.5 text-slate-500">
                        {formatDateTime(tx.created_at)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
