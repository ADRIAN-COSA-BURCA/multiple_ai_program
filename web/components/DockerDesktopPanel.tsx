"use client";

import { useCallback, useEffect, useState } from "react";
import {
  DockerActionResult,
  DockerEnvironmentStatus,
  DockerOverview,
  DockerPrepareResult,
  LlmOverrides,
  LlmProviderOption,
  getDockerLogs,
  getDockerOverview,
  getRunDockerStatus,
  prepareDockerEnvironment,
  startDockerEnvironment,
  stopDockerEnvironment,
} from "@/lib/api";

interface Props {
  initialRunId?: string | null;
  provider: LlmProviderOption;
  onProviderChange: (p: LlmProviderOption) => void;
  llmOverrides: LlmOverrides;
}

export default function DockerDesktopPanel({
  initialRunId,
  provider,
  onProviderChange,
  llmOverrides,
}: Props) {
  const [overview, setOverview] = useState<DockerOverview | null>(null);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(initialRunId ?? null);
  const [detail, setDetail] = useState<DockerEnvironmentStatus | null>(null);
  const [logs, setLogs] = useState<string>("");
  const [instruction, setInstruction] = useState("");
  const [appPortInput, setAppPortInput] = useState("");
  const [dbPortInput, setDbPortInput] = useState("");
  const [rebuild, setRebuild] = useState(true);
  const [removeVolumes, setRemoveVolumes] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [lastPrepare, setLastPrepare] = useState<DockerPrepareResult | null>(null);
  const [lastActionOutput, setLastActionOutput] = useState<string>("");

  const loadOverview = useCallback(async () => {
    try {
      const data = await getDockerOverview();
      setOverview(data);
      setSelectedRunId((prev) => {
        if (prev && data.environments.some((e) => e.run_id === prev)) return prev;
        if (initialRunId && data.environments.some((e) => e.run_id === initialRunId)) {
          return initialRunId;
        }
        return data.environments[0]?.run_id ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Docker Desktop overview.");
    }
  }, [initialRunId]);

  const loadRunStatus = useCallback(async (runId: string) => {
    try {
      const st = await getRunDockerStatus(runId);
      setDetail(st);
      if (st.running) {
        const logRes = await getDockerLogs(runId, 200);
        setLogs(logRes.logs);
      } else {
        setLogs("");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to inspect run Docker status.");
    }
  }, []);

  useEffect(() => {
    if (initialRunId) setSelectedRunId(initialRunId);
  }, [initialRunId]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    if (selectedRunId) {
      setError(null);
      setNotice(null);
      setLastPrepare(null);
      setLastActionOutput("");
      void loadRunStatus(selectedRunId);
    }
  }, [selectedRunId, loadRunStatus]);

  async function handlePrepare() {
    if (!selectedRunId) return;
    setBusyAction("prepare");
    setError(null);
    setNotice(null);
    try {
      const res = await prepareDockerEnvironment(
        selectedRunId,
        instruction,
        provider,
        llmOverrides
      );
      setLastPrepare(res);
      setDetail(res.status);
      setNotice(
        `DevOps Specialist generated ${res.generated_files.length} file(s): ${res.generated_files.join(", ")}`
      );
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate Docker files.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleLaunch() {
    if (!selectedRunId) return;
    setBusyAction("up");
    setError(null);
    setNotice(null);
    try {
      const parsedAppPort = appPortInput.trim() ? Number(appPortInput.trim()) : null;
      const parsedDbPort = dbPortInput.trim() ? Number(dbPortInput.trim()) : null;
      const res: DockerActionResult = await startDockerEnvironment(selectedRunId, {
        rebuild,
        app_port: parsedAppPort,
        db_port: parsedDbPort,
      });
      setDetail(res.status);
      setLastActionOutput(res.output);
      if (res.success) {
        setNotice(res.message);
      } else {
        setError(res.message);
      }
      const logRes = await getDockerLogs(selectedRunId, 200);
      setLogs(logRes.logs);
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch Docker environment.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleStop() {
    if (!selectedRunId) return;
    setBusyAction("down");
    setError(null);
    setNotice(null);
    try {
      const res = await stopDockerEnvironment(selectedRunId, removeVolumes);
      setDetail(res.status);
      setLastActionOutput(res.output);
      if (res.success) {
        setNotice(res.message);
        setLogs("");
      } else {
        setError(res.message);
      }
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to stop Docker environment.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleRefreshLogs() {
    if (!selectedRunId) return;
    setBusyAction("logs");
    try {
      await loadRunStatus(selectedRunId);
      const logRes = await getDockerLogs(selectedRunId, 250);
      setLogs(logRes.logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch container logs.");
    } finally {
      setBusyAction(null);
    }
  }

  const selectedSummary = overview?.environments.find((e) => e.run_id === selectedRunId) ?? null;

  return (
    <main className="layout">
      <aside className="stack">
        <section className="card stack">
          <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
            <h2 style={{ margin: 0 }}>Docker Desktop</h2>
            <button
              type="button"
              className="secondary"
              onClick={() => void loadOverview()}
              disabled={busyAction !== null}
            >
              Refresh
            </button>
          </div>

          <div
            className="gate-banner"
            style={{
              borderColor: overview?.docker_available
                ? "rgba(34, 197, 94, 0.4)"
                : "rgba(239, 68, 68, 0.45)",
            }}
          >
            <strong>
              Daemon:{" "}
              {overview === null
                ? "Checking..."
                : overview.docker_available
                  ? "ONLINE (Docker Desktop Connected)"
                  : "OFFLINE"}
            </strong>
            {overview && !overview.docker_available && overview.docker_error && (
              <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                {overview.docker_error}
              </div>
            )}
          </div>

          <div>
            <label htmlFor="docker-provider">DevOps Agent LLM Provider</label>
            <select
              id="docker-provider"
              value={provider}
              onChange={(e) => onProviderChange(e.target.value as LlmProviderOption)}
            >
              <option value="">Default (.env)</option>
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic Claude</option>
              <option value="ollama">Ollama (local)</option>
              <option value="fake">Offline demo (fake)</option>
            </select>
          </div>

          <div>
            <h3 style={{ marginBottom: 8 }}>
              Project Workspaces ({overview?.environments.length ?? 0})
            </h3>
            {!overview || overview.environments.length === 0 ? (
              <div className="muted">No project workspaces yet. Build or ingest a project first.</div>
            ) : (
              <div className="stack" style={{ gap: 6 }}>
                {overview.environments.map((env) => {
                  const active = env.run_id === selectedRunId;
                  const badge = env.running
                    ? "RUNNING"
                    : env.has_compose
                      ? "READY"
                      : "NEEDS DOCKER";
                  const badgeColor = env.running
                    ? "#22c55e"
                    : env.has_compose
                      ? "#38bdf8"
                      : "#f59e0b";
                  return (
                    <button
                      key={env.run_id}
                      type="button"
                      className={active ? "approve" : "secondary"}
                      style={{
                        textAlign: "left",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 8,
                      }}
                      onClick={() => setSelectedRunId(env.run_id)}
                    >
                      <div>
                        <div style={{ fontWeight: 600 }}>{env.project_name}</div>
                        <div style={{ fontSize: 11, opacity: 0.8 }}>
                          {env.run_id.slice(0, 8)} · {env.mode}
                        </div>
                      </div>
                      <span
                        style={{
                          fontSize: 11,
                          fontWeight: 700,
                          color: active ? "#0f172a" : badgeColor,
                        }}
                      >
                        {badge}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </section>
      </aside>

      <section className="card stack">
        {!selectedRunId || !detail ? (
          <div className="muted" style={{ padding: 24, textAlign: "center" }}>
            Select a project workspace on the left to generate turnkey Docker Desktop files,
            launch containers with conflict-free ports, open the live app, and inspect logs.
          </div>
        ) : (
          <>
            <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <h2 style={{ marginBottom: 4 }}>
                  {selectedSummary?.project_name ?? "Workspace"}{" "}
                  <span className="muted" style={{ fontSize: 14 }}>
                    ({detail.compose_project})
                  </span>
                </h2>
                <div className="muted" style={{ fontSize: 12 }}>
                  Directory: <code>{detail.project_dir}</code>
                </div>
              </div>
              {detail.primary_url && (
                <a
                  className="btn-link approve"
                  href={detail.primary_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open Live App ({detail.primary_url})
                </a>
              )}
            </div>

            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <span className="health-pill">
                <span className={`health-dot ${detail.has_dockerfile ? "ok" : "error"}`} />
                Dockerfile: {detail.has_dockerfile ? "Ready" : "Missing"}
              </span>
              <span className="health-pill">
                <span className={`health-dot ${detail.has_compose ? "ok" : "error"}`} />
                docker-compose.yml: {detail.has_compose ? "Ready" : "Missing"}
              </span>
              <span className="health-pill">
                <span className={`health-dot ${detail.has_env ? "ok" : "error"}`} />
                .env: {detail.has_env ? "Configured" : "Auto-generated on launch"}
              </span>
              {detail.app_port && (
                <span className="health-pill">APP_PORT: {detail.app_port}</span>
              )}
              {detail.db_port && (
                <span className="health-pill">DB_PORT: {detail.db_port}</span>
              )}
            </div>

            {error && <div className="error-box">{error}</div>}
            {notice && <div className="gate-banner">{notice}</div>}

            <div className="gate-banner stack" style={{ gap: 10 }}>
              <div>
                <strong>Step 1: Generate / Upgrade Turnkey Docker Files (DevOps AI Agent)</strong>
                <div className="muted" style={{ fontSize: 13 }}>
                  Inspects your project stack (PHP, Python, Node/TS, Java, MySQL/Postgres, or
                  Static HTML/CSS/JS) and creates self-contained <code>Dockerfile</code>,{" "}
                  <code>docker-compose.yml</code>, <code>.dockerignore</code>, and{" "}
                  <code>.env</code> ready for Docker Desktop.
                </div>
              </div>
              <input
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
                placeholder="Optional packaging note (e.g. include phpMyAdmin, seed sample data, use PostgreSQL 16)..."
                disabled={busyAction !== null}
              />
              <div className="row">
                <button
                  type="button"
                  className="secondary"
                  onClick={() => void handlePrepare()}
                  disabled={busyAction !== null}
                >
                  {busyAction === "prepare"
                    ? "DevOps Agent Working..."
                    : detail.has_compose
                      ? "Regenerate / Upgrade Docker Files"
                      : "Generate Docker Files (DevOps AI)"}
                </button>
              </div>
              {lastPrepare && (
                <div className="muted" style={{ fontSize: 12 }}>
                  <strong>{lastPrepare.stack_detected}</strong> · {lastPrepare.summary} (Tokens:{" "}
                  {lastPrepare.prompt_tokens} in / {lastPrepare.completion_tokens} out · $
                  {lastPrepare.estimated_cost_usd})
                </div>
              )}
            </div>

            <div className="gate-banner stack" style={{ gap: 10 }}>
              <div>
                <strong>Step 2: Launch &amp; Manage on Local Docker Desktop</strong>
                <div className="muted" style={{ fontSize: 13 }}>
                  Leave ports blank to automatically assign conflict-free host ports (avoiding
                  ports 3000, 8000, 3307, and any running containers).
                </div>
              </div>

              <div className="row" style={{ gap: 8 }}>
                <div style={{ flex: 1 }}>
                  <label htmlFor="docker-app-port">Host APP_PORT (optional)</label>
                  <input
                    id="docker-app-port"
                    value={appPortInput}
                    onChange={(e) => setAppPortInput(e.target.value)}
                    placeholder="Auto (e.g. 8081+)"
                    disabled={busyAction !== null}
                  />
                </div>
                <div style={{ flex: 1 }}>
                  <label htmlFor="docker-db-port">Host DB_PORT (optional)</label>
                  <input
                    id="docker-db-port"
                    value={dbPortInput}
                    onChange={(e) => setDbPortInput(e.target.value)}
                    placeholder="Auto (e.g. 3308+)"
                    disabled={busyAction !== null}
                  />
                </div>
              </div>

              <div className="row" style={{ gap: 14, flexWrap: "wrap", alignItems: "center" }}>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}>
                  <input
                    type="checkbox"
                    checked={rebuild}
                    onChange={(e) => setRebuild(e.target.checked)}
                  />
                  Rebuild images (<code>--build</code>)
                </label>
                <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}>
                  <input
                    type="checkbox"
                    checked={removeVolumes}
                    onChange={(e) => setRemoveVolumes(e.target.checked)}
                  />
                  Remove DB volumes on stop
                </label>
              </div>

              <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="approve"
                  onClick={() => void handleLaunch()}
                  disabled={busyAction !== null || !detail.has_compose || !detail.docker_available}
                >
                  {busyAction === "up" ? "Building & Starting..." : "Launch on Docker Desktop"}
                </button>
                <button
                  type="button"
                  className="danger"
                  onClick={() => void handleStop()}
                  disabled={busyAction !== null || !detail.docker_available}
                >
                  {busyAction === "down" ? "Stopping..." : "Stop Containers"}
                </button>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => void handleRefreshLogs()}
                  disabled={busyAction !== null}
                >
                  {busyAction === "logs" ? "Loading..." : "Refresh Status & Logs"}
                </button>
              </div>
            </div>

            <div>
              <h3>Running Services ({detail.services.length})</h3>
              {detail.services.length === 0 ? (
                <div className="muted">No containers created for this project yet.</div>
              ) : (
                <div className="stack" style={{ gap: 6 }}>
                  {detail.services.map((svc, idx) => (
                    <div
                      key={idx}
                      className="gate-banner row"
                      style={{ justifyContent: "space-between", alignItems: "center" }}
                    >
                      <div>
                        <strong>{svc.service || svc.name}</strong>{" "}
                        <span className="muted" style={{ fontSize: 12 }}>
                          ({svc.state} · {svc.status})
                        </span>
                        {svc.ports.length > 0 && (
                          <div className="muted" style={{ fontSize: 12 }}>
                            Ports: {svc.ports.join(", ")}
                          </div>
                        )}
                      </div>
                      <div className="row" style={{ gap: 6 }}>
                        {svc.urls.map((u) => (
                          <a
                            key={u}
                            className="btn-link approve"
                            href={u}
                            target="_blank"
                            rel="noreferrer"
                          >
                            {u}
                          </a>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {(lastActionOutput || logs) && (
              <div>
                <h3>Container Logs &amp; Build Output</h3>
                <pre
                  style={{
                    maxHeight: 380,
                    overflow: "auto",
                    padding: 12,
                    borderRadius: 8,
                    background: "#0b1120",
                    fontSize: 12,
                  }}
                >
                  {logs || lastActionOutput}
                </pre>
              </div>
            )}
          </>
        )}
      </section>
    </main>
  );
}
