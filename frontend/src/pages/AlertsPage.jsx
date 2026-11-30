import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, Clock, MessageSquarePlus, Search, ShieldCheck, UserCheck, XCircle } from "lucide-react";
import { alertsApi } from "../api/alertsApi";
import { extractApiError } from "../api/client";
import { DataTable } from "../components/ui/DataTable";
import { ErrorState } from "../components/ui/ErrorState";
import { Modal } from "../components/ui/Modal";
import { RiskBadge } from "../components/ui/RiskBadge";
import { StatusBadge } from "../components/ui/StatusBadge";
import { RiskExplanationPanel } from "../components/xai/RiskExplanationPanel";
import { useAuth } from "../context/useAuth";
import { useToast } from "../context/useToast";
import { formatCurrency, formatDateTime, shortUuid } from "../utils/formatters";

const INITIAL_FILTERS = {
  status: "",
  risk_level: "",
  assigned_to: "",
  search: "",
  ordering: "-created_at",
};

export default function AlertsPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ results: [], count: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedAlert, setSelectedAlert] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [reviewNotes, setReviewNotes] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);

  const fetchAlerts = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const cleanParams = { page, page_size: 20 };
      Object.entries(filters).forEach(([k, v]) => {
        if (v !== "") cleanParams[k] = v;
      });
      const res = await alertsApi.listAlerts(cleanParams);
      setData(res);
    } catch (err) {
      setError(extractApiError(err, "Failed to load alerts."));
    } finally {
      setLoading(false);
    }
  }, [filters, page]);

  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);

  const openAlert = useCallback(
    async (alertId) => {
      setDetailLoading(true);
      try {
        const detail = await alertsApi.getAlert(alertId);
        setSelectedAlert(detail);
        setReviewNotes(detail.review_notes || "");
      } catch (err) {
        toast.error(extractApiError(err, "Unable to load alert details."));
      } finally {
        setDetailLoading(false);
      }
    },
    [toast]
  );

  useEffect(() => {
    const preselected = searchParams.get("selected");
    if (preselected) {
      openAlert(preselected);
    }
  }, [searchParams, openAlert]);

  function closeModal() {
    setSelectedAlert(null);
    setReviewNotes("");
    if (searchParams.has("selected")) {
      searchParams.delete("selected");
      setSearchParams(searchParams, { replace: true });
    }
  }

  async function handleReviewAction(payload, successMessage) {
    if (!selectedAlert) return;
    setSubmittingReview(true);
    try {
      const updated = await alertsApi.reviewAlert(selectedAlert.id, payload);
      setSelectedAlert(updated);
      setReviewNotes(updated.review_notes || "");
      toast.success(successMessage);
      fetchAlerts();
    } catch (err) {
      toast.error(extractApiError(err, "Failed to update alert."));
    } finally {
      setSubmittingReview(false);
    }
  }

  const columns = [
    {
      key: "id",
      label: "Alert ID",
      render: (row) => (
        <span className="font-mono text-xs text-slate-700">{shortUuid(row.id)}</span>
      ),
    },
    {
      key: "transaction_amount",
      label: "Amount",
      render: (row) => (
        <span className="font-semibold text-slate-900">
          {formatCurrency(row.transaction_amount)}
        </span>
      ),
    },
    {
      key: "risk_score",
      label: "Risk Score",
      render: (row) => (
        <span className="font-bold text-slate-900">{row.risk_score} / 100</span>
      ),
    },
    {
      key: "risk_level",
      label: "Risk Level",
      render: (row) => <RiskBadge level={row.risk_level} />,
    },
    {
      key: "status",
      label: "Status",
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: "assigned_to_username",
      label: "Assignee",
      render: (row) => (
        <span className="text-xs text-slate-700">
          {row.assigned_to_username || "Unassigned"}
        </span>
      ),
    },
    {
      key: "created_at",
      label: "Created",
      render: (row) => (
        <span className="text-xs text-slate-500">{formatDateTime(row.created_at)}</span>
      ),
    },
  ];

  const allowed = selectedAlert?.allowed_transitions || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Alert Investigation Queue
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Human-in-the-loop triage for suspicious predictions. Model alerts remain unconfirmed until validated by an analyst.
        </p>
      </div>

      {/* Filters Bar */}
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            aria-label="Search alerts"
            placeholder="Search ID, notes, analyst..."
            value={filters.search}
            onChange={(e) => {
              setPage(1);
              setFilters((f) => ({ ...f, search: e.target.value }));
            }}
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-blue-600"
          />
        </div>

        <select
          aria-label="Filter by status"
          value={filters.status}
          onChange={(e) => {
            setPage(1);
            setFilters((f) => ({ ...f, status: e.target.value }));
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
        >
          <option value="">All Statuses</option>
          <option value="OPEN">OPEN</option>
          <option value="UNDER_REVIEW">UNDER REVIEW</option>
          <option value="CONFIRMED">CONFIRMED</option>
          <option value="DISMISSED">DISMISSED</option>
        </select>

        <select
          aria-label="Filter by risk level"
          value={filters.risk_level}
          onChange={(e) => {
            setPage(1);
            setFilters((f) => ({ ...f, risk_level: e.target.value }));
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
        >
          <option value="">All Risk Levels</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>

        <select
          aria-label="Filter by assignment"
          value={filters.assigned_to}
          onChange={(e) => {
            setPage(1);
            setFilters((f) => ({ ...f, assigned_to: e.target.value }));
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
        >
          <option value="">All Assignees</option>
          <option value="me">Assigned to me</option>
          <option value="unassigned">Unassigned</option>
        </select>

        <select
          aria-label="Sort alerts"
          value={filters.ordering}
          onChange={(e) => {
            setPage(1);
            setFilters((f) => ({ ...f, ordering: e.target.value }));
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
        >
          <option value="-created_at">Newest first</option>
          <option value="created_at">Oldest first</option>
          <option value="-prediction__risk_score">Highest risk score</option>
          <option value="prediction__risk_score">Lowest risk score</option>
        </select>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={fetchAlerts} />
      ) : (
        <DataTable
          columns={columns}
          rows={data.results}
          loading={loading}
          page={page}
          totalCount={data.count}
          pageSize={20}
          onPageChange={setPage}
          onRowClick={(row) => openAlert(row.id)}
          emptyTitle="No alerts found"
          emptyDescription="Adjust filters or import transactions to investigate alerts."
        />
      )}

      {/* Investigation Modal */}
      <Modal
        open={Boolean(selectedAlert) || detailLoading}
        onClose={closeModal}
        title="Alert Investigation & Human Validation"
        maxWidth="max-w-4xl"
      >
        {detailLoading ? (
          <p className="text-sm text-slate-500">Loading alert investigation details...</p>
        ) : (
          selectedAlert && (
            <div className="space-y-6">
              {/* Alert Header Metadata */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-50 p-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <StatusBadge status={selectedAlert.status} />
                    <RiskBadge level={selectedAlert.risk_level} />
                    <span className="font-mono text-xs text-slate-500">
                      {selectedAlert.id}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-600">
                    Transaction{" "}
                    <span className="font-mono font-semibold text-slate-800">
                      {shortUuid(selectedAlert.transaction_id)}
                    </span>{" "}
                    · Amount:{" "}
                    <strong className="text-slate-900">
                      {formatCurrency(selectedAlert.transaction_amount)}
                    </strong>{" "}
                    · Assignee:{" "}
                    <strong className="text-slate-900">
                      {selectedAlert.assigned_to_username || "Unassigned"}
                    </strong>
                  </p>
                </div>

                {user && selectedAlert.assigned_to !== user.id && (
                  <button
                    type="button"
                    disabled={submittingReview}
                    onClick={() =>
                      handleReviewAction(
                        { assigned_to: user.id },
                        `Alert assigned to ${user.username}.`
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    <UserCheck className="h-3.5 w-3.5" />
                    Assign to Me
                  </button>
                )}
              </div>

              {/* Analyst Decision Controls */}
              <div className="rounded-xl border border-slate-200 p-4">
                <h4 className="mb-2 text-sm font-semibold text-slate-900">
                  Analyst Review &amp; Controlled Status Transition
                </h4>
                <textarea
                  rows={3}
                  aria-label="Review notes"
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Document verification findings, customer outreach, or rationale..."
                  className="w-full rounded-lg border border-slate-300 p-3 text-sm outline-none focus:border-blue-600"
                />

                <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                  <button
                    type="button"
                    disabled={submittingReview || !reviewNotes.trim()}
                    onClick={() =>
                      handleReviewAction(
                        { review_notes: reviewNotes.trim() },
                        "Analyst note saved."
                      )
                    }
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                  >
                    <MessageSquarePlus className="h-3.5 w-3.5" />
                    Save Comment
                  </button>

                  <div className="flex flex-wrap items-center gap-2">
                    {allowed.includes("UNDER_REVIEW") && (
                      <button
                        type="button"
                        disabled={submittingReview}
                        onClick={() =>
                          handleReviewAction(
                            {
                              status: "UNDER_REVIEW",
                              review_notes: reviewNotes.trim() || undefined,
                            },
                            "Alert moved to Under Review."
                          )
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-600 disabled:opacity-50"
                      >
                        <Clock className="h-3.5 w-3.5" />
                        Mark Under Review
                      </button>
                    )}

                    {allowed.includes("DISMISSED") && (
                      <button
                        type="button"
                        disabled={submittingReview}
                        onClick={() =>
                          handleReviewAction(
                            {
                              status: "DISMISSED",
                              review_notes: reviewNotes.trim() || undefined,
                            },
                            "Alert dismissed as false positive."
                          )
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-slate-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Dismiss Alert
                      </button>
                    )}

                    {allowed.includes("CONFIRMED") && (
                      <button
                        type="button"
                        disabled={submittingReview}
                        onClick={() =>
                          handleReviewAction(
                            {
                              status: "CONFIRMED",
                              review_notes: reviewNotes.trim() || undefined,
                            },
                            "Fraud confirmed by analyst."
                          )
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Confirm Fraud
                      </button>
                    )}

                    {allowed.length === 0 && (
                      <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
                        <ShieldCheck className="h-3.5 w-3.5" />
                        Finalized ({selectedAlert.status})
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* SHAP & Risk Breakdown */}
              <RiskExplanationPanel
                prediction={{
                  risk_score: selectedAlert.risk_score,
                  risk_level: selectedAlert.risk_level,
                  fraud_score: selectedAlert.fraud_score,
                  anomaly_score: selectedAlert.anomaly_score,
                  model_version: selectedAlert.model_version,
                  decision_threshold: selectedAlert.decision_threshold,
                  explanation: selectedAlert.explanation,
                }}
              />

              {/* Audit History Timeline */}
              <div className="rounded-xl border border-slate-200 p-4">
                <h4 className="mb-3 text-sm font-semibold text-slate-900">
                  Audit History ({selectedAlert.history?.length || 0})
                </h4>
                <div className="space-y-2.5">
                  {(selectedAlert.history || []).map((entry) => (
                    <div
                      key={entry.id}
                      className="flex flex-wrap items-start justify-between gap-2 rounded-lg bg-slate-50 px-3.5 py-2.5 text-xs"
                    >
                      <div>
                        <span className="font-semibold text-slate-900">
                          {entry.action.replaceAll("_", " ")}
                        </span>
                        {entry.previous_status && entry.new_status && entry.previous_status !== entry.new_status && (
                          <span className="ml-2 text-slate-600">
                            ({entry.previous_status} → {entry.new_status})
                          </span>
                        )}
                        {entry.note && (
                          <p className="mt-0.5 text-slate-700">{entry.note}</p>
                        )}
                      </div>
                      <div className="text-right text-[11px] text-slate-500">
                        <p>{entry.actor_username || "System"}</p>
                        <p>{formatDateTime(entry.created_at)}</p>
                      </div>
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
