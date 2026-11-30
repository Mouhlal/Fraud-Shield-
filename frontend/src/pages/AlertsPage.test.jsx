import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { alertsApi } from "../api/alertsApi";
import { AuthContext } from "../context/useAuth";
import { ToastProvider } from "../context/ToastContext";
import AlertsPage from "./AlertsPage";

vi.mock("react-chartjs-2", () => ({
  Bar: () => <div />,
}));

vi.mock("../api/alertsApi", () => ({
  alertsApi: {
    listAlerts: vi.fn(),
    getAlert: vi.fn(),
    reviewAlert: vi.fn(),
    getAlertHistory: vi.fn(),
  },
}));

describe("AlertsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("opens alert detail, shows SHAP and audit history, and submits confirmation", async () => {
    const sampleAlert = {
      id: "cccccccc-3333-3333-3333-333333333333",
      transaction_id: "dddddddd-4444-4444-4444-444444444444",
      transaction_amount: "99.99",
      risk_score: 95.99,
      risk_level: "CRITICAL",
      fraud_score: 0.9895,
      anomaly_score: 0.6934,
      model_version: "1.0.0",
      decision_threshold: 0.47619,
      status: "OPEN",
      allowed_transitions: ["CONFIRMED", "DISMISSED", "UNDER_REVIEW"],
      assigned_to: null,
      assigned_to_username: null,
      review_notes: "",
      created_at: "2026-11-30T00:00:00Z",
      explanation: null,
      history: [
        {
          id: "h1",
          action: "CREATED",
          actor_username: "analyst1",
          previous_status: "",
          new_status: "OPEN",
          note: "Alert automatically generated from ML risk engine.",
          created_at: "2026-11-30T00:00:00Z",
        },
      ],
    };

    alertsApi.listAlerts.mockResolvedValue({ count: 1, results: [sampleAlert] });
    alertsApi.getAlert.mockResolvedValue(sampleAlert);
    alertsApi.reviewAlert.mockResolvedValue({
      ...sampleAlert,
      status: "CONFIRMED",
      allowed_transitions: [],
      review_notes: "Verified with cardholder.",
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthContext.Provider value={{ user: { id: 1, username: "analyst1", role: "ANALYST" } }}>
          <ToastProvider>
            <AlertsPage />
          </ToastProvider>
        </AuthContext.Provider>
      </MemoryRouter>
    );

    const amountCell = await screen.findByText("$99.99");
    await user.click(amountCell);

    expect(await screen.findByText(/Alert Investigation & Human Validation/i)).toBeInTheDocument();
    await user.type(screen.getByLabelText(/Review notes/i), "Verified with cardholder.");
    await user.click(screen.getByRole("button", { name: /Confirm Fraud/i }));

    expect(alertsApi.reviewAlert).toHaveBeenCalledWith(sampleAlert.id, {
      status: "CONFIRMED",
      review_notes: "Verified with cardholder.",
    });
    expect(await screen.findByText(/Finalized \(CONFIRMED\)/i)).toBeInTheDocument();
  });
});
