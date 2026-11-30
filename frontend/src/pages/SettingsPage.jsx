import { useState } from "react";
import { KeyRound, Save, ShieldCheck, User as UserIcon } from "lucide-react";
import { authApi } from "../api/authApi";
import { extractApiError } from "../api/client";
import { useAuth } from "../context/useAuth";
import { useToast } from "../context/useToast";

export default function SettingsPage() {
  const { user, refreshProfile } = useAuth();
  const toast = useToast();

  const [profileForm, setProfileForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    email: user?.email || "",
  });
  const [savingProfile, setSavingProfile] = useState(false);

  const [pwForm, setPwForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [savingPw, setSavingPw] = useState(false);

  async function handleProfileSave(event) {
    event.preventDefault();
    setSavingProfile(true);
    try {
      await authApi.updateProfile(profileForm);
      await refreshProfile();
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(extractApiError(err, "Unable to update profile."));
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordChange(event) {
    event.preventDefault();
    if (pwForm.new_password !== pwForm.confirm_password) {
      toast.error("New password and confirmation do not match.");
      return;
    }

    setSavingPw(true);
    try {
      await authApi.changePassword({
        current_password: pwForm.current_password,
        new_password: pwForm.new_password,
      });
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      toast.success("Password updated successfully.");
    } catch (err) {
      toast.error(extractApiError(err, "Failed to update password."));
    } finally {
      setSavingPw(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Profile &amp; Platform Settings
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage your analyst profile, security credentials, and inspect platform governance settings.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Profile Form */}
        <form
          onSubmit={handleProfileSave}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <div className="mb-4 flex items-center gap-2">
            <UserIcon className="h-5 w-5 text-blue-600" />
            <h2 className="text-base font-semibold text-slate-900">Profile Details</h2>
          </div>

          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3 text-xs">
              <div>
                <p className="text-slate-500">Username</p>
                <p className="mt-0.5 font-semibold text-slate-900">{user?.username}</p>
              </div>
              <div>
                <p className="text-slate-500">Role</p>
                <p className="mt-0.5 font-semibold text-blue-700">{user?.role}</p>
              </div>
            </div>

            <div>
              <label htmlFor="profile-email" className="mb-1 block text-xs font-medium text-slate-700">
                Email
              </label>
              <input
                id="profile-email"
                type="email"
                value={profileForm.email}
                onChange={(e) => setProfileForm((f) => ({ ...f, email: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="profile-first" className="mb-1 block text-xs font-medium text-slate-700">
                  First Name
                </label>
                <input
                  id="profile-first"
                  value={profileForm.first_name}
                  onChange={(e) => setProfileForm((f) => ({ ...f, first_name: e.target.value }))}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
                />
              </div>
              <div>
                <label htmlFor="profile-last" className="mb-1 block text-xs font-medium text-slate-700">
                  Last Name
                </label>
                <input
                  id="profile-last"
                  value={profileForm.last_name}
                  onChange={(e) => setProfileForm((f) => ({ ...f, last_name: e.target.value }))}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
                />
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={savingProfile}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
              >
                <Save className="h-3.5 w-3.5" />
                {savingProfile ? "Saving..." : "Save Profile"}
              </button>
            </div>
          </div>
        </form>

        {/* Password Form */}
        <form
          onSubmit={handlePasswordChange}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <div className="mb-4 flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-blue-600" />
            <h2 className="text-base font-semibold text-slate-900">Change Password</h2>
          </div>

          <div className="space-y-4">
            <div>
              <label htmlFor="pw-current" className="mb-1 block text-xs font-medium text-slate-700">
                Current Password
              </label>
              <input
                id="pw-current"
                type="password"
                required
                value={pwForm.current_password}
                onChange={(e) => setPwForm((f) => ({ ...f, current_password: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div>
              <label htmlFor="pw-new" className="mb-1 block text-xs font-medium text-slate-700">
                New Password
              </label>
              <input
                id="pw-new"
                type="password"
                required
                minLength={8}
                value={pwForm.new_password}
                onChange={(e) => setPwForm((f) => ({ ...f, new_password: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div>
              <label htmlFor="pw-confirm" className="mb-1 block text-xs font-medium text-slate-700">
                Confirm New Password
              </label>
              <input
                id="pw-confirm"
                type="password"
                required
                minLength={8}
                value={pwForm.confirm_password}
                onChange={(e) => setPwForm((f) => ({ ...f, confirm_password: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-blue-600"
              />
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={savingPw}
                className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                <KeyRound className="h-3.5 w-3.5" />
                {savingPw ? "Updating..." : "Update Password"}
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Platform Security & Governance Settings */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-3 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-emerald-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Security &amp; Decision-Support Policy
          </h2>
        </div>
        <div className="grid gap-4 text-xs text-slate-600 sm:grid-cols-3">
          <div className="rounded-lg bg-slate-50 p-3.5">
            <p className="font-semibold text-slate-900">Session Token Scope</p>
            <p className="mt-1">
              JWT Access &amp; Refresh tokens are scoped to <code className="font-mono">sessionStorage</code> and cleared automatically on tab closure or sign-out.
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 p-3.5">
            <p className="font-semibold text-slate-900">CSV Import Safeguards</p>
            <p className="mt-1">
              MVP batch ingestion is capped at 5 MB and 500 transactions per upload with per-row schema validation.
            </p>
          </div>
          <div className="rounded-lg bg-slate-50 p-3.5">
            <p className="font-semibold text-slate-900">Human-in-the-Loop Guarantee</p>
            <p className="mt-1">
              FraudShield flags suspicious activity for investigation and never executes automatic banking blocks.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
