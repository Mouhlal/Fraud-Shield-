import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { dashboardApi } from "../api/dashboardApi";
import DashboardPage from "./DashboardPage";

vi.mock("react-chartjs-2", () => ({
  Line: () => <div data-testid="chart-line" />,
  Doughnut: () => <div data-testid="chart-doughnut" />,
  Bar: () => <div data-testid="chart-bar" />,
}));

vi.mock("../api/dashboardApi", () => ({
  dashboardApi: {
    getOverview: vi.fn(),
    getModelMetrics: vi.fn(),
  },
}));

describe("DashboardPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders KPIs, charts, and recent activity from Django overview API", async () => {
    dashboardApi.getOverview.mockResolvedValue({
      kpis: {
        total_transactions: 42,
        total_recorded_amount: 12500.5,
        suspicious_transactions: 3,
        confirmed_frauds: 1,
        dismissed_alerts: 1,
        suspicious_rate: 7.14,
        open_alerts: 1,
        under_review_alerts: 0,
        critical_alerts: 1,
        critical_total_alerts: 2,
        average_risk_score: 18.45,
      },
      risk_distribution: { LOW: 38, MEDIUM: 1, HIGH: 1, CRITICAL: 2 },
      alert_status_distribution: { OPEN: 1, UNDER_REVIEW: 0, CONFIRMED: 1, DISMISSED: 1 },
      transaction_trends: [{ date: "2026-11-30", total_count: 42, suspicious_count: 3, total_amount: 12500.5 }],
      recent_alerts: [
        {
          id: "11111111-1111-1111-1111-111111111111",
          transaction_amount: "99.99",
          risk_score: 95.99,
          risk_level: "CRITICAL",
          status: "OPEN",
          created_at: "2026-11-30T00:00:00Z",
        },
      ],
      recent_transactions: [
        {
          id: "22222222-2222-2222-2222-222222222222",
          amount: "99.99",
          created_at: "2026-11-30T00:00:00Z",
          latest_prediction: { risk_score: 95.99, risk_level: "CRITICAL", prediction: 1 },
        },
      ],
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    expect(await screen.findByText("42")).toBeInTheDocument();
    expect(screen.getByText("18.45 / 100")).toBeInTheDocument();
    expect(screen.getByTestId("chart-line")).toBeInTheDocument();
    expect(screen.getByTestId("chart-doughnut")).toBeInTheDocument();
    expect(screen.getByTestId("chart-bar")).toBeInTheDocument();
    expect(screen.getAllByText("$99.99").length).toBeGreaterThanOrEqual(1);
  });

  it("shows ErrorState when overview API fails", async () => {
    dashboardApi.getOverview.mockRejectedValue(new Error("Service unavailable"));

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Dashboard unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/Service unavailable/i)).toBeInTheDocument();
  });
});
