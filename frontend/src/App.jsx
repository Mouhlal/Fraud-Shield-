import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/auth/ProtectedRoute";
import { AppLayout } from "./components/layout/AppLayout";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import LoginPage from "./pages/LoginPage";

function SectionPlaceholder({ title, description }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
      <p className="mt-1 text-sm text-slate-500">{description}</p>
    </div>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route
          path="/"
          element={
            <SectionPlaceholder
              title="Fraud Analytics Dashboard"
              description="Interactive KPIs, trends, and alerts overview."
            />
          }
        />
        <Route
          path="/transactions"
          element={
            <SectionPlaceholder
              title="Transactions"
              description="Transaction history, filters, and prediction log."
            />
          }
        />
        <Route
          path="/import"
          element={
            <SectionPlaceholder
              title="CSV Import"
              description="Batch upload and validation."
            />
          }
        />
        <Route
          path="/predict"
          element={
            <SectionPlaceholder
              title="Risk Analysis & SHAP Explainability"
              description="Single transaction risk scoring and SHAP feature contributions."
            />
          }
        />
        <Route
          path="/alerts"
          element={
            <SectionPlaceholder
              title="Alert Queue"
              description="Human-in-the-loop fraud alert investigation."
            />
          }
        />
        <Route
          path="/models"
          element={
            <SectionPlaceholder
              title="Model Performance"
              description="ML evaluation metrics and thresholds."
            />
          }
        />
        <Route
          path="/users"
          element={
            <ProtectedRoute allowedRoles={["ADMIN"]}>
              <SectionPlaceholder
                title="User Management"
                description="Manage analyst and administrator accounts."
              />
            </ProtectedRoute>
          }
        />
        <Route
          path="/settings"
          element={
            <SectionPlaceholder
              title="Profile & Settings"
              description="Account settings and password management."
            />
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
