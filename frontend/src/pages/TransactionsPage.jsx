import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Download, Filter, PlusCircle, RotateCcw, Search } from "lucide-react";
import { extractApiError } from "../api/client";
import { transactionsApi } from "../api/transactionsApi";
import { DataTable } from "../components/ui/DataTable";
import { ErrorState } from "../components/ui/ErrorState";
import { Modal } from "../components/ui/Modal";
import { RiskBadge } from "../components/ui/RiskBadge";
import { StatusBadge } from "../components/ui/StatusBadge";
import { useToast } from "../context/useToast";
import { formatCurrency, formatDateTime, shortUuid } from "../utils/formatters";

const INITIAL_FILTERS = {
  search: "",
  min_amount: "",
  max_amount: "",
  created_after: "",
  created_before: "",
  risk_level: "",
  prediction: "",
  ordering: "-created_at",
};

export default function TransactionsPage() {
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ results: [], count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);

  const [selectedTx, setSelectedTx] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const fetchTransactions = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const cleanParams = { page, page_size: 20 };
      Object.entries(appliedFilters).forEach(([key, value]) => {
        if (value !== "" && value !== null && value !== undefined) {
          cleanParams[key] = value;
        }
      });
      const res = await transactionsApi.listTransactions(cleanParams);
      setData(res);
    } catch (err) {
      setError(extractApiError(err, "Failed to load transactions."));
    } finally {
      setLoading(false);
    }
  }, [appliedFilters, page]);

  useEffect(() => {
    fetchTransactions();
  }, [fetchTransactions]);

  const openTransactionDetail = useCallback(
    async (txId) => {
      setDetailLoading(true);
      try {
        const detail = await transactionsApi.getTransaction(txId);
        setSelectedTx(detail);
      } catch (err) {
        toast.error(extractApiError(err, "Unable to load transaction details."));
      } finally {
        setDetailLoading(false);
      }
    },
    [toast]
  );

  useEffect(() => {
    const preselected = searchParams.get("selected");
    if (preselected) {
      openTransactionDetail(preselected);
    }
  }, [searchParams, openTransactionDetail]);

  function handleApplyFilters(event) {
    event.preventDefault();
    setPage(1);
    setAppliedFilters(filters);
  }

  function handleResetFilters() {
    setFilters(INITIAL_FILTERS);
    setAppliedFilters(INITIAL_FILTERS);
    setPage(1);
  }

  async function handleExportCsv() {
    setExporting(true);
    try {
      const cleanParams = {};
      Object.entries(appliedFilters).forEach(([key, value]) => {
        if (value !== "") cleanParams[key] = value;
      });
      const blob = await transactionsApi.exportTransactionsCsv(cleanParams);
      const url = window.URL.createObjectURL(new Blob([blob], { type: "text/csv" }));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", "fraudshield_transactions.csv");
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success("Transactions exported to CSV.");
    } catch (err) {
      toast.error(extractApiError(err, "CSV export failed."));
    } finally {
      setExporting(false);
    }
  }

  function closeDetailModal() {
    setSelectedTx(null);
    if (searchParams.has("selected")) {
      searchParams.delete("selected");
      setSearchParams(searchParams, { replace: true });
    }
  }

  const columns = [
    {
      key: "id",
      label: "Transaction ID",
      render: (row) => (
        <span className="font-mono text-xs text-slate-700">{shortUuid(row.id)}</span>
      ),
    },
    {
      key: "amount",
      label: "Amount",
      render: (row) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(row.amount)}
        </span>
      ),
    },
    {
      key: "risk_score",
      label: "Risk Score",
      render: (row) => (
        <span className="font-semibold text-slate-900">
          {row.latest_prediction ? `${row.latest_prediction.risk_score} / 100` : "—"}
        </span>
      ),
    },
    {
      key: "risk_level",
      label: "Risk Level",
      render: (row) =>
        row.latest_prediction ? (
          <RiskBadge level={row.latest_prediction.risk_level} />
        ) : (
          "—"
        ),
    },
    {
      key: "prediction",
      label: "Model Flag",
      render: (row) => {
        const pred = row.latest_prediction;
        if (!pred) return "—";
        return pred.prediction === 1 ? (
          <span className="font-semibold text-red-700">Suspected Fraud</span>
        ) : (
          <span className="text-emerald-700">Normal</span>
        );
      },
    },
    {
      key: "alert_status",
      label: "Alert Status",
      render: (row) =>
        row.latest_prediction?.alert_status ? (
          <StatusBadge status={row.latest_prediction.alert_status} />
        ) : (
          <span className="text-xs text-slate-400">No alert</span>
        ),
    },
    {
      key: "created_at",
      label: "Recorded At",
      render: (row) => (
        <span className="text-xs text-slate-500">{formatDateTime(row.created_at)}</span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Transactions &amp; Predictions
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Inspect scored financial transactions, filter risk bands, and review prediction history.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleExportCsv}
            disabled={exporting}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Download className="h-4 w-4" />
            {exporting ? "Exporting..." : "Export CSV"}
          </button>
          <Link
            to="/import"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Batch CSV Import
          </Link>
          <Link
            to="/predict"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <PlusCircle className="h-4 w-4" />
            Score Transaction
          </Link>
        </div>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleApplyFilters}
        className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
      >
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              aria-label="Search transactions"
              placeholder="Search ID, batch, or user..."
              value={filters.search}
              onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-blue-600"
            />
          </div>

          <select
            aria-label="Filter by risk level"
            value={filters.risk_level}
            onChange={(e) => setFilters((f) => ({ ...f, risk_level: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          >
            <option value="">All Risk Levels</option>
            <option value="LOW">LOW</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>

          <select
            aria-label="Filter by prediction"
            value={filters.prediction}
            onChange={(e) => setFilters((f) => ({ ...f, prediction: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          >
            <option value="">All Predictions</option>
            <option value="1">Suspected Fraud (1)</option>
            <option value="0">Normal (0)</option>
          </select>

          <select
            aria-label="Sort transactions"
            value={filters.ordering}
            onChange={(e) => setFilters((f) => ({ ...f, ordering: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          >
            <option value="-created_at">Newest first</option>
            <option value="created_at">Oldest first</option>
            <option value="-latest_risk_score">Highest risk score</option>
            <option value="-amount">Highest amount</option>
            <option value="amount">Lowest amount</option>
          </select>

          <input
            type="number"
            step="0.01"
            min="0"
            aria-label="Minimum amount"
            placeholder="Min amount ($)"
            value={filters.min_amount}
            onChange={(e) => setFilters((f) => ({ ...f, min_amount: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          />

          <input
            type="number"
            step="0.01"
            min="0"
            aria-label="Maximum amount"
            placeholder="Max amount ($)"
            value={filters.max_amount}
            onChange={(e) => setFilters((f) => ({ ...f, max_amount: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          />

          <input
            type="date"
            aria-label="Created after date"
            value={filters.created_after}
            onChange={(e) => setFilters((f) => ({ ...f, created_after: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          />

          <input
            type="date"
            aria-label="Created before date"
            value={filters.created_before}
            onChange={(e) => setFilters((f) => ({ ...f, created_before: e.target.value }))}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
          />
        </div>

        <div className="mt-3 flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={handleResetFilters}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </button>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Filter className="h-3.5 w-3.5" />
            Apply Filters
          </button>
        </div>
      </form>

      {error ? (
        <ErrorState message={error} onRetry={fetchTransactions} />
      ) : (
        <DataTable
          columns={columns}
          rows={data.results}
          loading={loading}
          page={page}
          totalCount={data.count}
          pageSize={20}
          onPageChange={setPage}
          onRowClick={(row) => openTransactionDetail(row.id)}
        />
      )}

      {/* Transaction Detail Modal */}
      <Modal
        open={Boolean(selectedTx) || detailLoading}
        onClose={closeDetailModal}
        title="Transaction & Prediction Details"
        maxWidth="max-w-3xl"
      >
        {detailLoading ? (
          <p className="text-sm text-slate-500">Loading transaction details...</p>
        ) : (
          selectedTx && (
            <div className="space-y-6">
              <div className="grid gap-4 rounded-xl bg-slate-50 p-4 sm:grid-cols-3">
                <div>
                  <p className="text-xs text-slate-500">Transaction UUID</p>
                  <p className="mt-0.5 break-all font-mono text-xs text-slate-900">
                    {selectedTx.id}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Amount</p>
                  <p className="mt-0.5 text-sm font-bold text-slate-900">
                    {formatCurrency(selectedTx.amount)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Dataset Time (sec)</p>
                  <p className="mt-0.5 text-sm font-medium text-slate-900">
                    {selectedTx.time}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Created By</p>
                  <p className="mt-0.5 text-xs font-medium text-slate-800">
                    {selectedTx.created_by_username}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Batch Source</p>
                  <p className="mt-0.5 text-xs text-slate-800">
                    {selectedTx.batch_file_name || "Single API Call"}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Recorded At</p>
                  <p className="mt-0.5 text-xs text-slate-800">
                    {formatDateTime(selectedTx.created_at)}
                  </p>
                </div>
              </div>

              <div>
                <h4 className="mb-2 text-sm font-semibold text-slate-900">
                  Prediction History ({selectedTx.predictions?.length || 0})
                </h4>
                <div className="space-y-3">
                  {(selectedTx.predictions || []).map((pred) => (
                    <div
                      key={pred.id}
                      className="rounded-xl border border-slate-200 p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2.5">
                          <span className="text-base font-bold text-slate-900">
                            Risk Score: {pred.risk_score} / 100
                          </span>
                          <RiskBadge level={pred.risk_level} />
                          {pred.alert_status && (
                            <StatusBadge status={pred.alert_status} />
                          )}
                        </div>
                        <span className="text-xs text-slate-500">
                          Model v{pred.model_version} · {formatDateTime(pred.created_at)}
                        </span>
                      </div>

                      <div className="mt-2 grid gap-2 text-xs text-slate-600 sm:grid-cols-3">
                        <span>RF Fraud Score: {pred.fraud_score}</span>
                        <span>Anomaly Score: {pred.anomaly_score}</span>
                        <span>Threshold: {Number(pred.decision_threshold).toFixed(4)}</span>
                      </div>

                      <div className="mt-3 flex flex-wrap gap-3">
                        <Link
                          to={`/predict?predictionId=${pred.id}`}
                          className="text-xs font-semibold text-blue-600 hover:underline"
                        >
                          Open Risk &amp; SHAP Analysis →
                        </Link>
                        {pred.alert_id && (
                          <Link
                            to={`/alerts?selected=${pred.alert_id}`}
                            className="text-xs font-semibold text-amber-700 hover:underline"
                          >
                            Investigate Alert →
                          </Link>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="mb-2 text-sm font-semibold text-slate-900">
                  PCA Components (V1 – V28, anonymized)
                </h4>
                <div className="grid grid-cols-2 gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs sm:grid-cols-4">
                  {Object.entries(selectedTx.features || {}).map(([key, val]) => (
                    <div key={key} className="flex justify-between gap-2 rounded bg-white px-2 py-1">
                      <span className="font-mono font-semibold text-slate-600">{key}</span>
                      <span className="font-mono text-slate-900">{Number(val).toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )
        )}
      </Modal>
    </div>
  );
}
