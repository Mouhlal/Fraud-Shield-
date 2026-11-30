import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { authApi } from "../api/authApi";
import { tokenStorage } from "../api/tokenStorage";
import { AppRoutes } from "../App";
import { AuthProvider } from "./AuthContext";
import { ToastProvider } from "./ToastContext";

vi.mock("../api/authApi", () => ({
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

vi.mock("../api/dashboardApi", () => ({
  dashboardApi: {
    getOverview: vi.fn().mockResolvedValue({
      kpis: {},
      risk_distribution: {},
      alert_status_distribution: {},
      transaction_trends: [],
      recent_alerts: [],
      recent_transactions: [],
    }),
    getModelMetrics: vi.fn(),
  },
}));

vi.mock("react-chartjs-2", () => ({
  Line: () => <div />,
  Doughnut: () => <div />,
  Bar: () => <div />,
}));

describe("AuthContext and ProtectedRoute", () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.clearAllMocks();
  });

  it("logs in a user, stores tokens in sessionStorage, and signs out cleanly", async () => {
    authApi.login.mockResolvedValue({ access: "acc-123", refresh: "ref-456" });
    authApi.getProfile.mockResolvedValue({
      id: 1,
      username: "analyst1",
      role: "ANALYST",
    });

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

    const usernameInput = await screen.findByLabelText(/Username/i);
    await user.type(usernameInput, "analyst1");
    await user.type(screen.getByLabelText(/Password/i), "Secret123!");
    await user.click(screen.getByRole("button", { name: /Sign in/i }));

    expect(await screen.findByText(/Fraud Analytics Dashboard/i)).toBeInTheDocument();
    expect(tokenStorage.getAccessToken()).toBe("acc-123");
    expect(tokenStorage.getRefreshToken()).toBe("ref-456");

    await user.click(screen.getByRole("button", { name: /analyst1/i }));
    await user.click(screen.getByRole("button", { name: /Sign out/i }));
    await waitFor(() => {
      expect(tokenStorage.getAccessToken()).toBeNull();
    });
  });

  it("shows 403 Forbidden page when ANALYST visits ADMIN-only route", async () => {
    tokenStorage.setTokens("acc-123", "ref-456");
    authApi.getProfile.mockResolvedValue({
      id: 2,
      username: "analyst2",
      role: "ANALYST",
    });

    render(
      <MemoryRouter initialEntries={["/users"]}>
        <ToastProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/403 — Access Restricted/i)).toBeInTheDocument();
  });
});
