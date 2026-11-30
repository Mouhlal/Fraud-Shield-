import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { transactionsApi } from "../api/transactionsApi";
import { ToastProvider } from "../context/ToastContext";
import ImportCsvPage from "./ImportCsvPage";
import TransactionsPage from "./TransactionsPage";

vi.mock("../api/transactionsApi", () => ({
  transactionsApi: {
    listTransactions: vi.fn(),
    getTransaction: vi.fn(),
    getTransactionPredictions: vi.fn(),
    exportTransactionsCsv: vi.fn(),
    importCsv: vi.fn(),
    listImports: vi.fn(),
    getImportDetail: vi.fn(),
    predictSingle: vi.fn(),
    listPredictions: vi.fn(),
    getPrediction: vi.fn(),
  },
}));

describe("TransactionsPage and ImportCsvPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders transactions list and applies filters", async () => {
    transactionsApi.listTransactions.mockResolvedValue({
      count: 1,
      results: [
        {
          id: "aaaaaaaa-1111-1111-1111-111111111111",
          amount: "99.99",
          created_at: "2026-11-30T00:00:00Z",
          latest_prediction: {
            risk_score: 95.99,
            risk_level: "CRITICAL",
            prediction: 1,
            alert_status: "OPEN",
          },
        },
      ],
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <TransactionsPage />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("$99.99")).toBeInTheDocument();
    expect(screen.getByText("Suspected Fraud")).toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText(/Filter by risk level/i), "CRITICAL");
    await user.click(screen.getByRole("button", { name: /Apply Filters/i }));

    expect(transactionsApi.listTransactions).toHaveBeenLastCalledWith(
      expect.objectContaining({ risk_level: "CRITICAL", page: 1 })
    );
  });

  it("uploads a CSV and displays partial import summary with rejected rows", async () => {
    transactionsApi.listImports.mockResolvedValue({ count: 0, results: [] });
    transactionsApi.importCsv.mockResolvedValue({
      id: "bbbbbbbb-2222-2222-2222-222222222222",
      file_name: "sample.csv",
      status: "PARTIAL",
      total_rows: 3,
      processed_rows: 2,
      rejected_rows: 1,
      alerts_created: 1,
      rejected_details: [{ row: 4, error: "Amount: Ensure this value is >= 0." }],
    });

    const user = userEvent.setup();
    const { container } = render(
      <MemoryRouter>
        <ToastProvider>
          <ImportCsvPage />
        </ToastProvider>
      </MemoryRouter>
    );

    const fileInput = container.querySelector("#csv-file-input");
    const file = new File(["Time,Amount\n1,10\n"], "sample.csv", { type: "text/csv" });
    fireEvent.change(fileInput, { target: { files: [file] } });

    await user.click(screen.getByRole("button", { name: /Upload & Score Batch/i }));

    expect(await screen.findByText(/Import Summary — sample.csv/i)).toBeInTheDocument();
    expect(screen.getByText("Row 4")).toBeInTheDocument();
    expect(screen.getByText(/Amount: Ensure this value is >= 0/i)).toBeInTheDocument();
  });
});
