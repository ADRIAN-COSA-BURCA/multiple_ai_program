"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { TopNav } from "@/components/layout/TopNav";
import { changeOwnPassword } from "@/lib/auth-api";
import { useSession } from "@/lib/session";

export default function ChangePasswordPage() {
  const router = useRouter();
  const { user, authEnabled, refreshSession } = useSession();

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    if (newPassword.length < 10) {
      setError("New password must be at least 10 characters long.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("New passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await changeOwnPassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      await refreshSession();
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setSuccess("Password updated successfully. All other sessions have been signed out.");
      if (user.mustChangePassword) {
        router.replace("/");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not change password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <TopNav />
      <main style={{ maxWidth: 480, margin: "40px auto", padding: "0 20px" }}>
        <div className="card stack" style={{ gap: 14, padding: 24 }}>
          <div>
            <h2 style={{ margin: 0 }}>Change Password</h2>
            <p className="muted" style={{ margin: "4px 0 0", fontSize: 13 }}>
              {user.mustChangePassword
                ? "Your administrator set a temporary password. Please choose a new password to continue."
                : "Update your account password. All other active sessions will be revoked."}
            </p>
          </div>

          {!authEnabled && (
            <div className="verification-box" style={{ fontSize: 12.5 }}>
              Authentication is disabled (<code>AUTH_ENABLED=false</code>).{" "}
              <Link href="/">Return to Launcher Hub</Link>.
            </div>
          )}

          {error && <div className="error-box">{error}</div>}
          {success && (
            <div className="verification-box" style={{ borderColor: "var(--ok)" }}>
              {success}
            </div>
          )}

          <form onSubmit={(e) => void handleSubmit(e)} className="stack" style={{ gap: 12 }}>
            <div>
              <label htmlFor="cp-current">Current Password</label>
              <input
                id="cp-current"
                type="password"
                required
                autoComplete="current-password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                disabled={busy || !authEnabled}
              />
            </div>

            <div>
              <label htmlFor="cp-new">New Password (min 10 characters)</label>
              <input
                id="cp-new"
                type="password"
                required
                minLength={10}
                autoComplete="new-password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                disabled={busy || !authEnabled}
              />
            </div>

            <div>
              <label htmlFor="cp-confirm">Confirm New Password</label>
              <input
                id="cp-confirm"
                type="password"
                required
                minLength={10}
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={busy || !authEnabled}
              />
            </div>

            <div className="row">
              <button type="submit" className="approve" disabled={busy || !authEnabled}>
                {busy ? "Updating..." : "Update Password"}
              </button>
              {!user.mustChangePassword && (
                <Link href="/" className="btn-link secondary">
                  Cancel
                </Link>
              )}
            </div>
          </form>
        </div>
      </main>
    </>
  );
}
