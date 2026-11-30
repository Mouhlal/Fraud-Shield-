import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { authApi } from "../api/authApi";
import { dashboardApi } from "../api/dashboardApi";
import { AuthContext } from "../context/useAuth";
import { ToastProvider } from "../context/ToastContext";
import ModelPerformancePage from "./ModelPerformancePage";
import SettingsPage from "./SettingsPage";
import UsersPage from "./UsersPage";

vi.mock("react-chartjs-2", () => ({
  Bar: () => <div data-testid="global-shap-chart" />,
}));

vi.mock("../api/authApi", () => ({
  authApi: {
    listUsers: vi.fn(),
    createUser: vi.fn(),
    updateUser: vi.fn(),
    updateProfile: vi.fn(),
    changePassword: vi.fn(),
  },
}));

vi.mock("../api/dashboardApi", () => ({
  dashboardApi: {
    getOverview: vi.fn(),
    getModelMetrics: vi.fn(),
  },
}));

describe("Admin, Model Performance, and Settings pages", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("allows admin to list and create users", async () => {
    authApi.listUsers.mockResolvedValue({
      count: 1,
      results: [
        {
          id: 1,
          username: "admin1",
          email: "admin@fraudshield.local",
          first_name: "Admin",
          last_name: "User",
          role: "ADMIN",
          is_active: true,
          date_joined: "2026-11-30T00:00:00Z",
        },
      ],
    });
    authApi.createUser.mockResolvedValue({ id: 2, username: "analyst_new", role: "ANALYST" });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthContext.Provider value={{ user: { id: 1, username: "admin1", role: "ADMIN" } }}>
          <ToastProvider>
            <UsersPage />
          </ToastProvider>
        </AuthContext.Provider>
      </MemoryRouter>
    );

    expect(await screen.findByText("admin1")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /New User/i }));
    await user.type(screen.getByLabelText(/Username \*/i), "analyst_new");
    await user.type(screen.getByLabelText(/Initial Password \*/i), "StrongPassword123!");
    await user.click(screen.getByRole("button", { name: /Create User/i }));

    expect(authApi.createUser).toHaveBeenCalledWith(
      expect.objectContaining({ username: "analyst_new", role: "ANALYST" })
    );
  });

  it("displays offline test-set ML metrics and global SHAP chart", async () => {
    dashboardApi.getModelMetrics.mockResolvedValue({
      evaluation_scope: "offline_test_set",
      risk_config: {
        model: "Random Forest",
        version: "1.0.0",
        rf_weight: 0.9,
        iso_weight: 0.1,
        decision_threshold: 0.476194,
      },
      final_test_metrics: {
        precision: 0.8235,
        recall: 0.7887,
        f1: 0.8058,
        roc_auc: 0.9729,
        average_precision: 0.8025,
        true_positives: 56,
        true_negatives: 42476,
        false_positives: 12,
        false_negatives: 15,
      },
      supervised_comparison: [
        { Model: "Random Forest", Precision: 0.8688, Recall: 0.7465, F1: 0.803, ROC_AUC: 0.962 },
      ],
      hybrid_comparison: [{ RF_Weight: 0.9, ISO_Weight: 0.1, ROC_AUC: 0.976, AP: 0.823 }],
      shap_feature_importance: [{ Feature: "V14", Importance: 0.005 }],
      disclaimers: { score: "Risk Score is not a calibrated probability." },
    });

    render(
      <MemoryRouter>
        <ToastProvider>
          <ModelPerformancePage />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText("82.35%")).toBeInTheDocument();
    expect(screen.getByText("97.29%")).toBeInTheDocument();
    expect(screen.getByText("offline_test_set")).toBeInTheDocument();
    expect(screen.getByTestId("global-shap-chart")).toBeInTheDocument();
  });

  it("updates profile on SettingsPage", async () => {
    authApi.updateProfile.mockResolvedValue({ id: 1, first_name: "Akram" });
    const refreshProfile = vi.fn();

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <AuthContext.Provider
          value={{
            user: { id: 1, username: "analyst1", role: "ANALYST", email: "a@b.com", first_name: "", last_name: "" },
            refreshProfile,
          }}
        >
          <ToastProvider>
            <SettingsPage />
          </ToastProvider>
        </AuthContext.Provider>
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText(/First Name/i), "Akram");
    await user.click(screen.getByRole("button", { name: /Save Profile/i }));

    expect(authApi.updateProfile).toHaveBeenCalledWith(
      expect.objectContaining({ first_name: "Akram" })
    );
  });
});
