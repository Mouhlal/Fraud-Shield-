import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Activity, AlertCircle, Play, Sparkles } from "lucide-react";
import { extractApiError } from "../api/client";
import { transactionsApi } from "../api/transactionsApi";
import { ErrorState } from "../components/ui/ErrorState";
import { RiskExplanationPanel } from "../components/xai/RiskExplanationPanel";
import { useToast } from "../context/useToast";

const NORMAL_SAMPLE = {
  Time: 56861.0,
  Amount: 9.65,
  V1: -1.62092584566987,
  V2: 1.40842762342447,
  V3: 0.873390222035702,
  V4: 0.196512970494324,
  V5: -0.426807709008778,
  V6: -0.208300041688428,
  V7: -0.0895107089302396,
  V8: 0.767328023110099,
  V9: -0.446837517644704,
  V10: -0.859612397734881,
  V11: -0.740010638105768,
  V12: 1.0152351995204,
  V13: 0.880864312033612,
  V14: 0.226843187595002,
  V15: -0.321589629072766,
  V16: -0.531305508824611,
  V17: 0.604868729337556,
  V18: -1.03438495129931,
  V19: 0.0549112897355351,
  V20: -0.303069235947011,
  V21: 0.0310904039744986,
  V22: -0.107317696143827,
  V23: -0.0947172706147688,
  V24: 0.143734969063569,
  V25: -0.127303594736066,
  V26: 0.211566213063637,
  V27: -0.545215863714927,
  V28: -0.0403887145018086,
};

const FRAUD_SAMPLE = {
  Time: 50808.0,
  Amount: 99.99,
  V1: -9.16978982388629,
  V2: 7.09219680097303,
  V3: -12.3540368689178,
  V4: 4.24306897383907,
  V5: -7.1764377547738,
  V6: -3.38661804868541,
  V7: -8.05801194656602,
  V8: 6.44290866379074,
  V9: -2.41298660229065,
  V10: -6.13490688724113,
  V11: 2.82667122820047,
  V12: -6.30984277729399,
  V13: -0.623002385785158,
  V14: -7.27986921938704,
  V15: 0.924233225976226,
  V16: -4.21553713481175,
  V17: -7.17167241498026,
  V18: -2.55033668458713,
  V19: 0.596364320528384,
  V20: 0.816651661759946,
  V21: 0.926156961108813,
  V22: -0.817706132334589,
  V23: -0.150434415715838,
  V24: -0.039383059739641,
  V25: 0.485639753958673,
  V26: -0.264324608977439,
  V27: 1.1596904600617,
  V28: 0.232758088392131,
};

const EMPTY_FEATURES = Object.fromEntries([
  ["Time", "0"],
  ["Amount", "0.00"],
  ...Array.from({ length: 28 }, (_, i) => [`V${i + 1}`, "0"]),
]);

export default function RiskAnalysisPage() {
  const toast = useToast();
  const [searchParams] = useSearchParams();
  const predictionId = searchParams.get("predictionId");

  const [formValues, setFormValues] = useState(EMPTY_FEATURES);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [prediction, setPrediction] = useState(null);
  const [loadingExisting, setLoadingExisting] = useState(false);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    if (!predictionId) return;
    let active = true;
    setLoadingExisting(true);
    setLoadError("");
    transactionsApi
      .getPrediction(predictionId)
      .then((res) => {
        if (active) setPrediction(res);
      })
      .catch((err) => {
        if (active) setLoadError(extractApiError(err, "Unable to load prediction."));
      })
      .finally(() => {
        if (active) setLoadingExisting(false);
      });
    return () => {
      active = false;
    };
  }, [predictionId]);

  function loadPreset(preset) {
    const formatted = {};
    Object.entries(preset).forEach(([k, v]) => {
      formatted[k] = String(v);
    });
    setFormValues(formatted);
    setFormError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");
    setSubmitting(true);

    try {
      const payload = {};
      for (const [key, raw] of Object.entries(formValues)) {
        const parsed = Number(raw);
        if (!Number.isFinite(parsed)) {
          throw new Error(`Invalid numeric value for ${key}.`);
        }
        payload[key] = parsed;
      }

      const result = await transactionsApi.predictSingle(payload);
      setPrediction(result);
      toast.success(
        result.alert
          ? `Alert triggered! Risk Score: ${result.risk_score} (${result.risk_level})`
          : `Scored Normal. Risk Score: ${result.risk_score}`
      );
    } catch (err) {
      const msg = err.response ? extractApiError(err) : err.message;
      setFormError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Risk Analysis &amp; Explainable AI
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Score an individual transaction in real time or inspect SHAP feature attributions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => loadPreset(NORMAL_SAMPLE)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Load Normal Sample
          </button>
          <button
            type="button"
            onClick={() => loadPreset(FRAUD_SAMPLE)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-800 hover:bg-red-100"
          >
            <Activity className="h-3.5 w-3.5" />
            Load Fraud Sample
          </button>
        </div>
      </div>

      {/* Single Transaction Scoring Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">
            Transaction Feature Input (30 Raw Features)
          </h2>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {submitting ? "Scoring..." : "Run Risk & SHAP Analysis"}
          </button>
        </div>

        {formError && (
          <div
            role="alert"
            className="mb-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-700"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{formError}</span>
          </div>
        )}

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
          {Object.keys(EMPTY_FEATURES).map((field) => (
            <div key={field}>
              <label
                htmlFor={`feat-${field}`}
                className="mb-1 block text-[11px] font-semibold text-slate-600"
              >
                {field}
              </label>
              <input
                id={`feat-${field}`}
                type="number"
                step="any"
                value={formValues[field]}
                onChange={(e) =>
                  setFormValues((prev) => ({ ...prev, [field]: e.target.value }))
                }
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 font-mono text-xs text-slate-900 outline-none focus:border-blue-600"
              />
            </div>
          ))}
        </div>
      </form>

      {loadingExisting ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-500">
          Loading prediction SHAP explanation...
        </div>
      ) : loadError ? (
        <ErrorState message={loadError} />
      ) : (
        <RiskExplanationPanel prediction={prediction} />
      )}
    </div>
  );
}
