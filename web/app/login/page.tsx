"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { loginWithPassword } from "@/lib/auth-api";
import { useSession } from "@/lib/session";

export default function LoginPage() {
  const router = useRouter();
  const { authEnabled, refreshSession } = useSession();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const user = await loginWithPassword({ email: email.trim(), password });
      await refreshSession();
      if (user.must_change_password) {
        router.replace("/change-password");
      } else {
        router.replace("/");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 440, margin: "72px auto", padding: "0 20px" }}>
      <div className="card stack" style={{ gap: 14, padding: 24 }}>
        <div>
          <h1 style={{ margin: "0 0 4px", fontSize: 22 }}>Personal AI Software Factory</h1>
          <p className="muted" style={{ margin: 0, fontSize: 13 }}>
            Sign in with your administrator or provisioned user account.
          </p>
        </div>

        {!authEnabled && (
          <div className="verification-box" style={{ fontSize: 12.5 }}>
            Local single-operator mode is active (<code>AUTH_ENABLED=false</code>).{" "}
            <Link href="/">Return to Launcher Hub</Link>.
          </div>
        )}

        {error && <div className="error-box">{error}</div>}

        <form onSubmit={(e) => void handleSubmit(e)} className="stack" style={{ gap: 12 }}>
          <div>
            <label htmlFor="login-email">Email</label>
            <input
              id="login-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              disabled={busy}
            />
          </div>

          <div>
            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={busy}
            />
          </div>

          <button type="submit" className="approve" disabled={busy}>
            {busy ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="muted" style={{ fontSize: 12, textAlign: "center" }}>
          Accounts are provisioned by the Platform Administrator (invite-only).
        </div>
      </div>
    </main>
  );
}
