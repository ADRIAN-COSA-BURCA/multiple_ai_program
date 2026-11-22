"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ArtifactContent,
  RunDetail,
  RunMode,
  RunSummary,
  createRun,
  gateNameForMode,
  getArtifactContent,
  getRun,
  listRuns,
  resumeRun,
  startRun,
  submitGateDecision,
} from "@/lib/api";

export default function DashboardPage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [selectedArtifact, setSelectedArtifact] = useState<ArtifactContent | null>(null);

  // Create form state
  const [projectName, setProjectName] = useState("todo-api");
  const [mode, setMode] = useState<RunMode>("build_new");
  const [sourcePath, setSourcePath] = useState("");
  const [prompt, setPrompt] = useState("");

  // Gate review state
  const [gateComment, setGateComment] = useState("");

  // UI feedback
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const refreshRuns = useCallback(async () => {
    try {
      const data = await listRuns();
      setRuns(data);
      setSelectedId((prev) => prev ?? (data[0]?.id || null));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load runs");
    }
  }, []);

  const refreshDetail = useCallback(async (runId: string) => {
    try {
      const data = await getRun(runId);
      setDetail(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load run details");
    }
  }, []);

  useEffect(() => {
    void refreshRuns();
  }, [refreshRuns]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      setSelectedArtifact(null);
      return;
    }
    setSelectedArtifact(null);
    void refreshDetail(selectedId);
  }, [selectedId, refreshDetail]);

  // Poll automatically while a run is actively executing.
  useEffect(() => {
    if (!selectedId || detail?.status !== "running") return;
    const timer = setInterval(() => {
      void refreshDetail(selectedId);
      void refreshRuns();
    }, 2500);
    return () => clearInterval(timer);
  }, [selectedId, detail?.status, refreshDetail, refreshRuns]);

  async function handleCreateAndStart(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const created = await createRun({
        project_name: projectName.trim(),
        prompt: prompt.trim(),
        mode,
        source_path: mode === "ingest_existing" ? sourcePath.trim() : null,
      });
      await startRun(created.id);
      setPrompt("");
      setSelectedId(created.id);
      await refreshRuns();
      await refreshDetail(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start run");
    } finally {
      setBusy(false);
    }
  }

  async function handleStartOrResume(action: "start" | "resume") {
    if (!detail) return;
    setError(null);
    setBusy(true);
    try {
      if (action === "start") await startRun(detail.id);
      else await resumeRun(detail.id);
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not ${action} run`);
    } finally {
      setBusy(false);
    }
  }

  async function handleGate(decision: "approved" | "rejected") {
    if (!detail) return;
    setError(null);
    setBusy(true);
    try {
      const gateName = gateNameForMode(detail.mode);
      await submitGateDecision(detail.id, {
        gate_name: gateName,
        decision,
        comment: gateComment.trim() || null,
        decided_by: "web-ui",
      });
      await resumeRun(detail.id);
      setGateComment("");
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit gate decision");
    } finally {
      setBusy(false);
    }
  }

  async function handleSelectArtifact(artifactId: string) {
    if (!detail) return;
    setError(null);
    setCopied(false);
    try {
      const content = await getArtifactContent(detail.id, artifactId);
      setSelectedArtifact(content);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not read artifact");
    }
  }

  async function handleCopy() {
    if (!selectedArtifact) return;
    await navigator.clipboard.writeText(selectedArtifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <>
      <header className="topbar">
        <div>
          <h1>Personal AI Software Factory</h1>
          <div className="subtitle">Multi-agent pipeline dashboard</div>
        </div>
        <button
          className="secondary"
          onClick={() => {
            void refreshRuns();
            if (selectedId) void refreshDetail(selectedId);
          }}
        >
          Refresh
        </button>
      </header>

      <main className="layout">
        <aside className="stack">
          <section className="card">
            <h2>New Run</h2>
            <form className="stack" onSubmit={handleCreateAndStart}>
              <div>
                <label htmlFor="project">Project slug</label>
                <input
                  id="project"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="todo-api"
                  required
                />
              </div>

              <div>
                <label htmlFor="mode">Mode</label>
                <select
                  id="mode"
                  value={mode}
                  onChange={(e) => setMode(e.target.value as RunMode)}
                >
                  <option value="build_new">Build from scratch</option>
                  <option value="ingest_existing">Ingest existing repository</option>
                </select>
              </div>

              {mode === "ingest_existing" && (
                <div>
                  <label htmlFor="source">Source path (container path or Git URL)</label>
                  <input
                    id="source"
                    value={sourcePath}
                    onChange={(e) => setSourcePath(e.target.value)}
                    placeholder="/app/workspaces/<run_id> or https://github.com/..."
                    required
                  />
                </div>
              )}

              <div>
                <label htmlFor="prompt">
                  {mode === "ingest_existing" ? "Improvement / audit goal" : "Application prompt"}
                </label>
                <textarea
                  id="prompt"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe what to build or analyze..."
                  required
                />
              </div>

              <button type="submit" disabled={busy}>
                {busy ? "Working..." : "Create & Start Run"}
              </button>
            </form>
          </section>

          <section className="card">
            <h2>Runs ({runs.length})</h2>
            <div className="stack" style={{ gap: 8 }}>
              {runs.length === 0 && <div className="muted">No runs yet.</div>}
              {runs.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  className={`run-item ${selectedId === r.id ? "active" : ""}`}
                  onClick={() => setSelectedId(r.id)}
                >
                  <div className="space-between">
                    <strong>{r.project_name}</strong>
                    <span className={`badge ${r.status}`}>{r.status}</span>
                  </div>
                  <div className="meta">
                    {r.mode} · {r.prompt_tokens + r.completion_tokens} tok · ${r.estimated_cost_usd}
                  </div>
                </button>
              ))}
            </div>
          </section>
        </aside>

        <section className="stack">
          {error && <div className="error-box">{error}</div>}

          {!detail ? (
            <div className="card">
              <div className="muted">Select a run on the left or create a new one.</div>
            </div>
          ) : (
            <>
              <div className="card stack">
                <div className="space-between">
                  <div>
                    <div className="row">
                      <h2 style={{ margin: 0 }}>{detail.project_name}</h2>
                      <span className={`badge ${detail.status}`}>{detail.status}</span>
                      <span className="muted">{detail.mode}</span>
                    </div>
                    <div className="muted" style={{ marginTop: 4 }}>
                      ID: {detail.id}
                    </div>
                  </div>
                  <div className="row">
                    {detail.status === "pending" && (
                      <button onClick={() => handleStartOrResume("start")} disabled={busy}>
                        Start
                      </button>
                    )}
                    {detail.status === "failed" && (
                      <button onClick={() => handleStartOrResume("resume")} disabled={busy}>
                        Retry Failed Step
                      </button>
                    )}
                  </div>
                </div>

                <div className="muted">
                  <strong>Prompt:</strong> {detail.prompt}
                </div>
                {detail.source_path && (
                  <div className="muted">
                    <strong>Source:</strong> {detail.source_path}
                  </div>
                )}
                <div className="muted">
                  <strong>Tokens:</strong> {detail.prompt_tokens} in / {detail.completion_tokens}{" "}
                  out · <strong>Estimated cost:</strong> ${detail.estimated_cost_usd}
                </div>

                {detail.status === "awaiting_approval" && (
                  <div className="gate-banner stack">
                    <div>
                      <strong>Human Gate: {gateNameForMode(detail.mode)}</strong>
                      <div className="muted">
                        Review the generated documents below, then approve to continue or reject to
                        cancel the run.
                      </div>
                    </div>
                    <div>
                      <label htmlFor="comment">Reviewer comment (optional)</label>
                      <input
                        id="comment"
                        value={gateComment}
                        onChange={(e) => setGateComment(e.target.value)}
                        placeholder="Looks good / reason for rejection..."
                      />
                    </div>
                    <div className="row">
                      <button
                        className="approve"
                        onClick={() => handleGate("approved")}
                        disabled={busy}
                      >
                        Approve &amp; Resume
                      </button>
                      <button
                        className="reject"
                        onClick={() => handleGate("rejected")}
                        disabled={busy}
                      >
                        Reject &amp; Cancel
                      </button>
                    </div>
                  </div>
                )}
              </div>

              <div className="card">
                <h2>Tasks ({detail.tasks.length})</h2>
                <div className="stack" style={{ gap: 8 }}>
                  {detail.tasks.length === 0 && <div className="muted">No tasks yet.</div>}
                  {detail.tasks.map((t) => (
                    <div key={t.id} className="task-row">
                      <div className="space-between">
                        <strong>
                          {t.sequence + 1}. {t.title}
                        </strong>
                        <span className={`badge ${t.status}`}>{t.status}</span>
                      </div>
                      <div className="muted" style={{ marginTop: 4 }}>
                        Role: {t.agent_role} · Tokens: {t.prompt_tokens + t.completion_tokens} · $
                        {t.estimated_cost_usd}
                      </div>
                      {t.result_summary && (
                        <div style={{ fontSize: 13, marginTop: 6 }}>{t.result_summary}</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              <div className="card">
                <h2>Artifacts ({detail.artifacts.length})</h2>
                {detail.artifacts.length === 0 ? (
                  <div className="muted">No artifacts generated yet.</div>
                ) : (
                  <div className="artifacts-grid">
                    <div className="stack" style={{ gap: 6 }}>
                      {detail.artifacts.map((a) => (
                        <button
                          key={a.id}
                          type="button"
                          className={`artifact-btn ${selectedArtifact?.id === a.id ? "active" : ""}`}
                          onClick={() => handleSelectArtifact(a.id)}
                        >
                          <div>{a.path}</div>
                          <div className="muted">
                            v{a.version} · {a.size_bytes} B
                          </div>
                        </button>
                      ))}
                    </div>

                    <div>
                      {!selectedArtifact ? (
                        <div className="muted">Click an artifact to inspect its contents.</div>
                      ) : (
                        <div className="stack" style={{ gap: 8 }}>
                          <div className="space-between">
                            <h3>
                              {selectedArtifact.path} (v{selectedArtifact.version})
                            </h3>
                            <button className="secondary" onClick={handleCopy}>
                              {copied ? "Copied" : "Copy"}
                            </button>
                          </div>
                          <pre className="code-viewer">{selectedArtifact.content}</pre>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </main>
    </>
  );
}
