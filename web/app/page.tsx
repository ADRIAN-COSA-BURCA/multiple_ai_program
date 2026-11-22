"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { MarkdownView } from "@/components/MarkdownView";
import {
  API_BASE,
  ArtifactContent,
  DiffFileItem,
  HealthStatus,
  LlmProviderOption,
  RunDetail,
  RunDiff,
  RunMode,
  RunSummary,
  applyApprovedFixes,
  createRun,
  deleteRun,
  downloadWorkspaceUrl,
  gateNameForMode,
  getArtifactContent,
  getHealth,
  getRun,
  getRunDiff,
  listRuns,
  resumeRun,
  startRun,
  submitGateDecision,
} from "@/lib/api";

type RunFilter = "all" | "build_new" | "ingest_existing" | "awaiting_approval" | "failed";
type DetailTab = "artifacts" | "git_diff";

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [filter, setFilter] = useState<RunFilter>("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [activeTab, setActiveTab] = useState<DetailTab>("artifacts");
  const [selectedArtifact, setSelectedArtifact] = useState<ArtifactContent | null>(null);
  const [mdViewMode, setMdViewMode] = useState<"preview" | "raw">("preview");

  // Git Diff tab state
  const [diffData, setDiffData] = useState<RunDiff | null>(null);
  const [diffLoading, setDiffLoading] = useState(false);
  const [diffError, setDiffError] = useState<string | null>(null);
  const [selectedDiffPath, setSelectedDiffPath] = useState<string | null>(null);
  const [patchCopied, setPatchCopied] = useState(false);

  // Create form state
  const [projectName, setProjectName] = useState("todo-api");
  const [mode, setMode] = useState<RunMode>("build_new");
  const [provider, setProvider] = useState<LlmProviderOption>("");
  const [sourcePath, setSourcePath] = useState("");
  const [prompt, setPrompt] = useState("");

  // Gate review state
  const [gateComment, setGateComment] = useState("");

  // UI feedback
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await getHealth());
    } catch {
      setHealth({ status: "degraded", db: "error" });
    }
  }, []);

  const refreshRuns = useCallback(async () => {
    try {
      const data = await listRuns();
      setRuns(data);
      setSelectedId((prev) => (prev && data.some((r) => r.id === prev) ? prev : data[0]?.id || null));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load runs");
    }
  }, []);

  const refreshDiff = useCallback(async (runId: string) => {
    setDiffLoading(true);
    setDiffError(null);
    try {
      const d = await getRunDiff(runId);
      setDiffData(d);
      setSelectedDiffPath((prev) =>
        prev && d.files.some((f) => f.path === prev) ? prev : d.files[0]?.path || null
      );
    } catch (err) {
      setDiffError(err instanceof Error ? err.message : "Failed to load Git diff");
    } finally {
      setDiffLoading(false);
    }
  }, []);

  const refreshDetail = useCallback(
    async (runId: string) => {
      try {
        const data = await getRun(runId);
        setDetail(data);
        if (data.mode === "ingest_existing") {
          void refreshDiff(runId);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load run details");
      }
    },
    [refreshDiff]
  );

  useEffect(() => {
    void refreshHealth();
    void refreshRuns();
  }, [refreshHealth, refreshRuns]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      setSelectedArtifact(null);
      setDiffData(null);
      return;
    }
    setSelectedArtifact(null);
    setDiffData(null);
    setSelectedDiffPath(null);
    void refreshDetail(selectedId);
  }, [selectedId, refreshDetail]);

  // Auto-open the first artifact when switching to a run that has artifacts.
  useEffect(() => {
    if (!detail || detail.artifacts.length === 0) return;
    if (selectedArtifact && selectedArtifact.run_id === detail.id) return;
    const first = detail.artifacts[0];
    void getArtifactContent(detail.id, first.id)
      .then((content) => setSelectedArtifact(content))
      .catch(() => {
        // leave blank if file was removed on disk
      });
  }, [detail, selectedArtifact]);

  // Poll automatically while a run is actively executing.
  useEffect(() => {
    if (!selectedId || detail?.status !== "running") return;
    const timer = setInterval(() => {
      void refreshDetail(selectedId);
      void refreshRuns();
    }, 2500);
    return () => clearInterval(timer);
  }, [selectedId, detail?.status, refreshDetail, refreshRuns]);

  // Load diff whenever switching to the Git Diff tab.
  useEffect(() => {
    if (activeTab === "git_diff" && detail) {
      void refreshDiff(detail.id);
    }
  }, [activeTab, detail?.id, refreshDiff]);

  const filteredRuns = useMemo(() => {
    if (filter === "all") return runs;
    if (filter === "build_new" || filter === "ingest_existing") {
      return runs.filter((r) => r.mode === filter);
    }
    return runs.filter((r) => r.status === filter);
  }, [runs, filter]);

  const canApplyFixes = useMemo(() => {
    if (!detail || detail.mode !== "ingest_existing") return false;
    if (detail.status !== "completed" && detail.status !== "failed") return false;
    const hasTasksDoc = detail.artifacts.some((a) => a.name === "tasks");
    const gapDecisions = detail.gate_decisions.filter((g) => g.gate_name === "gap_review");
    const latestGap = gapDecisions[gapDecisions.length - 1];
    return hasTasksDoc && latestGap?.decision === "approved";
  }, [detail]);

  const selectedDiffFile: DiffFileItem | null = useMemo(() => {
    if (!diffData || diffData.files.length === 0) return null;
    return (
      diffData.files.find((f) => f.path === selectedDiffPath) || diffData.files[0] || null
    );
  }, [diffData, selectedDiffPath]);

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
      await startRun(created.id, provider);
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
      if (action === "start") await startRun(detail.id, provider);
      else await resumeRun(detail.id, provider);
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not ${action} run`);
    } finally {
      setBusy(false);
    }
  }

  async function handleApplyFixes() {
    if (!detail) return;
    setError(null);
    setBusy(true);
    try {
      await applyApprovedFixes(detail.id, provider);
      setActiveTab("git_diff");
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply approved fixes");
    } finally {
      setBusy(false);
    }
  }

  async function handleGate(decision: "approved" | "rejected" | "changes_requested") {
    if (!detail) return;
    if (decision === "changes_requested" && !gateComment.trim()) {
      setError("Please enter a reviewer comment describing the changes you want.");
      return;
    }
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
      await resumeRun(detail.id, provider);
      setGateComment("");
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit gate decision");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteRun() {
    if (!detail) return;
    const confirmed = window.confirm(
      `Delete run "${detail.project_name}" (${detail.id.slice(0, 8)}) and its workspace files?`
    );
    if (!confirmed) return;
    setError(null);
    setBusy(true);
    try {
      await deleteRun(detail.id);
      setDetail(null);
      setSelectedArtifact(null);
      setDiffData(null);
      setSelectedId(null);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete run");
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

  async function handleViewTestReport() {
    if (!detail) return;
    const reportArt =
      (diffData?.test_report_artifact_id &&
        detail.artifacts.find((a) => a.id === diffData.test_report_artifact_id)) ||
      [...detail.artifacts].reverse().find((a) => a.name === "test_report");
    if (!reportArt) return;
    setActiveTab("artifacts");
    await handleSelectArtifact(reportArt.id);
  }

  async function handleCopy() {
    if (!selectedArtifact) return;
    await navigator.clipboard.writeText(selectedArtifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  async function handleCopyPatch() {
    if (!diffData?.patch) return;
    await navigator.clipboard.writeText(diffData.patch);
    setPatchCopied(true);
    setTimeout(() => setPatchCopied(false), 1500);
  }

  function handleDownloadPatch() {
    if (!diffData?.patch || !detail) return;
    const blob = new Blob([diffData.patch], { type: "text/x-diff;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${detail.project_name}-${detail.id.slice(0, 8)}.patch`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function formatSuiteVerdict(
    v: RunDiff["baseline_test"] | RunDiff["final_test"],
    fallbackLabel: string
  ): string {
    if (!v) return fallbackLabel;
    if (v.verdict === "not_run" || v.skipped) {
      return `NOT RUN (${v.not_run_reason || "unavailable"})`;
    }
    if (v.passed_count > 0 || v.failed_count > 0) {
      return `${v.passed_count} passed · ${v.failed_count} failed`;
    }
    return v.passed ? "PASSED" : `FAILED (exit ${v.exit_code})`;
  }

  const isMarkdown = selectedArtifact?.path.toLowerCase().endsWith(".md") ?? false;

  return (
    <>
      <header className="topbar">
        <div>
          <h1>Personal AI Software Factory</h1>
          <div className="subtitle">Multi-agent pipeline dashboard</div>
        </div>
        <div className="row">
          <div className="health-pill" title="FastAPI & MySQL live status">
            <span
              className={`health-dot ${health?.status === "ok" && health?.db === "ok" ? "ok" : "error"}`}
            />
            {health ? `API ${health.status.toUpperCase()} · DB ${health.db.toUpperCase()}` : "Checking..."}
          </div>
          <a className="btn-link secondary" href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">
            API Docs
          </a>
          <button
            className="secondary"
            onClick={() => {
              void refreshHealth();
              void refreshRuns();
              if (selectedId) void refreshDetail(selectedId);
            }}
          >
            Refresh
          </button>
        </div>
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

              <div>
                <label htmlFor="provider">LLM provider</label>
                <select
                  id="provider"
                  value={provider}
                  onChange={(e) => setProvider(e.target.value as LlmProviderOption)}
                >
                  <option value="">Default (.env)</option>
                  <option value="gemini">Live Gemini</option>
                  <option value="fake">Offline Demo (free)</option>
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

          <section className="card stack" style={{ gap: 10 }}>
            <div className="space-between">
              <h2 style={{ margin: 0 }}>Runs ({filteredRuns.length})</h2>
            </div>
            <div className="row">
              {(
                [
                  ["all", "All"],
                  ["build_new", "Build"],
                  ["ingest_existing", "Ingest"],
                  ["awaiting_approval", "Gate"],
                  ["failed", "Failed"],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  className={`chip ${filter === key ? "active" : ""}`}
                  onClick={() => setFilter(key)}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="stack" style={{ gap: 8 }}>
              {filteredRuns.length === 0 && <div className="muted">No matching runs.</div>}
              {filteredRuns.map((r) => (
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
                    {canApplyFixes && (
                      <button
                        className="approve"
                        onClick={handleApplyFixes}
                        disabled={busy}
                        title="Create disposable working copy, run baseline pytest, apply approved plan, and verify"
                      >
                        Apply Approved Fix Plan
                      </button>
                    )}
                    {detail.status === "failed" && (
                      <button onClick={() => handleStartOrResume("resume")} disabled={busy}>
                        Retry Failed Step
                      </button>
                    )}
                    {detail.artifacts.length > 0 && (
                      <a
                        className="btn-link secondary"
                        href={downloadWorkspaceUrl(detail.id)}
                        download
                      >
                        Download .zip
                      </a>
                    )}
                    {detail.status !== "running" && (
                      <button className="danger" onClick={handleDeleteRun} disabled={busy}>
                        Delete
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
                        className="rework"
                        onClick={() => handleGate("changes_requested")}
                        disabled={busy}
                      >
                        Request Changes &amp; Rework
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

              {detail.gate_decisions.length > 0 && (
                <div className="card">
                  <h2>Gate History ({detail.gate_decisions.length})</h2>
                  <div className="stack" style={{ gap: 8 }}>
                    {detail.gate_decisions.map((g) => (
                      <div key={g.id} className="task-row">
                        <div className="space-between">
                          <strong>{g.gate_name}</strong>
                          <span className={`badge ${g.decision}`}>{g.decision}</span>
                        </div>
                        <div className="muted" style={{ marginTop: 4 }}>
                          By: {g.decided_by} · {new Date(g.created_at).toLocaleString()}
                        </div>
                        {g.comment && <div style={{ fontSize: 13, marginTop: 6 }}>{g.comment}</div>}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="card">
                <div className="tab-bar">
                  <button
                    type="button"
                    className={`tab-btn ${activeTab === "artifacts" ? "active" : ""}`}
                    onClick={() => setActiveTab("artifacts")}
                  >
                    Artifacts ({detail.artifacts.length})
                  </button>
                  <button
                    type="button"
                    className={`tab-btn ${activeTab === "git_diff" ? "active" : ""}`}
                    onClick={() => setActiveTab("git_diff")}
                  >
                    Git Diff
                    {diffData && diffData.files.length > 0 ? ` (${diffData.files.length})` : ""}
                  </button>
                </div>

                {activeTab === "artifacts" ? (
                  detail.artifacts.length === 0 ? (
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
                          <div className="muted">Loading artifact...</div>
                        ) : (
                          <div className="stack" style={{ gap: 8 }}>
                            <div className="space-between">
                              <h3 style={{ margin: 0 }}>
                                {selectedArtifact.path} (v{selectedArtifact.version})
                              </h3>
                              <div className="row">
                                {isMarkdown && (
                                  <button
                                    className="secondary"
                                    onClick={() =>
                                      setMdViewMode((m) => (m === "preview" ? "raw" : "preview"))
                                    }
                                  >
                                    {mdViewMode === "preview" ? "Raw" : "Preview"}
                                  </button>
                                )}
                                <button className="secondary" onClick={handleCopy}>
                                  {copied ? "Copied" : "Copy"}
                                </button>
                              </div>
                            </div>
                            {isMarkdown && mdViewMode === "preview" ? (
                              <MarkdownView content={selectedArtifact.content} />
                            ) : (
                              <pre className="code-viewer">{selectedArtifact.content}</pre>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  )
                ) : (
                  <div className="stack" style={{ gap: 14 }}>
                    {diffLoading && !diffData ? (
                      <div className="muted">Loading Git diff and verification status...</div>
                    ) : diffError ? (
                      <div className="error-box">{diffError}</div>
                    ) : !diffData || !diffData.has_working_copy ? (
                      <div className="verification-box stack" style={{ gap: 10 }}>
                        <div className="space-between">
                          <strong>No patch yet</strong>
                          <span className="badge not_applied">AUDIT ONLY</span>
                        </div>
                        <div className="muted">
                          Approve a fix plan to create a working copy. Audit-only ingestion leaves
                          the imported repository untouched until you explicitly apply an approved
                          fix plan.
                        </div>
                        {diffData?.error && <div className="error-box">{diffData.error}</div>}
                        {canApplyFixes && (
                          <div>
                            <button
                              className="approve"
                              onClick={handleApplyFixes}
                              disabled={busy}
                            >
                              Apply Approved Fix Plan
                            </button>
                          </div>
                        )}
                      </div>
                    ) : (
                      <>
                        <div className="space-between">
                          <div>
                            <div className="row">
                              <strong>{detail.project_name}</strong>
                              <span className={`badge ${diffData.verification_status}`}>
                                {diffData.verification_status === "passed"
                                  ? "READY FOR REVIEW · PASSED"
                                  : diffData.verification_status === "not_run"
                                  ? "NOT RUN"
                                  : "VERIFICATION FAILED"}
                              </span>
                            </div>
                            <div className="muted" style={{ marginTop: 4 }}>
                              {diffData.original_unchanged
                                ? "Original repository unchanged"
                                : "Warning: source digest changed"}{" "}
                              · Comparing baseline (
                              <code>{diffData.baseline_commit || "base"}</code>) → working copy (
                              <code>{diffData.working_commit || "HEAD"}</code>)
                            </div>
                          </div>
                          <div className="row">
                            <button
                              type="button"
                              className="secondary"
                              onClick={handleCopyPatch}
                              disabled={!diffData.patch}
                            >
                              {patchCopied ? "Copied patch" : "Copy patch"}
                            </button>
                            <button
                              type="button"
                              className="secondary"
                              onClick={handleDownloadPatch}
                              disabled={!diffData.patch}
                            >
                              Download patch
                            </button>
                          </div>
                        </div>

                        <div className="verification-box stack" style={{ gap: 8 }}>
                          <div className="space-between">
                            <strong style={{ fontSize: 12, letterSpacing: "0.04em" }}>
                              VERIFICATION
                            </strong>
                            {(diffData.test_report_artifact_id ||
                              detail.artifacts.some((a) => a.name === "test_report")) && (
                              <button
                                type="button"
                                className="secondary"
                                onClick={() => void handleViewTestReport()}
                              >
                                View test report
                              </button>
                            )}
                          </div>
                          <div className="verification-grid">
                            <div>
                              <span className="muted">Baseline: </span>
                              <strong>
                                {formatSuiteVerdict(diffData.baseline_test, "Not recorded")}
                              </strong>
                            </div>
                            <div>
                              <span className="muted">After fix: </span>
                              <strong>
                                {formatSuiteVerdict(diffData.final_test, "Not recorded")}
                              </strong>
                            </div>
                            <div>
                              <span className="muted">Repair attempts: </span>
                              <strong>
                                {diffData.repair_attempts} / {diffData.max_repair_attempts}
                              </strong>
                            </div>
                          </div>
                          {diffData.final_test?.not_run_reason && (
                            <div className="muted">
                              <strong>Reason:</strong> {diffData.final_test.not_run_reason}
                            </div>
                          )}
                          {diffData.error && <div className="error-box">{diffData.error}</div>}
                        </div>

                        {diffData.truncated && (
                          <div className="gate-banner">
                            Large patch output was truncated to fit dashboard response bounds.
                          </div>
                        )}

                        {diffData.files.length === 0 ? (
                          <div className="verification-box muted">
                            No changes detected between the recorded Git baseline and the working
                            copy.
                          </div>
                        ) : (
                          <div className="diff-grid">
                            <div className="stack" style={{ gap: 8 }}>
                              <div className="muted" style={{ fontWeight: 600 }}>
                                CHANGED FILES ({diffData.files.length})
                              </div>
                              {diffData.files.map((file) => (
                                <button
                                  key={file.path}
                                  type="button"
                                  className={`artifact-btn ${
                                    selectedDiffFile?.path === file.path ? "active" : ""
                                  }`}
                                  onClick={() => setSelectedDiffPath(file.path)}
                                >
                                  <div className="space-between">
                                    <span>
                                      {file.path}
                                      {file.is_test && (
                                        <span className="badge test-flag">TEST FILE</span>
                                      )}
                                    </span>
                                    <span>
                                      <span style={{ color: "#86efac" }}>+{file.additions}</span>{" "}
                                      <span style={{ color: "#fca5a5" }}>−{file.deletions}</span>
                                    </span>
                                  </div>
                                  <div className="muted" style={{ textTransform: "capitalize" }}>
                                    {file.status}
                                  </div>
                                </button>
                              ))}
                              <div className="muted" style={{ marginTop: 4 }}>
                                {diffData.files.length} file(s) changed (+
                                {diffData.total_additions} −{diffData.total_deletions}) ·{" "}
                                {diffData.any_test_files_changed ? (
                                  <strong style={{ color: "#fcd34d" }}>
                                    Test files modified — review carefully
                                  </strong>
                                ) : (
                                  "No test files changed"
                                )}
                              </div>
                            </div>

                            <div>
                              {selectedDiffFile && (
                                <div className="stack" style={{ gap: 8 }}>
                                  <div className="space-between">
                                    <h3 style={{ margin: 0 }}>
                                      {selectedDiffFile.path}
                                      {selectedDiffFile.is_test && (
                                        <span className="badge test-flag">TEST FILE</span>
                                      )}
                                    </h3>
                                    <div className="muted">
                                      <span style={{ color: "#86efac" }}>
                                        +{selectedDiffFile.additions}
                                      </span>{" "}
                                      <span style={{ color: "#fca5a5" }}>
                                        −{selectedDiffFile.deletions}
                                      </span>
                                    </div>
                                  </div>

                                  <div className="diff-viewer">
                                    {selectedDiffFile.hunks.map((hunk, hIdx) => (
                                      <div key={`${selectedDiffFile.path}-hunk-${hIdx}`}>
                                        <div className="diff-hunk-header">{hunk.header}</div>
                                        <table className="diff-table">
                                          <tbody>
                                            {hunk.lines.map((ln, lIdx) => (
                                              <tr
                                                key={`${hIdx}-${lIdx}`}
                                                className={
                                                  ln.line_type === "add"
                                                    ? "diff-line-add"
                                                    : ln.line_type === "del"
                                                    ? "diff-line-del"
                                                    : ""
                                                }
                                              >
                                                <td className="diff-lineno">
                                                  {ln.old_lineno ?? ""}
                                                </td>
                                                <td className="diff-lineno">
                                                  {ln.new_lineno ?? ""}
                                                </td>
                                                <td className="diff-marker">
                                                  {ln.marker === "-" ? "−" : ln.marker}
                                                </td>
                                                <td className="diff-code">{ln.content}</td>
                                              </tr>
                                            ))}
                                          </tbody>
                                        </table>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        )}
                      </>
                    )}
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
