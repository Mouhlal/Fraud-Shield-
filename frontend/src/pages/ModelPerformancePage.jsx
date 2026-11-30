import { useCallback, useEffect, useState } from "react";
import { Bar } from "react-chartjs-2";
import { Award, Download, Printer, ShieldAlert, Target } from "lucide-react";
import "../utils/chartSetup";
import { extractApiError } from "../api/client";
import { dashboardApi } from "../api/dashboardApi";
import { transactionsApi } from "../api/transactionsApi";
import { ErrorState } from "../components/ui/ErrorState";
import { KpiCard } from "../components/ui/KpiCard";
import { Skeleton } from "../components/ui/Skeleton";
import { useToast } from "../context/useToast";

function pct(val) {
  const num = Number(val);
  return Number.isFinite(num) ? `${(num * 100).toFixed(2)}%` : "—";
}

export default function ModelPerformancePage() {
  const toast = useToast();
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);

  const fetchMetrics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await dashboardApi.getModelMetrics();
      setMetrics(data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load ML evaluation metrics."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMetrics();
  }, [fetchMetrics]);

  async function handleExportTransactionsCsv() {
    setExporting(true);
    try {
      const blob = await transactionsApi.exportTransactionsCsv();
      const url = window.URL.createObjectURL(new Blob([blob], { type: "text/csv" }));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "fraudshield_transactions_report.csv");
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success("Transaction report exported as CSV.");
    } catch (err) {
      toast.error(extractApiError(err, "CSV export failed."));
    } finally {
      setExporting(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-28 w-full" />
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorState message={error} onRetry={fetchMetrics} />;
  }

  const testMetrics = metrics?.final_test_metrics || {};
  const riskConfig = metrics?.risk_config || {};
  const supervised = metrics?.supervised_comparison || [];
  const hybrid = metrics?.hybrid_comparison || [];
  const topShap = (metrics?.shap_feature_importance || []).slice(0, 12);

  const shapGlobalChart = {
    labels: topShap.map((item) => item.Feature),
    datasets: [
      {
        label: "Mean |SHAP| Importance",
        data: topShap.map((item) => Number(item.Importance)),
        backgroundColor: "#2563eb",
        borderRadius: 5,
      },
    ],
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Model Performance &amp; Reports
            </h1>
            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
              {metrics?.evaluation_scope || "offline_test_set"}
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Offline evaluation metrics on the held-out Credit Card Fraud test split (distinct from live operational metrics).
          </p>
        </div>

        <div className="no-print flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleExportTransactionsCsv}
            disabled={exporting}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Download className="h-4 w-4" />
            {exporting ? "Exporting..." : "Export CSV Report"}
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-sm font-semibold text-white hover:bg-slate-800"
          >
            <Printer className="h-4 w-4" />
            Print / PDF Report
          </button>
        </div>
      </div>

      {/* Hybrid Test Set KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KpiCard title="Precision" value={pct(testMetrics.precision)} subtitle="TP / (TP + FP)" icon={Target} tone="blue" />
        <KpiCard title="Recall" value={pct(testMetrics.recall)} subtitle="TP / (TP + FN)" icon={Target} tone="emerald" />
        <KpiCard title="F1-Score" value={pct(testMetrics.f1)} subtitle="Harmonic mean" icon={Award} tone="blue" />
        <KpiCard title="ROC-AUC" value={pct(testMetrics.roc_auc)} subtitle="Discrimination power" icon={Award} tone="emerald" />
        <KpiCard title="Avg Precision" value={pct(testMetrics.average_precision)} subtitle="PR-AUC" icon={Award} tone="amber" />
      </div>

      {/* Confusion Matrix & Engine Config */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Test Set Confusion Matrix (n = 42,559)
          </h2>
          <div className="mt-4 grid grid-cols-2 gap-3 text-center">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">
              <p className="text-xs font-medium text-emerald-700">True Positives (TP)</p>
              <p className="mt-1 text-2xl font-bold text-emerald-900">{testMetrics.true_positives}</p>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
              <p className="text-xs font-medium text-amber-700">False Positives (FP)</p>
              <p className="mt-1 text-2xl font-bold text-amber-900">{testMetrics.false_positives}</p>
            </div>
            <div className="rounded-xl border border-red-200 bg-red-50 p-4">
              <p className="text-xs font-medium text-red-700">False Negatives (FN)</p>
              <p className="mt-1 text-2xl font-bold text-red-900">{testMetrics.false_negatives}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-xs font-medium text-slate-600">True Negatives (TN)</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{testMetrics.true_negatives}</p>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Hybrid Risk Engine Configuration
          </h2>
          <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-500">Primary Supervised Model</dt>
              <dd className="mt-1 font-semibold text-slate-900">{riskConfig.model}</dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-500">Engine Version</dt>
              <dd className="mt-1 font-mono font-semibold text-slate-900">v{riskConfig.version}</dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-500">Weights (RF / Isolation Forest)</dt>
              <dd className="mt-1 font-mono font-semibold text-slate-900">
                {(Number(riskConfig.rf_weight) * 100).toFixed(0)}% / {(Number(riskConfig.iso_weight) * 100).toFixed(0)}%
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <dt className="text-slate-500">Validation Decision Threshold</dt>
              <dd className="mt-1 font-mono font-semibold text-slate-900">
                {Number(riskConfig.decision_threshold).toFixed(6)}
              </dd>
            </div>
          </dl>
        </div>
      </div>

      {/* Supervised & Hybrid Comparison + Global SHAP */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">
            Supervised Model Benchmark
          </h2>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Model</th>
                  <th className="px-3 py-2">Precision</th>
                  <th className="px-3 py-2">Recall</th>
                  <th className="px-3 py-2">F1</th>
                  <th className="px-3 py-2">ROC-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {supervised.map((row) => (
                  <tr key={row.Model}>
                    <td className="px-3 py-2 font-semibold text-slate-900">{row.Model}</td>
                    <td className="px-3 py-2">{pct(row.Precision)}</td>
                    <td className="px-3 py-2">{pct(row.Recall)}</td>
                    <td className="px-3 py-2 font-semibold">{pct(row.F1)}</td>
                    <td className="px-3 py-2">{pct(row.ROC_AUC)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3 className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Hybrid Weight Sensitivity (Validation)
          </h3>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-3 py-1.5">RF Weight</th>
                  <th className="px-3 py-1.5">ISO Weight</th>
                  <th className="px-3 py-1.5">ROC-AUC</th>
                  <th className="px-3 py-1.5">Avg Precision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {hybrid.map((row, idx) => (
                  <tr key={idx}>
                    <td className="px-3 py-1.5 font-mono">{row.RF_Weight}</td>
                    <td className="px-3 py-1.5 font-mono">{row.ISO_Weight}</td>
                    <td className="px-3 py-1.5">{pct(row.ROC_AUC)}</td>
                    <td className="px-3 py-1.5">{pct(row.AP)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">
            Global SHAP Feature Importance (Top 12)
          </h2>
          <p className="mb-4 text-xs text-slate-500">
            Mean absolute TreeExplainer probability contribution on evaluation sample
          </p>
          <div className="h-80">
            <Bar
              data={shapGlobalChart}
              options={{
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
              }}
            />
          </div>
        </div>
      </div>

      {/* Disclaimers */}
      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
        <div className="space-y-1">
          {Object.values(metrics?.disclaimers || {}).map((text, idx) => (
            <p key={idx}>• {text}</p>
          ))}
        </div>
      </div>
    </div>
  );
}
