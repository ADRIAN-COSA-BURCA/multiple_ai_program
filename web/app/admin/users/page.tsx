"use client";

import { useCallback, useEffect, useState } from "react";
import { AdminShell } from "@/components/layout/AdminShell";
import { TopNav } from "@/components/layout/TopNav";
import {
  adminCreateUser,
  adminDeleteUser,
  adminResetUserPassword,
  adminUpdateUser,
  listUsers,
  type AuthUserRead,
} from "@/lib/auth-api";
import { useSession } from "@/lib/session";

export default function AdminUsersPage() {
  const { authEnabled } = useSession();

  const [users, setUsers] = useState<AuthUserRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create user form
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [tempPassword, setTempPassword] = useState("");
  const [mustChange, setMustChange] = useState(true);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setUsers(await listUsers());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load users.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function handleCreateUser(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (tempPassword.length < 10) {
      setError("Temporary password must be at least 10 characters.");
      return;
    }
    setBusy(true);
    try {
      const created = await adminCreateUser({
        email: email.trim(),
        display_name: displayName.trim(),
        temporary_password: tempPassword,
        must_change_password: mustChange,
      });
      setEmail("");
      setDisplayName("");
      setTempPassword("");
      setMustChange(true);
      setNotice(`Provisioned user "${created.display_name}" (${created.email}).`);
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create user.");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleActive(u: AuthUserRead) {
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const updated = await adminUpdateUser(u.id, { is_active: !u.is_active });
      setNotice(
        updated.is_active
          ? `Reactivated "${updated.email}".`
          : `Suspended "${updated.email}" and revoked all active sessions.`
      );
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update user.");
    } finally {
      setBusy(false);
    }
  }

  async function handleResetPassword(u: AuthUserRead) {
    const nextPwd = window.prompt(
      `Enter a new temporary password (min 10 characters) for ${u.email}:`
    );
    if (!nextPwd) return;
    if (nextPwd.length < 10) {
      setError("Temporary password must be at least 10 characters.");
      return;
    }
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      await adminResetUserPassword(u.id, {
        temporary_password: nextPwd,
        must_change_password: true,
      });
      setNotice(
        `Reset password for "${u.email}". They will be prompted to set a new password on next sign-in.`
      );
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset password.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteUser(u: AuthUserRead) {
    const ok = window.confirm(
      `Permanently delete user "${u.display_name}" (${u.email})? Their existing runs will remain in the database with no owner.`
    );
    if (!ok) return;
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      await adminDeleteUser(u.id);
      setNotice(`Deleted user "${u.email}".`);
      await loadUsers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete user.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <TopNav />
      <AdminShell
        title="Users & Access Control (Option A)"
        subtitle="Admin-provisioned user accounts with Strict Single-Admin policy and per-user project isolation."
        actions={
          <button type="button" className="secondary" onClick={() => void loadUsers()}>
            Refresh
          </button>
        }
      >
        {!authEnabled && (
          <div className="verification-box" style={{ fontSize: 13 }}>
            <strong>Auth Enforcement Currently Off:</strong> Set <code>AUTH_ENABLED=true</code> in{" "}
            <code>.env</code> and restart the API container to enforce login cookies and RBAC. You
            can still pre-provision accounts below.
          </div>
        )}

        {error && <div className="error-box">{error}</div>}
        {notice && (
          <div className="verification-box space-between" style={{ borderColor: "var(--ok)" }}>
            <span>{notice}</span>
            <button
              type="button"
              className="secondary"
              style={{ padding: "2px 8px", fontSize: 12 }}
              onClick={() => setNotice(null)}
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Provision New User */}
        <section className="card stack" style={{ gap: 12 }}>
          <div>
            <h3 style={{ margin: 0 }}>Provision New Standard User</h3>
            <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
              New accounts always receive the <code>user</code> role (Strict Single-Admin policy).
              Passwords are stored as salted Argon2id hashes.
            </div>
          </div>

          <form onSubmit={(e) => void handleCreateUser(e)} className="stack" style={{ gap: 12 }}>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                gap: 12,
              }}
            >
              <div>
                <label htmlFor="new-user-email">Email *</label>
                <input
                  id="new-user-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="developer@example.com"
                  disabled={busy}
                />
              </div>
              <div>
                <label htmlFor="new-user-name">Display Name *</label>
                <input
                  id="new-user-name"
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Alex Developer"
                  disabled={busy}
                />
              </div>
              <div>
                <label htmlFor="new-user-pwd">Temporary Password (min 10 chars) *</label>
                <input
                  id="new-user-pwd"
                  type="password"
                  required
                  minLength={10}
                  autoComplete="new-password"
                  value={tempPassword}
                  onChange={(e) => setTempPassword(e.target.value)}
                  placeholder="At least 10 characters"
                  disabled={busy}
                />
              </div>
            </div>

            <div className="space-between" style={{ flexWrap: "wrap", gap: 10 }}>
              <label className="row" style={{ margin: 0, cursor: "pointer" }}>
                <input
                  type="checkbox"
                  style={{ width: "auto" }}
                  checked={mustChange}
                  onChange={(e) => setMustChange(e.target.checked)}
                  disabled={busy}
                />
                <span style={{ fontSize: 13 }}>
                  Require password change on first sign-in (recommended)
                </span>
              </label>

              <button type="submit" className="approve" disabled={busy}>
                {busy ? "Creating..." : "+ Create User"}
              </button>
            </div>
          </form>
        </section>

        {/* User Directory */}
        <section className="card stack" style={{ gap: 10 }}>
          <h3 style={{ margin: 0 }}>Account Directory ({users.length})</h3>
          {loading ? (
            <div className="muted">Loading accounts...</div>
          ) : users.length === 0 ? (
            <div className="muted" style={{ fontSize: 13 }}>
              No accounts created yet. When <code>AUTH_ENABLED=true</code>, visit{" "}
              <code>/setup</code> to create the sole Platform Admin.
            </div>
          ) : (
            <div className="stack" style={{ gap: 8 }}>
              {users.map((u) => (
                <div key={u.id} className="task-row space-between" style={{ flexWrap: "wrap", gap: 10 }}>
                  <div>
                    <div className="row" style={{ gap: 8, alignItems: "center" }}>
                      <strong>{u.display_name}</strong>
                      <span className={`badge ${u.role === "admin" ? "passed" : ""}`}>
                        {u.role.toUpperCase()}
                      </span>
                      <span className={`badge ${u.is_active ? "completed" : "failed"}`}>
                        {u.is_active ? "ACTIVE" : "SUSPENDED"}
                      </span>
                      {u.must_change_password && (
                        <span className="badge awaiting_approval">MUST CHANGE PWD</span>
                      )}
                    </div>
                    <div className="muted" style={{ fontSize: 12.5, marginTop: 3 }}>
                      {u.email} · Created {new Date(u.created_at).toLocaleDateString()}
                    </div>
                  </div>

                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      className="secondary"
                      style={{ padding: "4px 10px", fontSize: 12 }}
                      disabled={busy}
                      onClick={() => void handleResetPassword(u)}
                    >
                      Reset Password
                    </button>
                    {u.role !== "admin" && (
                      <>
                        <button
                          type="button"
                          className="secondary"
                          style={{ padding: "4px 10px", fontSize: 12 }}
                          disabled={busy}
                          onClick={() => void handleToggleActive(u)}
                        >
                          {u.is_active ? "Suspend" : "Activate"}
                        </button>
                        <button
                          type="button"
                          className="danger"
                          style={{ padding: "4px 10px", fontSize: 12 }}
                          disabled={busy}
                          onClick={() => void handleDeleteUser(u)}
                        >
                          Delete
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </AdminShell>
    </>
  );
}
