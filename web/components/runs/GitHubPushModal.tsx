"use client";

import { useEffect, useRef, useState } from "react";
import { pushToGitHub } from "@/lib/api";

export interface GitHubPushModalProps {
  open: boolean;
  runId: string | null;
  onClose: () => void;
}

export function GitHubPushModal({ open, runId, onClose }: GitHubPushModalProps) {
  const [repoUrl, setRepoUrl] = useState("");
  const [branch, setBranch] = useState("main");
  const [token, setToken] = useState("");
  const [force, setForce] = useState(false);
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const repoInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (open) {
      setSuccess(null);
      setError(null);
      requestAnimationFrame(() => {
        repoInputRef.current?.focus();
      });
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !busy) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, busy, onClose]);

  if (!open || !runId) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!runId) return;
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      const res = await pushToGitHub(runId, {
        repo_url: repoUrl.trim(),
        branch: branch.trim() || "main",
        token: token.trim() || undefined,
        force,
      });
      setSuccess(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "GitHub push failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={() => !busy && onClose()}>
      <div
        className="modal-card stack"
        role="dialog"
        aria-modal="true"
        aria-labelledby="github-push-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h2 id="github-push-title" style={{ margin: 0, fontSize: "18px" }}>
            Push Project to GitHub
          </h2>
          <button
            type="button"
            className="secondary"
            style={{ padding: "2px 8px", fontSize: "14px" }}
            onClick={() => !busy && onClose()}
            disabled={busy}
            aria-label="Close"
          >
            ✕
          </button>
        </div>
        <p className="muted" style={{ margin: "4px 0 12px", fontSize: "13px" }}>
          Push all commits and generated files from workspace <code>{runId.slice(0, 8)}</code> to
          your remote GitHub repository.
        </p>

        <form onSubmit={(e) => void handleSubmit(e)} className="stack">
          <div>
            <label
              htmlFor="github-repo-url"
              style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}
            >
              <strong>GitHub Repository URL *</strong>
            </label>
            <input
              ref={repoInputRef}
              id="github-repo-url"
              type="text"
              placeholder="https://github.com/username/repository.git"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
              required
              disabled={busy}
              style={{ width: "100%" }}
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: "12px" }}>
            <div>
              <label
                htmlFor="github-branch"
                style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}
              >
                <strong>Branch</strong>
              </label>
              <input
                id="github-branch"
                type="text"
                placeholder="main"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                disabled={busy}
                style={{ width: "100%" }}
              />
            </div>
            <div>
              <label
                htmlFor="github-pat"
                style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}
              >
                <strong>Personal Access Token (PAT)</strong>
              </label>
              <input
                id="github-pat"
                type="password"
                placeholder="ghp_... (or leave blank if set in .env)"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                disabled={busy}
                style={{ width: "100%" }}
              />
            </div>
          </div>

          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: "8px",
              fontSize: "12px",
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={force}
              onChange={(e) => setForce(e.target.checked)}
              disabled={busy}
            />
            <span>
              Force push (<code>--force</code>, overwrite remote branch history)
            </span>
          </label>

          {error && (
            <div className="alert danger" style={{ fontSize: "13px" }}>
              {error}
            </div>
          )}
          {success && (
            <div className="alert ok" style={{ fontSize: "13px" }}>
              {success}
            </div>
          )}

          <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
            <button
              type="button"
              className="secondary"
              onClick={onClose}
              disabled={busy}
            >
              Close
            </button>
            <button
              type="submit"
              className="approve"
              disabled={busy || !repoUrl.trim()}
            >
              {busy ? "Pushing..." : "Push to GitHub"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
