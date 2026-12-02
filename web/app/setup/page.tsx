"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { setupFirstAdmin } from "@/lib/auth-api";
import { useSession } from "@/lib/session";

export default function SetupAdminPage() {
  const router = useRouter();
  const { authEnabled, setupRequired, refreshSession } = useSession();

  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("Platform Admin");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 10) {
      setError("Password must be at least 10 characters long.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await setupFirstAdmin({
        email: email.trim(),
        display_name: displayName.trim() || "Platform Admin",
        password,
      });
      await refreshSession();
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not complete initial setup.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 480, margin: "60px auto", padding: "0 20px" }}>
      <div className="card stack" style={{ gap: 14, padding: 24 }}>
        <div>
          <span className="badge passed">FIRST-RUN SETUP</span>
          <h1 style={{ margin: "10px 0 4px", fontSize: 22 }}>Create Sole Platform Admin</h1>
          <p className="muted" style={{ margin: 0, fontSize: 13 }}>
            This one-time wizard creates the single administrator account and permanently locks
            itself once completed.
          </p>
        </div>

        {!authEnabled && (
          <div className="verification-box" style={{ fontSize: 12.5 }}>
            <strong>Note:</strong> <code>AUTH_ENABLED</code> is currently <code>false</code> in
            your backend <code>.env</code>. You can still return to the{" "}
            <Link href="/">Launcher Hub</Link> in local single-operator mode.
          </div>
        )}

        {authEnabled && !setupRequired && (
          <div className="verification-box stack" style={{ gap: 8 }}>
            <strong>Setup Already Completed</strong>
            <div className="muted" style={{ fontSize: 13 }}>
              An administrator account already exists. Please sign in instead.
            </div>
            <div>
              <Link href="/login" className="btn-link approve">
                Go to Sign In
              </Link>
            </div>
          </div>
        )}

        {error && <div className="error-box">{error}</div>}

        <form onSubmit={(e) => void handleSubmit(e)} className="stack" style={{ gap: 12 }}>
          <div>
            <label htmlFor="setup-email">Admin Email</label>
            <input
              id="setup-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@example.com"
              disabled={busy}
            />
          </div>

          <div>
            <label htmlFor="setup-name">Display Name</label>
            <input
              id="setup-name"
              type="text"
              required
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Platform Admin"
              disabled={busy}
            />
          </div>

          <div>
            <label htmlFor="setup-password">Password (min 10 characters)</label>
            <input
              id="setup-password"
              type="password"
              required
              minLength={10}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={busy}
            />
          </div>

          <div>
            <label htmlFor="setup-confirm">Confirm Password</label>
            <input
              id="setup-confirm"
              type="password"
              required
              minLength={10}
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              disabled={busy}
            />
          </div>

          <button type="submit" className="approve" disabled={busy}>
            {busy ? "Creating Admin..." : "Create Admin & Enter Factory"}
          </button>
        </form>
      </div>
    </main>
  );
}
