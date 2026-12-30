"use client";

import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import Link from "next/link";
import CodeInspectorPanel from "@/components/CodeInspectorPanel";
import DockerDesktopPanel from "@/components/DockerDesktopPanel";
import ThemePicker from "@/components/ThemePicker";
import { VaultPanel } from "@/components/VaultPanel";
import { DatabaseStudio } from "@/components/database/DatabaseStudio";
import { FullStackStudio } from "@/components/fullstack/FullStackStudio";
import { ProjectStudio } from "@/components/studio/ProjectStudio";
import { GitHubPushModal } from "@/components/runs/GitHubPushModal";
import { IngestIntakeForm } from "@/components/runs/IngestIntakeForm";
import { PreflightAnalysisPanel } from "@/components/runs/PreflightAnalysisPanel";
import { PromptIntakeField, type PromptFileMeta } from "@/components/runs/PromptIntakeField";
import { RunInspector, type DetailTab } from "@/components/runs/RunInspector";
import { RunList } from "@/components/runs/RunList";
import { useLlmSettings } from "@/lib/llm-context";
import { createInitialStudioState, studioReducer } from "@/lib/studio-reducer";
import {
  API_BASE,
  type HealthStatus,
  type LlmProviderOption,
  type PreviewStatus,
  type PromptAnalysis,
  type RunDetail,
  type RunMode,
  type RunSummary,
  type ThemeConfig,
  analyzePrompt,
  createRun,
  getHealth,
  getPreviewStatus,
  getRun,
  listRuns,
  startRun,
} from "@/lib/api";

type AppView = "factory" | "fullstack" | "database" | "inspector" | "docker" | "vault";

export function MasterDashboard() {
  const {
    provider,
    setProvider,
    apiKey,
    setApiKey,
    llmModel,
    setLlmModel,
    ollamaUrl,
    setOllamaUrl,
    rememberKeyInSession: rememberInSession,
    setRememberKeyInSession: setRememberInSession,
    llmOverrides,
  } = useLlmSettings();

  const [appView, setAppView] = useState<AppView>("factory");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [activeTab, setActiveTab] = useState<DetailTab>("artifacts");
  const [previewStatus, setPreviewStatus] = useState<PreviewStatus | null>(null);

  // Create form state
  const [projectName, setProjectName] = useState("todo-api");
  const [targetDir, setTargetDir] = useState("");
  const [themeConfig, setThemeConfig] = useState<ThemeConfig>({ preset: "auto" });
  const [studioState, studioDispatch] = useReducer(studioReducer, undefined, () =>
    createInitialStudioState("custom")
  );
  const studioHydratedRef = useRef(false);
  const [mode, setMode] = useState<RunMode>("build_new");

  useEffect(() => {
    try {
      const saved = localStorage.getItem("factory_studio_draft_v2");
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && parsed.schema_version === 1) {
          studioDispatch({ type: "LOAD_SAVED", config: parsed });
        }
      }
    } catch {
      // ignore corrupted localStorage draft
    } finally {
      studioHydratedRef.current = true;
    }
  }, []);

  useEffect(() => {
    if (!studioHydratedRef.current) return;
    try {
      localStorage.setItem("factory_studio_draft_v2", JSON.stringify(studioState.config));
    } catch {
      // ignore storage quota errors
    }
  }, [studioState.config]);

  const [sourcePath, setSourcePath] = useState("");
  const [prompt, setPrompt] = useState("");
  const [promptFileMeta, setPromptFileMeta] = useState<PromptFileMeta | null>(null);
  const [analysis, setAnalysis] = useState<PromptAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);

  // UI feedback & modals
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showGitHubModal, setShowGitHubModal] = useState(false);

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
      setSelectedId((prev) =>
        prev && data.some((r) => r.id === prev) ? prev : data[0]?.id || null
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load runs");
    }
  }, []);

  const refreshDetail = useCallback(async (runId: string) => {
    try {
      const data = await getRun(runId);
      setDetail(data);
      try {
        const pStatus = await getPreviewStatus(runId);
        setPreviewStatus(pStatus);
      } catch {
        setPreviewStatus(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load run details");
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    void refreshRuns();
  }, [refreshHealth, refreshRuns]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    void refreshDetail(selectedId);
  }, [selectedId, refreshDetail]);

  // Poll automatically while a run is actively executing.
  useEffect(() => {
    if (!selectedId || detail?.status !== "running") return;
    const timer = setInterval(() => {
      void refreshDetail(selectedId);
      void refreshRuns();
    }, 2000);
    return () => clearInterval(timer);
  }, [selectedId, detail?.status, refreshDetail, refreshRuns]);

  async function handleAnalyze(useAnswers = false) {
    if (!prompt.trim()) {
      setError("Please enter a prompt describing what you want to build or fix.");
      return;
    }
    if (mode === "ingest_existing" && !sourcePath.trim()) {
      setError("Please select or enter a source folder / Git URL first.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    // Switch right workspace into full-width Project Studio so analysis & questions are spacious
    setSelectedId(null);
    setDetail(null);
    try {
      const res = await analyzePrompt(
        {
          project_name: projectName.trim() || "my-project",
          prompt: prompt.trim(),
          mode,
          source_path: mode === "ingest_existing" ? sourcePath.trim() : null,
          answers: useAnswers ? answers : {},
          studio_config: mode === "build_new" ? studioState.config : null,
        },
        provider,
        llmOverrides
      );
      setAnalysis(res);
      if (res.studio) {
        studioDispatch({ type: "APPLY_ANALYSIS", studio: res.studio });
      }
      if (!useAnswers) {
        const defaults: Record<string, string> = {};
        for (const q of res.questions) {
          if (q.recommended) defaults[q.id] = q.recommended;
        }
        setAnswers(defaults);
      }
      if (res.is_sufficient && res.refined_prompt) {
        setPrompt(res.refined_prompt);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze prompt");
    } finally {
      setAnalyzing(false);
    }
  }

  async function launchBuildRun(bypassAnalysisGate = false) {
    if (!bypassAnalysisGate && !analysis?.is_sufficient) {
      await handleAnalyze(false);
      return;
    }
    if (!prompt.trim()) {
      setError("Please enter a prompt describing what you want to build.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const created = await createRun({
        project_name: projectName.trim() || "my-project",
        prompt: (analysis?.refined_prompt || prompt).trim(),
        mode,
        source_path: mode === "ingest_existing" ? sourcePath.trim() : null,
        target_dir: targetDir.trim() ? targetDir.trim() : null,
        theme_config: mode === "build_new" ? themeConfig : null,
        studio_config: mode === "build_new" ? studioState.config : null,
      });
      await startRun(created.id, provider, llmOverrides);
      setPrompt("");
      setPromptFileMeta(null);
      setAnalysis(null);
      setAnswers({});
      setUploadStatus(null);
      studioDispatch({ type: "RESET" });
      try {
        localStorage.removeItem("factory_studio_draft_v2");
      } catch {
        // ignore storage errors
      }
      setSelectedId(created.id);
      await refreshRuns();
      await refreshDetail(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start run");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateAndStart(e: React.FormEvent) {
    e.preventDefault();
    await launchBuildRun(false);
  }

  function handleClearView(resetForm = false) {
    setSelectedId(null);
    setDetail(null);
    setError(null);
    setAppView("factory");
    if (resetForm) {
      setPrompt("");
      setPromptFileMeta(null);
      setAnalysis(null);
      setAnswers({});
      setUploadStatus(null);
      studioDispatch({ type: "RESET" });
      try {
        localStorage.removeItem("factory_studio_draft_v2");
      } catch {
        // ignore storage errors
      }
    }
  }

  return (
    <>
      <header className="topbar">
        <div>
          <h1>Personal AI Software Factory</h1>
          <div className="subtitle">Multi-agent pipeline dashboard</div>
        </div>
        <div className="row">
          <Link href="/" className="btn-link secondary" title="Return to Launcher Hub">
            ← Launcher
          </Link>
          <div className="row" style={{ gap: 4 }}>
            <button
              type="button"
              className={appView === "factory" ? "approve" : "secondary"}
              onClick={() => setAppView("factory")}
            >
              Factory Pipelines
            </button>
            <button
              type="button"
              className={appView === "fullstack" ? "approve" : "secondary"}
              onClick={() => setAppView("fullstack")}
            >
              Full-Stack Studio
            </button>
            <button
              type="button"
              className={appView === "database" ? "approve" : "secondary"}
              onClick={() => setAppView("database")}
            >
              Database Studio
            </button>
            <button
              type="button"
              className={appView === "inspector" ? "approve" : "secondary"}
              onClick={() => setAppView("inspector")}
            >
              Code Inspector
            </button>
            <button
              type="button"
              className={appView === "docker" ? "approve" : "secondary"}
              onClick={() => setAppView("docker")}
            >
              Docker Desktop
            </button>
            <button
              type="button"
              className={appView === "vault" ? "approve" : "secondary"}
              onClick={() => setAppView("vault")}
            >
              Asset Vault
            </button>
          </div>
          <div className="health-pill" title="FastAPI & MySQL live status">
            <span
              className={`health-dot ${health?.status === "ok" && health?.db === "ok" ? "ok" : "error"}`}
            />
            {health
              ? `API ${health.status.toUpperCase()} · DB ${health.db.toUpperCase()}`
              : "Checking..."}
          </div>
          <button
            type="button"
            className="approve"
            onClick={() => handleClearView(true)}
            title="Clear current run from view and start a fresh project (keeps previous runs in history)"
          >
            + New Project
          </button>
          <a
            className="btn-link secondary"
            href={`${API_BASE}/docs`}
            target="_blank"
            rel="noreferrer"
          >
            API Docs
          </a>
          <button
            type="button"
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

      {appView === "fullstack" ? (
        <FullStackStudio
          provider={provider}
          llmOverrides={llmOverrides}
          onOpenDatabaseStudio={() => setAppView("database")}
          onRunCreated={(runId) => {
            setSelectedId(runId);
            setAppView("factory");
            void refreshRuns();
            void refreshDetail(runId);
          }}
        />
      ) : appView === "database" ? (
        <DatabaseStudio provider={provider} llmOverrides={llmOverrides} />
      ) : appView === "inspector" ? (
        <CodeInspectorPanel
          provider={provider}
          onProviderChange={setProvider}
          llmOverrides={llmOverrides}
        />
      ) : appView === "docker" ? (
        <DockerDesktopPanel
          initialRunId={selectedId}
          provider={provider}
          onProviderChange={setProvider}
          llmOverrides={llmOverrides}
        />
      ) : appView === "vault" ? (
        <VaultPanel currentRunId={selectedId} />
      ) : (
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
                    onChange={(e) => {
                      setMode(e.target.value as RunMode);
                      setAnalysis(null);
                    }}
                  >
                    <option value="build_new">Build from scratch</option>
                    <option value="ingest_existing">Ingest existing repository</option>
                  </select>
                </div>

                {mode === "build_new" && (
                  <div>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                      }}
                    >
                      <label htmlFor="targetDir" style={{ marginBottom: 4 }}>
                        Working Directory (folder name)
                      </label>
                      <span style={{ fontSize: "11px", color: "var(--muted)" }}>
                        Relative to <code>workspaces/</code>
                      </span>
                    </div>
                    <div style={{ display: "flex", gap: "8px" }}>
                      <input
                        id="targetDir"
                        value={targetDir}
                        onChange={(e) => setTargetDir(e.target.value)}
                        placeholder={projectName.trim() ? projectName.trim() : "my-app"}
                      />
                      <button
                        type="button"
                        className="secondary"
                        style={{ whiteSpace: "nowrap", padding: "6px 12px", fontSize: "12px" }}
                        onClick={() => setTargetDir(projectName.trim() || "my-app")}
                        title="Set working directory to match project slug"
                      >
                        Use Slug
                      </button>
                      {targetDir && (
                        <button
                          type="button"
                          className="secondary"
                          style={{ padding: "6px 10px", fontSize: "12px" }}
                          onClick={() => setTargetDir("")}
                          title="Reset to default run ID"
                        >
                          Reset
                        </button>
                      )}
                    </div>
                    <div style={{ fontSize: "11px", color: "var(--muted)", marginTop: "4px" }}>
                      Output path:{" "}
                      <code>workspaces/{targetDir.trim() || projectName.trim() || "[run-id]"}</code>
                    </div>
                  </div>
                )}

                {mode === "build_new" && detail && (
                  <ThemePicker value={themeConfig} onChange={setThemeConfig} />
                )}

                <div>
                  <label htmlFor="provider">LLM provider</label>
                  <select
                    id="provider"
                    value={provider}
                    onChange={(e) => setProvider(e.target.value as LlmProviderOption)}
                  >
                    <option value="">Default (.env)</option>
                    <option value="gemini">Google Gemini</option>
                    <option value="openai">OpenAI</option>
                    <option value="anthropic">Anthropic Claude</option>
                    <option value="openrouter">OpenRouter (DeepSeek / Qwen / Kimi / Free)</option>
                    <option value="ollama">Ollama (local)</option>
                    <option value="fake">Offline Demo (free)</option>
                  </select>
                </div>

                {(provider === "gemini" ||
                  provider === "openai" ||
                  provider === "anthropic" ||
                  provider === "openrouter") && (
                  <div className="stack" style={{ gap: 8 }}>
                    <div>
                      <label htmlFor="apiKey">API key (optional — uses .env if blank)</label>
                      <input
                        id="apiKey"
                        type="password"
                        autoComplete="off"
                        value={apiKey}
                        onChange={(e) => setApiKey(e.target.value)}
                        placeholder={
                          provider === "openai"
                            ? "sk-... (optional)"
                            : provider === "anthropic"
                            ? "sk-ant-... (optional)"
                            : provider === "openrouter"
                            ? "sk-or-v1-... (optional)"
                            : "AIza... (optional)"
                        }
                      />
                    </div>
                    <div>
                      <label htmlFor="llmModel">Model override (optional)</label>
                      <input
                        id="llmModel"
                        list={provider === "openrouter" ? "admin-openrouter-models" : undefined}
                        value={llmModel}
                        onChange={(e) => setLlmModel(e.target.value)}
                        placeholder={
                          provider === "openai"
                            ? "gpt-4o-mini"
                            : provider === "anthropic"
                            ? "claude-sonnet-4-5"
                            : provider === "openrouter"
                            ? "deepseek/deepseek-v4.1-flash"
                            : "gemini-3.8-flash"
                        }
                      />
                      {provider === "openrouter" && (
                        <datalist id="admin-openrouter-models">
                          <option value="deepseek/deepseek-v4.1-flash">DeepSeek V4.1 Flash (ultra-low cost)</option>
                          <option value="qwen/qwen3.8-flash-next">Qwen 3.8 Flash Next (fast coding)</option>
                          <option value="qwen/qwen3.8-flash">Qwen 3.8 Flash (1M context)</option>
                          <option value="moonshotai/kimi-k3.1-pro">Kimi K3.1 Pro (deep reasoning)</option>
                          <option value="openrouter/free">OpenRouter Free Router ($0)</option>
                        </datalist>
                      )}
                    </div>
                    <label className="row" style={{ margin: 0, cursor: "pointer" }}>
                      <input
                        type="checkbox"
                        style={{ width: "auto" }}
                        checked={rememberInSession}
                        onChange={(e) => setRememberInSession(e.target.checked)}
                      />
                      <span>Remember in this browser tab (session only)</span>
                    </label>
                  </div>
                )}

                {provider === "ollama" && (
                  <div className="stack" style={{ gap: 8 }}>
                    <div>
                      <label htmlFor="ollamaUrl">Ollama URL (optional — uses .env if blank)</label>
                      <input
                        id="ollamaUrl"
                        value={ollamaUrl}
                        onChange={(e) => setOllamaUrl(e.target.value)}
                        placeholder="http://host.docker.internal:11434"
                      />
                    </div>
                    <div>
                      <label htmlFor="llmModel">Ollama model (optional)</label>
                      <input
                        id="llmModel"
                        value={llmModel}
                        onChange={(e) => setLlmModel(e.target.value)}
                        placeholder="qwen2.5-coder:7b"
                      />
                    </div>
                  </div>
                )}

                {mode === "ingest_existing" && (
                  <IngestIntakeForm
                    sourcePath={sourcePath}
                    onSourcePathChange={(next) => {
                      setSourcePath(next);
                      setAnalysis(null);
                    }}
                    uploadStatus={uploadStatus}
                    onUploadStatusChange={setUploadStatus}
                    busy={busy}
                    onBusyChange={setBusy}
                    onError={setError}
                  />
                )}

                {mode === "build_new" && !detail ? (
                  <div
                    className="verification-box stack"
                    style={{ gap: 6, fontSize: 12, color: "var(--muted)" }}
                  >
                    <strong style={{ color: "var(--text)" }}>Project Studio Active →</strong>
                    <span>
                      Configure your prompt, archetype, pages, header/footer, theme, and domain
                      extras in the full-width <strong>Project Studio</strong> on the right.
                    </span>
                  </div>
                ) : (
                  <PromptIntakeField
                    mode={mode}
                    prompt={prompt}
                    onPromptChange={(next) => {
                      setPrompt(next);
                      setAnalysis(null);
                    }}
                    promptFileMeta={promptFileMeta}
                    onPromptFileMetaChange={setPromptFileMeta}
                    onError={setError}
                  />
                )}

                <div className="row">
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => void handleAnalyze(false)}
                    disabled={busy || analyzing}
                  >
                    {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
                  </button>
                  <button
                    type="submit"
                    className={analysis?.is_sufficient ? "approve" : ""}
                    disabled={busy || analyzing || !analysis?.is_sufficient}
                    title={
                      analysis?.is_sufficient
                        ? "Requirements verified — start the build/ingest pipeline"
                        : "Analyze requirements first until readiness is confirmed"
                    }
                  >
                    {busy ? "Working..." : "2. Create & Start Run"}
                  </button>
                </div>

                {analysis && (
                  <div className="verification-box stack" style={{ gap: 8 }}>
                    <div className="space-between">
                      <strong>Requirement Readiness</strong>
                      <span className={`badge ${analysis.is_sufficient ? "passed" : "not_run"}`}>
                        {analysis.is_sufficient
                          ? `READY (${analysis.readiness_score}%)`
                          : `NEEDS CLARIFICATION (${analysis.readiness_score}%)`}
                      </span>
                    </div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      {analysis.questions.length > 0
                        ? `${analysis.questions.length} clarification question(s) open in the full-width Project Studio on the right →`
                        : "All requirements verified in Project Studio. Click Create & Start Run."}
                    </div>
                    {detail && (
                      <button
                        type="button"
                        className="secondary"
                        onClick={() => handleClearView(false)}
                      >
                        Open Project Studio →
                      </button>
                    )}
                  </div>
                )}
              </form>
            </section>

            <RunList runs={runs} selectedId={selectedId} onSelect={setSelectedId} />
          </aside>

          <section className="stack">
            {error && <div className="error-box">{error}</div>}

            {!detail ? (
              mode === "build_new" ? (
                <ProjectStudio
                  state={studioState}
                  dispatch={studioDispatch}
                  prompt={prompt}
                  onPromptChange={(next) => {
                    setPrompt(next);
                    setAnalysis(null);
                  }}
                  analysis={analysis}
                  analyzing={analyzing}
                  answers={answers}
                  onAnswerChange={(qid, val) =>
                    setAnswers((prev) => ({ ...prev, [qid]: val }))
                  }
                  onAnalyze={() => void handleAnalyze(Object.keys(answers).length > 0)}
                  onLaunch={() => void launchBuildRun(true)}
                  busy={busy}
                  onResetAll={() => handleClearView(true)}
                />
              ) : (
                <PreflightAnalysisPanel
                  analysis={analysis}
                  analyzing={analyzing}
                  busy={busy}
                  answers={answers}
                  onAnswerChange={(qid, val) =>
                    setAnswers((prev) => ({ ...prev, [qid]: val }))
                  }
                  onReanalyze={(useAnswers) => void handleAnalyze(useAnswers)}
                  onLaunch={() => void launchBuildRun(false)}
                  onReset={() => handleClearView(true)}
                />
              )
            ) : (
              <RunInspector
                detail={detail}
                previewStatus={previewStatus}
                busy={busy}
                setBusy={setBusy}
                setError={setError}
                onRefresh={async () => {
                  await refreshDetail(detail.id);
                  await refreshRuns();
                }}
                onClearView={() => handleClearView(false)}
                onDeleted={async () => {
                  setDetail(null);
                  setSelectedId(null);
                  await refreshRuns();
                }}
                onOpenDocker={() => setAppView("docker")}
                onOpenGitHubPush={() => setShowGitHubModal(true)}
                activeTab={activeTab}
                onActiveTabChange={setActiveTab}
              />
            )}
          </section>
        </main>
      )}

      <GitHubPushModal
        open={showGitHubModal}
        runId={detail?.id ?? null}
        onClose={() => setShowGitHubModal(false)}
      />
    </>
  );
}
