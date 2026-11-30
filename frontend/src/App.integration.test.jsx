import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { authApi } from "./api/authApi";
import { dashboardApi } from "./api/dashboardApi";
import { alertsApi } from "./api/alertsApi";
import { tokenStorage } from "./api/tokenStorage";
import { AppRoutes } from "./App";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";

vi.mock("react-chartjs-2", () => ({
  Line: () => <div />,
  Doughnut: () => <div />,
  Bar: () => <div />,
}));

vi.mock("./api/authApi", () => ({
  authApi: {
    login: vi.fn(),
    getProfile: vi.fn(),
    updateProfile: vi.fn(),
    changePassword: vi.fn(),
    listUsers: vi.fn(),
    createUser: vi.fn(),
    updateUser: vi.fn(),
  },
}));

vi.mock("./api/dashboardApi", () => ({
  dashboardApi: {
    getOverview: vi.fn(),
    getModelMetrics: vi.fn(),
  },
}));

vi.mock("./api/alertsApi", () => ({
  alertsApi: {
    listAlerts: vi.fn(),
    getAlert: vi.fn(),
    reviewAlert: vi.fn(),
    getAlertHistory: vi.fn(),
  },
}));

describe("Frontend Integration: Navigation, Permissions, and Form Validation", () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.clearAllMocks();
    dashboardApi.getOverview.mockResolvedValue({
      kpis: { total_transactions: 1, total_recorded_amount: 10 },
      risk_distribution: {},
      alert_status_distribution: {},
      transaction_trends: [],
      recent_alerts: [],
      recent_transactions: [],
    });
    alertsApi.listAlerts.mockResolvedValue({ count: 0, results: [] });
  });

  it("validates empty login submission without calling API", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <ToastProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    const submit = await screen.findByRole("button", { name: /Sign in/i });
    await user.click(submit);

    expect(await screen.findByText(/Please enter both your username and password/i)).toBeInTheDocument();
    expect(authApi.login).not.toHaveBeenCalled();
  });

  it("hides admin navigation for ANALYST and supports navigation + mobile drawer", async () => {
    tokenStorage.setTokens("acc", "ref");
    authApi.getProfile.mockResolvedValue({
      id: 10,
      username: "analyst_nav",
      role: "ANALYST",
    });

    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/"]}>
        <ToastProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Fraud Analytics Dashboard/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Users & Roles/i })).not.toBeInTheDocument();

    await user.click(screen.getByRole("link", { name: /Alert Queue/i }));
    expect(await screen.findByText(/Alert Investigation Queue/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Open navigation/i }));
    expect(screen.getByRole("button", { name: /Close navigation/i })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Close navigation/i }));
  });

  it("shows admin navigation link for ADMIN role", async () => {
    tokenStorage.setTokens("acc", "ref");
    authApi.getProfile.mockResolvedValue({
      id: 1,
      username: "admin_nav",
      role: "ADMIN",
    });

    render(
      <MemoryRouter initialEntries={["/"]}>
        <ToastProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByRole("link", { name: /Users & Roles/i })).toBeInTheDocument();
  });
});
