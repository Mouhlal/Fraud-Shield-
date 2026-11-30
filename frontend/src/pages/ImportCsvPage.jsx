import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Download, FileSpreadsheet, UploadCloud } from "lucide-react";
import { extractApiError } from "../api/client";
import { transactionsApi } from "../api/transactionsApi";
import { DataTable } from "../components/ui/DataTable";
import { ErrorState } from "../components/ui/ErrorState";
import { Modal } from "../components/ui/Modal";
import { StatusBadge } from "../components/ui/StatusBadge";
import { useToast } from "../context/useToast";
import { formatDateTime } from "../utils/formatters";

const MAX_BYTES = 5 * 1024 * 1024;

export default function ImportCsvPage() {
  const toast = useToast();
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [latestResult, setLatestResult] = useState(null);

  const [batches, setBatches] = useState({ results: [], count: 0 });
  const [loadingBatches, setLoadingBatches] = useState(true);
  const [batchesError, setBatchesError] = useState("");
  const [page, setPage] = useState(1);

  const [inspectedBatch, setInspectedBatch] = useState(null);

  const fetchBatches = useCallback(async () => {
    setLoadingBatches(true);
    setBatchesError("");
    try {
      const res = await transactionsApi.listImports({ page, page_size: 10 });
      setBatches(res);
    } catch (err) {
      setBatchesError(extractApiError(err, "Failed to load import history."));
    } finally {
      setLoadingBatches(false);
    }
  }, [page]);

  useEffect(() => {
    fetchBatches();
  }, [fetchBatches]);

  function handleFileChange(file) {
    setUploadError("");
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setUploadError("Invalid file format. Please select a .csv file.");
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_BYTES) {
      setUploadError("File exceeds the 5 MB MVP limit.");
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  }

  async function handleUpload(event) {
    event.preventDefault();
    if (!selectedFile) {
      setUploadError("Please select a CSV file to upload.");
      return;
    }

    setUploading(true);
    setUploadError("");
    try {
      const batch = await transactionsApi.importCsv(selectedFile);
      setLatestResult(batch);
      setSelectedFile(null);
      toast.success(
        `Import finished (${batch.status}): ${batch.processed_rows}/${batch.total_rows} processed.`
      );
      fetchBatches();
    } catch (err) {
      const msg = extractApiError(err, "CSV upload failed.");
      setUploadError(msg);
      toast.error(msg);
    } finally {
      setUploading(false);
    }
  }

  function handleDownloadTemplate() {
    const headers = [
      "Time",
      "Amount",
      ...Array.from({ length: 28 }, (_, i) => `V${i + 1}`),
      "Class",
    ].join(",");
    const zeros = Array.from({ length: 28 }, () => "0").join(",");
    const csv = `${headers}\n56861,9.65,${zeros},0\n`;
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "fraudshield_template.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  async function openBatchDetail(batchId) {
    try {
      const detail = await transactionsApi.getImportDetail(batchId);
      setInspectedBatch(detail);
    } catch (err) {
      toast.error(extractApiError(err, "Unable to fetch batch details."));
    }
  }

  const columns = [
    {
      key: "file_name",
      label: "File Name",
      render: (row) => (
        <span className="font-medium text-slate-900">{row.file_name}</span>
      ),
    },
    {
      key: "status",
      label: "Status",
      render: (row) => <StatusBadge status={row.status} />,
    },
    { key: "total_rows", label: "Total" },
    {
      key: "processed_rows",
      label: "Processed",
      render: (row) => (
        <span className="font-semibold text-emerald-700">{row.processed_rows}</span>
      ),
    },
    {
      key: "rejected_rows",
      label: "Rejected",
      render: (row) => (
        <span className={row.rejected_rows > 0 ? "font-semibold text-red-700" : "text-slate-500"}>
          {row.rejected_rows}
        </span>
      ),
    },
    { key: "alerts_created", label: "Alerts" },
    { key: "uploaded_by_username", label: "Uploaded By" },
    {
      key: "created_at",
      label: "Date",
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
            CSV Batch Import
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Upload transaction batches (max 5 MB, 500 rows) for automated ML risk scoring and alerting.
          </p>
        </div>

        <button
          type="button"
          onClick={handleDownloadTemplate}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <Download className="h-4 w-4" />
          Download CSV Template
        </button>
      </div>

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <label
          htmlFor="csv-file-input"
          className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-6 py-10 text-center transition hover:border-blue-500 hover:bg-blue-50/30"
        >
          <UploadCloud className="mb-3 h-10 w-10 text-blue-600" />
          <span className="text-sm font-semibold text-slate-800">
            {selectedFile ? selectedFile.name : "Choose a CSV file to upload"}
          </span>
          <span className="mt-1 text-xs text-slate-500">
            Required columns: Time, Amount, V1..V28 (optional Class) · Limit: 5 MB / 500 rows
          </span>
          <input
            id="csv-file-input"
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
            className="sr-only"
          />
        </label>

        {uploadError && (
          <div
            role="alert"
            className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{uploadError}</span>
          </div>
        )}

        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            disabled={uploading || !selectedFile}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <FileSpreadsheet className="h-4 w-4" />
            {uploading ? "Processing Batch..." : "Upload & Score Batch"}
          </button>
        </div>
      </form>

      {/* Latest Import Summary */}
      {latestResult && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <CheckCircle2 className="h-5 w-5 text-blue-600" />
              <h2 className="text-base font-semibold text-slate-900">
                Import Summary — {latestResult.file_name}
              </h2>
            </div>
            <StatusBadge status={latestResult.status} />
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 p-3">
              <p className="text-xs text-slate-500">Total Rows</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{latestResult.total_rows}</p>
            </div>
            <div className="rounded-lg bg-emerald-50 p-3">
              <p className="text-xs text-emerald-700">Processed Rows</p>
              <p className="mt-1 text-lg font-bold text-emerald-800">{latestResult.processed_rows}</p>
            </div>
            <div className="rounded-lg bg-red-50 p-3">
              <p className="text-xs text-red-700">Rejected Rows</p>
              <p className="mt-1 text-lg font-bold text-red-800">{latestResult.rejected_rows}</p>
            </div>
            <div className="rounded-lg bg-amber-50 p-3">
              <p className="text-xs text-amber-700">Alerts Triggered</p>
              <p className="mt-1 text-lg font-bold text-amber-800">{latestResult.alerts_created}</p>
            </div>
          </div>

          {latestResult.rejected_details?.length > 0 && (
            <div className="mt-5">
              <h3 className="mb-2 text-sm font-semibold text-red-900">
                Rejected Rows ({latestResult.rejected_details.length})
              </h3>
              <div className="max-h-60 overflow-y-auto rounded-lg border border-red-200">
                <table className="min-w-full divide-y divide-red-100 text-left text-xs">
                  <thead className="bg-red-50 font-semibold text-red-800">
                    <tr>
                      <th className="px-3 py-2">CSV Line</th>
                      <th className="px-3 py-2">Validation Error</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-red-100 bg-white">
                    {latestResult.rejected_details.map((item, idx) => (
                      <tr key={idx}>
                        <td className="px-3 py-2 font-mono font-semibold text-red-700">
                          Row {item.row}
                        </td>
                        <td className="px-3 py-2 text-slate-700">{item.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Import History */}
      <div>
        <h2 className="mb-3 text-base font-semibold text-slate-900">
          Import History
        </h2>
        {batchesError ? (
          <ErrorState message={batchesError} onRetry={fetchBatches} />
        ) : (
          <DataTable
            columns={columns}
            rows={batches.results}
            loading={loadingBatches}
            page={page}
            totalCount={batches.count}
            pageSize={10}
            onPageChange={setPage}
            onRowClick={(row) => openBatchDetail(row.id)}
            emptyTitle="No CSV imports yet"
            emptyDescription="Upload a transaction CSV above to view batch processing history."
          />
        )}
      </div>

      <Modal
        open={Boolean(inspectedBatch)}
        onClose={() => setInspectedBatch(null)}
        title={`Batch Details — ${inspectedBatch?.file_name || ""}`}
        maxWidth="max-w-2xl"
      >
        {inspectedBatch && (
          <div className="space-y-4 text-sm">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs text-slate-500">{inspectedBatch.id}</span>
              <StatusBadge status={inspectedBatch.status} />
            </div>
            <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-4">
              <div>
                <p className="text-slate-500">Total</p>
                <p className="font-bold text-slate-900">{inspectedBatch.total_rows}</p>
              </div>
              <div>
                <p className="text-slate-500">Processed</p>
                <p className="font-bold text-emerald-700">{inspectedBatch.processed_rows}</p>
              </div>
              <div>
                <p className="text-slate-500">Rejected</p>
                <p className="font-bold text-red-700">{inspectedBatch.rejected_rows}</p>
              </div>
              <div>
                <p className="text-slate-500">Alerts</p>
                <p className="font-bold text-amber-700">{inspectedBatch.alerts_created}</p>
              </div>
            </div>

            {inspectedBatch.rejected_details?.length > 0 ? (
              <div className="max-h-64 overflow-y-auto rounded-lg border border-slate-200">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-3 py-2">CSV Line</th>
                      <th className="px-3 py-2">Error</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {inspectedBatch.rejected_details.map((item, idx) => (
                      <tr key={idx}>
                        <td className="px-3 py-2 font-mono font-semibold text-red-700">
                          Row {item.row}
                        </td>
                        <td className="px-3 py-2 text-slate-700">{item.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No rejected rows in this batch.</p>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
