import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { transactionsApi } from "../api/transactionsApi";
import { ToastProvider } from "../context/ToastContext";
import RiskAnalysisPage from "./RiskAnalysisPage";

vi.mock("react-chartjs-2", () => ({
  Bar: () => <div data-testid="shap-bar-chart" />,
}));

vi.mock("../api/transactionsApi", () => ({
  transactionsApi: {
    predictSingle: vi.fn(),
    getPrediction: vi.fn(),
  },
}));

describe("RiskAnalysisPage and SHAP Explanation Panel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("loads fraud preset, submits prediction, and renders SHAP reconstruction & disclaimers", async () => {
    transactionsApi.predictSingle.mockResolvedValue({
      id: "pred-1",
      fraud_score: 0.9895,
      anomaly_score: 0.6934,
      risk_score: 95.99,
      risk_level: "CRITICAL",
      prediction: 1,
      alert: true,
      model_version: "1.0.0",
      decision_threshold: 0.47619426714789537,
      explanation: {
        method: "SHAP",
        explained_model: "Random Forest",
        base_risk_points: 0.81,
        other_features_risk_points: 24.19,
        anomaly_risk_points: 6.93,
        reconstructed_risk_score: 95.99,
        top_features: [
          { feature: "V12", value: -6.3098, shap_value: 0.1917, risk_points: 17.26, direction: "INCREASE" },
          { feature: "V14", value: -7.2798, shap_value: 0.1708, risk_points: 15.37, direction: "INCREASE" },
        ],
      },
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <RiskAnalysisPage />
        </ToastProvider>
      </MemoryRouter>
    );

    await user.click(screen.getByRole("button", { name: /Load Fraud Sample/i }));
    await user.click(screen.getByRole("button", { name: /Run Risk & SHAP Analysis/i }));

    expect(await screen.findByText("95.99")).toBeInTheDocument();
    expect(screen.getByText("CRITICAL")).toBeInTheDocument();
    expect(screen.getAllByTestId("shap-bar-chart")).toHaveLength(2);
    expect(screen.getByText(/Contribution ≠ Causality/i)).toBeInTheDocument();
    expect(screen.getByText(/anonymized Principal Component Analysis/i)).toBeInTheDocument();
  });
});
