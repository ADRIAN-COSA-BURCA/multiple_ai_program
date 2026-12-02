"use client";

import { useCallback, useEffect, useState } from "react";
import { AdminShell } from "@/components/layout/AdminShell";
import { TopNav } from "@/components/layout/TopNav";
import { API_BASE, getHealth, type HealthStatus, type LlmProviderOption } from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";
import { useSession, type UserRole } from "@/lib/session";

const KNOWN_DRAFT_KEYS = [
  "factory_studio_draft_v2",
  "factory_fullstack_draft_v1",
  "factory_backend_api_draft_v1",
  "factory:draft:static-web",
  "factory:draft:dynamic-web",
  "factory:draft:backend-api",
  "factory:draft:mobile-app",
];

interface DraftInfo {
  key: string;
  bytes: number;
}

export default function AdminSettingsPage() {
  const {
    provider,
    setProvider,
    apiKey,
    setApiKey,
    llmModel,
    setLlmModel,
    ollamaUrl,
    setOllamaUrl,
    rememberKeyInSession,
    setRememberKeyInSession,
    resetLlmSettings,
  } = useLlmSettings();

  const { user, role, setPreviewRole } = useSession();

  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [drafts, setDrafts] = useState<DraftInfo[]>([]);
  const [notice, setNotice] = useState<string | null>(null);

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await getHealth());
    } catch {
      setHealth({ status: "degraded", db: "error" });
    }
  }, []);

  const scanDrafts = useCallback(() => {
    try {
      const found: DraftInfo[] = [];
      for (const key of KNOWN_DRAFT_KEYS) {
        const val = localStorage.getItem(key);
        if (val !== null) {
          found.push({ key, bytes: new Blob([val]).size });
        }
      }
      setDrafts(found);
    } catch {
      setDrafts([]);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    scanDrafts();
  }, [refreshHealth, scanDrafts]);

  function handleClearDraft(key: string) {
    try {
      localStorage.removeItem(key);
      scanDrafts();
      setNotice(`Cleared local draft "${key}".`);
    } catch {
      // ignore
    }
  }

  function handleClearAllDrafts() {
    try {
      for (const d of drafts) {
        localStorage.removeItem(d.key);
      }
      scanDrafts();
      setNotice("Cleared all saved studio drafts from this browser.");
    } catch {
      // ignore
    }
  }

  return (
    <>
      <TopNav health={health} />
      <AdminShell
        title="Platform Settings & Operations"
        subtitle="Manage global LLM provider defaults, session RBAC preview, API diagnostics, and browser drafts."
        actions={
          <button type="button" className="secondary" onClick={() => void refreshHealth()}>
            Refresh Health
          </button>
        }
      >
        {notice && (
          <div className="verification-box space-between">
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

        {/* System Health & Endpoints */}
        <section className="card stack" style={{ gap: 10 }}>
          <div className="space-between" style={{ flexWrap: "wrap", gap: 8 }}>
            <h3 style={{ margin: 0 }}>Backend &amp; Database Diagnostics</h3>
            <a
              className="btn-link secondary"
              href={`${API_BASE}/docs`}
              target="_blank"
              rel="noreferrer"
            >
              Open Swagger API Docs ↗
            </a>
          </div>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
              gap: 12,
            }}
          >
            <div className="verification-box">
              <div className="muted" style={{ fontSize: 12 }}>
                FastAPI Status
              </div>
              <strong style={{ fontSize: 15 }}>
                {health ? health.status.toUpperCase() : "CHECKING..."}
              </strong>
            </div>
            <div className="verification-box">
              <div className="muted" style={{ fontSize: 12 }}>
                MySQL Database
              </div>
              <strong style={{ fontSize: 15 }}>
                {health ? health.db.toUpperCase() : "CHECKING..."}
              </strong>
            </div>
            <div className="verification-box">
              <div className="muted" style={{ fontSize: 12 }}>
                Configured API Base URL
              </div>
              <code style={{ fontSize: 12.5 }}>{API_BASE}</code>
            </div>
          </div>
        </section>

        {/* Global LLM Provider Settings */}
        <section className="card stack" style={{ gap: 12 }}>
          <div className="space-between" style={{ flexWrap: "wrap", gap: 8 }}>
            <div>
              <h3 style={{ margin: 0 }}>Global LLM Provider &amp; Session Overrides</h3>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
                Shared across all studios, pre-flight analysis, code inspection, and iteration runs.
              </div>
            </div>
            <button
              type="button"
              className="secondary"
              onClick={() => {
                resetLlmSettings();
                setNotice("Reset LLM provider and session overrides to .env defaults.");
              }}
            >
              Reset to .env Defaults
            </button>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: 12,
            }}
          >
            <div>
              <label htmlFor="admin-llm-provider">Active Provider</label>
              <select
                id="admin-llm-provider"
                value={provider}
                onChange={(e) => setProvider(e.target.value as LlmProviderOption)}
              >
                <option value="">Default (.env)</option>
                <option value="gemini">Google Gemini</option>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="ollama">Ollama (local)</option>
                <option value="fake">Offline Demo (free)</option>
              </select>
            </div>

            <div>
              <label htmlFor="admin-llm-model">Model Override (optional)</label>
              <input
                id="admin-llm-model"
                value={llmModel}
                onChange={(e) => setLlmModel(e.target.value)}
                placeholder="e.g. gemini-3.8-flash / gpt-4o-mini / qwen2.5-coder:7b"
              />
            </div>

            <div>
              <label htmlFor="admin-llm-apikey">API Key Override (optional)</label>
              <input
                id="admin-llm-apikey"
                type="password"
                autoComplete="off"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Uses backend .env key if blank"
              />
            </div>

            <div>
              <label htmlFor="admin-llm-ollama">Ollama Base URL (optional)</label>
              <input
                id="admin-llm-ollama"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
                placeholder="http://host.docker.internal:11434"
              />
            </div>
          </div>

          <label className="row" style={{ margin: 0, cursor: "pointer" }}>
            <input
              type="checkbox"
              style={{ width: "auto" }}
              checked={rememberKeyInSession}
              onChange={(e) => setRememberKeyInSession(e.target.checked)}
            />
            <span style={{ fontSize: 13 }}>
              Remember API key, model, and Ollama URL in this browser tab (sessionStorage only)
            </span>
          </label>
        </section>

        {/* Session & RBAC Preview */}
        <section className="card stack" style={{ gap: 10 }}>
          <h3 style={{ margin: 0 }}>Session &amp; RBAC Preview</h3>
          <div className="muted" style={{ fontSize: 13 }}>
            Signed in as <strong>{user.name}</strong> (<code>{user.email}</code>). Toggle between{" "}
            <code>admin</code> and <code>user</code> to verify role-guarded routes and navigation
            visibility.
          </div>
          <div className="row" style={{ gap: 10, alignItems: "center" }}>
            <label htmlFor="admin-role-select" style={{ margin: 0 }}>
              Active Role Preview:
            </label>
            <select
              id="admin-role-select"
              style={{ width: "auto" }}
              value={role}
              onChange={(e) => setPreviewRole(e.target.value as UserRole)}
            >
              <option value="admin">Admin (Full Control Plane)</option>
              <option value="user">User (Standard Workspaces Only)</option>
            </select>
          </div>
        </section>

        {/* Local Studio Drafts */}
        <section className="card stack" style={{ gap: 10 }}>
          <div className="space-between" style={{ flexWrap: "wrap", gap: 8 }}>
            <div>
              <h3 style={{ margin: 0 }}>Saved Browser Studio Drafts ({drafts.length})</h3>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
                Auto-saved studio configurations stored locally in this browser.
              </div>
            </div>
            {drafts.length > 0 && (
              <button type="button" className="danger" onClick={handleClearAllDrafts}>
                Clear All Drafts
              </button>
            )}
          </div>

          {drafts.length === 0 ? (
            <div className="muted" style={{ fontSize: 13 }}>
              No local studio drafts currently saved in this browser.
            </div>
          ) : (
            <div className="stack" style={{ gap: 6 }}>
              {drafts.map((d) => (
                <div key={d.key} className="task-row space-between">
                  <div>
                    <code>{d.key}</code>
                    <span className="muted" style={{ marginLeft: 10, fontSize: 12 }}>
                      {(d.bytes / 1024).toFixed(1)} KB
                    </span>
                  </div>
                  <button
                    type="button"
                    className="secondary"
                    style={{ padding: "3px 10px", fontSize: 12 }}
                    onClick={() => handleClearDraft(d.key)}
                  >
                    Clear
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </AdminShell>
    </>
  );
}
