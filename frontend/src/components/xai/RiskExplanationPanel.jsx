import { Bar } from "react-chartjs-2";
import { Info, ShieldAlert, Sparkles } from "lucide-react";
import "../../utils/chartSetup";
import { RiskBadge } from "../ui/RiskBadge";

export function RiskExplanationPanel({ prediction }) {
  if (!prediction) return null;

  const explanation = prediction.explanation;
  const topFeatures = explanation?.top_features || [];

  const shapBarData = {
    labels: topFeatures.map((item) => item.feature),
    datasets: [
      {
        label: "SHAP Risk Points Contribution",
        data: topFeatures.map((item) => Number(item.risk_points.toFixed(2))),
        backgroundColor: topFeatures.map((item) =>
          item.risk_points >= 0 ? "rgba(220, 38, 38, 0.85)" : "rgba(16, 185, 129, 0.85)"
        ),
        borderRadius: 6,
      },
    ],
  };

  const reconstructionData = explanation
    ? {
        labels: [
          "Base RF",
          ...topFeatures.map((f) => f.feature),
          "Other Features",
          "Anomaly (IF 10%)",
          "Total Score",
        ],
        datasets: [
          {
            label: "Risk Points",
            data: [
              Number(explanation.base_risk_points.toFixed(2)),
              ...topFeatures.map((f) => Number(f.risk_points.toFixed(2))),
              Number(explanation.other_features_risk_points.toFixed(2)),
              Number(explanation.anomaly_risk_points.toFixed(2)),
              Number(explanation.reconstructed_risk_score.toFixed(2)),
            ],
            backgroundColor: [
              "#64748b",
              ...topFeatures.map((f) => (f.risk_points >= 0 ? "#ef4444" : "#10b981")),
              "#94a3b8",
              "#f59e0b",
              "#1d4ed8",
            ],
            borderRadius: 5,
          },
        ],
      }
    : null;

  const scorePct = Math.min(100, Math.max(0, Number(prediction.risk_score) || 0));
  const topIncrease = topFeatures.filter((f) => f.risk_points > 0).slice(0, 3);
  const topDecrease = topFeatures.filter((f) => f.risk_points < 0).slice(0, 2);

  return (
    <div className="space-y-6">
      {/* Score Overview Card */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Hybrid Risk Assessment
            </p>
            <div className="mt-2 flex items-center gap-3">
              <span className="text-4xl font-extrabold tracking-tight text-slate-900">
                {prediction.risk_score}
              </span>
              <span className="text-sm font-medium text-slate-400">/ 100</span>
              <RiskBadge level={prediction.risk_level} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 px-3 py-2">
              <p className="text-slate-500">RF Fraud Score</p>
              <p className="mt-0.5 font-mono font-bold text-slate-900">
                {prediction.fraud_score}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2">
              <p className="text-slate-500">Anomaly Score</p>
              <p className="mt-0.5 font-mono font-bold text-slate-900">
                {prediction.anomaly_score}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2">
              <p className="text-slate-500">Model Version</p>
              <p className="mt-0.5 font-mono font-bold text-slate-900">
                v{prediction.model_version}
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 px-3 py-2">
              <p className="text-slate-500">Decision Threshold</p>
              <p className="mt-0.5 font-mono font-bold text-slate-900">
                {Number(prediction.decision_threshold).toFixed(4)}
              </p>
            </div>
          </div>
        </div>

        {/* Visual Score Bar */}
        <div className="mt-5">
          <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full rounded-full transition-all ${
                scorePct >= 73.8
                  ? "bg-red-600"
                  : scorePct >= 47.6
                  ? "bg-orange-500"
                  : scorePct >= 23.8
                  ? "bg-amber-500"
                  : "bg-emerald-500"
              }`}
              style={{ width: `${scorePct}%` }}
            />
          </div>
          <div className="mt-1.5 flex justify-between text-[11px] text-slate-400">
            <span>0 (Low)</span>
            <span>Decision Threshold (~47.6)</span>
            <span>100 (Critical)</span>
          </div>
        </div>
      </div>

      {/* SHAP Section */}
      {!explanation ? (
        <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600 shadow-sm">
          <Info className="mt-0.5 h-5 w-5 shrink-0 text-blue-600" />
          <div>
            <p className="font-semibold text-slate-900">
              Normal Prediction — Local SHAP Explanation Skipped
            </p>
            <p className="mt-1 text-xs text-slate-500">
              This transaction scored below the decision threshold ({Number(prediction.decision_threshold).toFixed(4)}) and did not trigger an alert. Detailed TreeExplainer SHAP breakdowns are generated automatically for flagged transactions.
            </p>
          </div>
        </div>
      ) : (
        <>
          {/* Analyst Summary */}
          <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-5">
            <div className="flex items-start gap-3">
              <Sparkles className="mt-0.5 h-5 w-5 shrink-0 text-blue-600" />
              <div className="space-y-1.5 text-sm text-slate-800">
                <h3 className="font-semibold text-slate-900">
                  Analyst Interpretation (SHAP {explanation.explained_model})
                </h3>
                <p className="text-xs leading-relaxed text-slate-700">
                  Starting from the baseline Random Forest expectation of{" "}
                  <strong>{explanation.base_risk_points.toFixed(2)}</strong> risk points,{" "}
                  {topIncrease.length > 0 ? (
                    <>
                      the primary upward drivers are{" "}
                      <strong>
                        {topIncrease
                          .map((f) => `${f.feature} (+${f.risk_points.toFixed(2)} pts)`)
                          .join(", ")}
                      </strong>
                      .{" "}
                    </>
                  ) : (
                    "no major positive drivers were observed among the top features. "
                  )}
                  {topDecrease.length > 0 && (
                    <>
                      Offsetting downward contributions came from{" "}
                      <strong>
                        {topDecrease
                          .map((f) => `${f.feature} (${f.risk_points.toFixed(2)} pts)`)
                          .join(", ")}
                      </strong>
                      .{" "}
                    </>
                  )}
                  Combined with remaining features (
                  <strong>{explanation.other_features_risk_points.toFixed(2)} pts</strong>) and
                  the Isolation Forest anomaly component (
                  <strong>+{explanation.anomaly_risk_points.toFixed(2)} pts</strong>), the
                  reconstructed hybrid score is{" "}
                  <strong>{explanation.reconstructed_risk_score.toFixed(2)} / 100</strong>.
                </p>
              </div>
            </div>
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-slate-900">
                Top SHAP Feature Contributions (Risk Points)
              </h3>
              <p className="mb-4 text-xs text-slate-500">
                Positive values push risk upward; negative values reduce predicted risk
              </p>
              <div className="h-64">
                <Bar
                  data={shapBarData}
                  options={{
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                  }}
                />
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-slate-900">
                Hybrid Score Reconstruction Breakdown
              </h3>
              <p className="mb-4 text-xs text-slate-500">
                Additive decomposition from baseline RF + SHAP + Anomaly (10%) to Total
              </p>
              <div className="h-64">
                <Bar
                  data={reconstructionData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                  }}
                />
              </div>
            </div>
          </div>

          {/* Contributions Table */}
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-200 px-5 py-3.5">
              <h3 className="text-sm font-semibold text-slate-900">
                Individual Feature Attribution Table
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Feature</th>
                    <th className="px-4 py-2.5">Observed Value</th>
                    <th className="px-4 py-2.5">SHAP Value</th>
                    <th className="px-4 py-2.5">Risk Points</th>
                    <th className="px-4 py-2.5">Direction</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {topFeatures.map((item) => (
                    <tr key={item.feature}>
                      <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">
                        {item.feature}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-700">
                        {Number(item.value).toFixed(4)}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-700">
                        {Number(item.shap_value).toFixed(5)}
                      </td>
                      <td
                        className={`px-4 py-2.5 font-mono font-semibold ${
                          item.risk_points >= 0 ? "text-red-700" : "text-emerald-700"
                        }`}
                      >
                        {item.risk_points >= 0 ? "+" : ""}
                        {Number(item.risk_points).toFixed(2)}
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                            item.direction === "INCREASE"
                              ? "bg-red-50 text-red-700"
                              : "bg-emerald-50 text-emerald-700"
                          }`}
                        >
                          {item.direction}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Scientific Governance Notice */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-900">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <div className="space-y-1">
          <p className="font-semibold">Explainability &amp; Governance Notes</p>
          <p>
            • <strong>Contribution ≠ Causality:</strong> SHAP values measure how each variable contributed to the model&apos;s output relative to the background distribution, not causal proof of fraud.
          </p>
          <p>
            • <strong>PCA Anonymization:</strong> Variables <code className="font-mono">V1</code> through <code className="font-mono">V28</code> are anonymized Principal Component Analysis projections; no unverified business labels are inferred.
          </p>
          <p>
            • <strong>Decision Support:</strong> The Risk Score (0–100) is a weighted hybrid index, not a calibrated probability. Final fraud confirmation requires analyst review.
          </p>
        </div>
      </div>
    </div>
  );
}
