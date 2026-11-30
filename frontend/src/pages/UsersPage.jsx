import { useCallback, useEffect, useState } from "react";
import { Shield, UserCheck, UserPlus, UserX } from "lucide-react";
import { authApi } from "../api/authApi";
import { extractApiError } from "../api/client";
import { DataTable } from "../components/ui/DataTable";
import { ErrorState } from "../components/ui/ErrorState";
import { Modal } from "../components/ui/Modal";
import { StatusBadge } from "../components/ui/StatusBadge";
import { useAuth } from "../context/useAuth";
import { useToast } from "../context/useToast";
import { formatDateTime } from "../utils/formatters";

const INITIAL_FORM = {
  username: "",
  email: "",
  first_name: "",
  last_name: "",
  role: "ANALYST",
  password: "",
};

export default function UsersPage() {
  const { user: currentUser } = useAuth();
  const toast = useToast();

  const [users, setUsers] = useState({ results: [], count: 0 });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await authApi.listUsers({ page, page_size: 20 });
      setUsers(res);
    } catch (err) {
      setError(extractApiError(err, "Unable to load users."));
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  async function handleCreateUser(event) {
    event.preventDefault();
    setFormError("");
    setSubmitting(true);
    try {
      await authApi.createUser(form);
      toast.success(`User '${form.username}' created.`);
      setForm(INITIAL_FORM);
      setCreateOpen(false);
      fetchUsers();
    } catch (err) {
      setFormError(extractApiError(err, "Failed to create user."));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleUpdateUser(targetUser, patch, successMsg) {
    try {
      await authApi.updateUser(targetUser.id, patch);
      toast.success(successMsg);
      fetchUsers();
    } catch (err) {
      toast.error(extractApiError(err, "Unable to update user."));
    }
  }

  const columns = [
    {
      key: "username",
      label: "User",
      render: (row) => (
        <div>
          <p className="font-semibold text-slate-900">{row.username}</p>
          <p className="text-xs text-slate-500">{row.email || "—"}</p>
        </div>
      ),
    },
    {
      key: "name",
      label: "Full Name",
      render: (row) => (
        <span className="text-xs text-slate-700">
          {[row.first_name, row.last_name].filter(Boolean).join(" ") || "—"}
        </span>
      ),
    },
    {
      key: "role",
      label: "Role",
      render: (row) => (
        <select
          aria-label={`Role for ${row.username}`}
          disabled={row.id === currentUser?.id}
          value={row.role}
          onChange={(e) =>
            handleUpdateUser(
              row,
              { role: e.target.value },
              `Role updated to ${e.target.value} for ${row.username}.`
            )
          }
          className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 disabled:bg-slate-100 disabled:text-slate-500"
        >
          <option value="ANALYST">ANALYST</option>
          <option value="ADMIN">ADMIN</option>
        </select>
      ),
    },
    {
      key: "is_active",
      label: "Status",
      render: (row) => (
        <StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} />
      ),
    },
    {
      key: "date_joined",
      label: "Joined",
      render: (row) => (
        <span className="text-xs text-slate-500">{formatDateTime(row.date_joined)}</span>
      ),
    },
    {
      key: "actions",
      label: "Actions",
      render: (row) => {
        const isSelf = row.id === currentUser?.id;
        return (
          <button
            type="button"
            disabled={isSelf}
            onClick={() =>
              handleUpdateUser(
                row,
                { is_active: !row.is_active },
                `${row.username} ${row.is_active ? "deactivated" : "activated"}.`
              )
            }
            className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-medium transition disabled:cursor-not-allowed disabled:opacity-40 ${
              row.is_active
                ? "border-red-200 text-red-700 hover:bg-red-50"
                : "border-emerald-200 text-emerald-700 hover:bg-emerald-50"
            }`}
          >
            {row.is_active ? (
              <>
                <UserX className="h-3.5 w-3.5" />
                Deactivate
              </>
            ) : (
              <>
                <UserCheck className="h-3.5 w-3.5" />
                Activate
              </>
            )}
          </button>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            User &amp; Role Management
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Admin-only governance for Financial Analyst and Administrator accounts.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setFormError("");
            setCreateOpen(true);
          }}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-blue-700"
        >
          <UserPlus className="h-4 w-4" />
          New User
        </button>
      </div>

      {error ? (
        <ErrorState message={error} onRetry={fetchUsers} />
      ) : (
        <DataTable
          columns={columns}
          rows={users.results}
          loading={loading}
          page={page}
          totalCount={users.count}
          pageSize={20}
          onPageChange={setPage}
        />
      )}

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Platform User"
      >
        <form onSubmit={handleCreateUser} className="space-y-4">
          {formError && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {formError}
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="new-username" className="mb-1 block text-xs font-medium text-slate-700">
                Username *
              </label>
              <input
                id="new-username"
                required
                value={form.username}
                onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div>
              <label htmlFor="new-email" className="mb-1 block text-xs font-medium text-slate-700">
                Email
              </label>
              <input
                id="new-email"
                type="email"
                value={form.email}
                onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div>
              <label htmlFor="new-first" className="mb-1 block text-xs font-medium text-slate-700">
                First Name
              </label>
              <input
                id="new-first"
                value={form.first_name}
                onChange={(e) => setForm((f) => ({ ...f, first_name: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div>
              <label htmlFor="new-last" className="mb-1 block text-xs font-medium text-slate-700">
                Last Name
              </label>
              <input
                id="new-last"
                value={form.last_name}
                onChange={(e) => setForm((f) => ({ ...f, last_name: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="new-role" className="mb-1 block text-xs font-medium text-slate-700">
                Role
              </label>
              <div className="relative">
                <Shield className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <select
                  id="new-role"
                  value={form.role}
                  onChange={(e) => setForm((f) => ({ ...f, role: e.target.value }))}
                  className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none focus:border-blue-600"
                >
                  <option value="ANALYST">ANALYST</option>
                  <option value="ADMIN">ADMIN</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="new-password" className="mb-1 block text-xs font-medium text-slate-700">
                Initial Password *
              </label>
              <input
                id="new-password"
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {submitting ? "Creating..." : "Create User"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
