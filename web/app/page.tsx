"use client";

import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { MarkdownView } from "@/components/MarkdownView";
import { LivePreview } from "@/components/LivePreview";
import CodeInspectorPanel from "@/components/CodeInspectorPanel";
import DockerDesktopPanel from "@/components/DockerDesktopPanel";
import ThemePicker from "@/components/ThemePicker";
import { VaultPanel } from "@/components/VaultPanel";
import { DatabaseStudio } from "@/components/database/DatabaseStudio";
import { FullStackStudio } from "@/components/fullstack/FullStackStudio";
import { ProjectStudio } from "@/components/studio/ProjectStudio";
import { createInitialStudioState, studioReducer } from "@/lib/studio-reducer";
import {
  API_BASE,
  ArtifactContent,
  BrowseSourceEntry,
  DiffFileItem,
  HealthStatus,
  LlmProviderOption,
  PreviewStatus,
  PromptAnalysis,
  RunDetail,
  RunDiff,
  RunMode,
  RunSummary,
  ThemeConfig,
  analyzePrompt,
  applyApprovedFixes,
  browseSources,
  createRun,
  deleteRun,
  downloadWorkspaceUrl,
  gateNameForMode,
  getArtifactContent,
  getHealth,
  getPreviewStatus,
  getRun,
  getRunDiff,
  getRunFiles,
  iterateRun,
  listRuns,
  pushToGitHub,
  resumeRun,
  rollbackRun,
  startRun,
  submitGateDecision,
  uploadSourceFolder,
} from "@/lib/api";

type RunFilter = "all" | "build_new" | "ingest_existing" | "awaiting_approval" | "failed";
type DetailTab = "artifacts" | "preview" | "git_diff";
type AppView = "factory" | "fullstack" | "database" | "inspector" | "docker" | "vault";

export default function DashboardPage() {
  const [appView, setAppView] = useState<AppView>("factory");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [showIterateBox, setShowIterateBox] = useState(false);
  const [iterateInstruction, setIterateInstruction] = useState("");
  const [iterateScreenshots, setIterateScreenshots] = useState<
    Array<{ filename: string; mime_type: string; data_base64: string; previewUrl: string }>
  >([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [filter, setFilter] = useState<RunFilter>("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [activeTab, setActiveTab] = useState<DetailTab>("artifacts");
  const [previewStatus, setPreviewStatus] = useState<PreviewStatus | null>(null);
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
  const [targetDir, setTargetDir] = useState("");
  const [themeConfig, setThemeConfig] = useState<ThemeConfig>({ preset: "auto" });
  const [studioState, studioDispatch] = useReducer(
    studioReducer,
    undefined,
    () => createInitialStudioState("custom")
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
  const [provider, setProvider] = useState<LlmProviderOption>("");
  const [apiKey, setApiKey] = useState("");
  const [llmModel, setLlmModel] = useState("");
  const [ollamaUrl, setOllamaUrl] = useState("");
  const [rememberInSession, setRememberInSession] = useState(false);
  const [sourcePath, setSourcePath] = useState("");
  const [prompt, setPrompt] = useState("");
  const [promptFileMeta, setPromptFileMeta] = useState<{ name: string; size: number } | null>(null);
  const [isDraggingPromptFile, setIsDraggingPromptFile] = useState(false);
  const promptFileInputRef = useRef<HTMLInputElement | null>(null);
  const [analysis, setAnalysis] = useState<PromptAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [workspaceChoices, setWorkspaceChoices] = useState<BrowseSourceEntry[]>([]);
  const [showWorkspacePicker, setShowWorkspacePicker] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [exportStatus, setExportStatus] = useState<string | null>(null);
  const folderInputRef = useRef<HTMLInputElement | null>(null);

  // Gate review state
  const [gateComment, setGateComment] = useState("");

  // UI feedback
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [liveNow, setLiveNow] = useState<number>(() => Date.now());

  // GitHub Push modal state (Upgrade 1)
  const [showGitHubModal, setShowGitHubModal] = useState(false);
  const [gitHubRepoUrl, setGitHubRepoUrl] = useState("");
  const [gitHubBranch, setGitHubBranch] = useState("main");
  const [gitHubToken, setGitHubToken] = useState("");
  const [gitHubForce, setGitHubForce] = useState(false);
  const [gitHubBusy, setGitHubBusy] = useState(false);
  const [gitHubSuccess, setGitHubSuccess] = useState<string | null>(null);
  const [gitHubError, setGitHubError] = useState<string | null>(null);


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
        try {
          const pStatus = await getPreviewStatus(runId);
          setPreviewStatus(pStatus);
        } catch {
          setPreviewStatus(null);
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
    try {
      const savedKey = sessionStorage.getItem("factory_llm_api_key");
      const savedModel = sessionStorage.getItem("factory_llm_model");
      const savedUrl = sessionStorage.getItem("factory_llm_base_url");
      if (savedKey || savedModel || savedUrl) {
        if (savedKey) setApiKey(savedKey);
        if (savedModel) setLlmModel(savedModel);
        if (savedUrl) setOllamaUrl(savedUrl);
        setRememberInSession(true);
      }
    } catch {
      // ignore sessionStorage access issues
    }
  }, [refreshHealth, refreshRuns]);

  useEffect(() => {
    try {
      if (rememberInSession) {
        if (apiKey) sessionStorage.setItem("factory_llm_api_key", apiKey);
        else sessionStorage.removeItem("factory_llm_api_key");
        if (llmModel) sessionStorage.setItem("factory_llm_model", llmModel);
        else sessionStorage.removeItem("factory_llm_model");
        if (ollamaUrl) sessionStorage.setItem("factory_llm_base_url", ollamaUrl);
        else sessionStorage.removeItem("factory_llm_base_url");
      } else {
        sessionStorage.removeItem("factory_llm_api_key");
        sessionStorage.removeItem("factory_llm_model");
        sessionStorage.removeItem("factory_llm_base_url");
      }
    } catch {
      // ignore sessionStorage access issues
    }
  }, [rememberInSession, apiKey, llmModel, ollamaUrl]);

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
    }, 2000);
    return () => clearInterval(timer);
  }, [selectedId, detail?.status, refreshDetail, refreshRuns]);

  // Smooth 1-second elapsed timer while a run is actively executing.
  useEffect(() => {
    if (detail?.status !== "running") return;
    setLiveNow(Date.now());
    const tick = setInterval(() => setLiveNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, [detail?.status]);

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

  const llmOverrides = useMemo(
    () => ({
      apiKey: apiKey.trim() || undefined,
      model: llmModel.trim() || undefined,
      baseUrl: provider === "ollama" ? ollamaUrl.trim() || undefined : undefined,
    }),
    [apiKey, llmModel, ollamaUrl, provider]
  );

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
    setSelectedArtifact(null);
    setDiffData(null);
    setShowIterateBox(false);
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

  async function handleFolderPicked(e: React.ChangeEvent<HTMLInputElement>) {
    const fileList = e.target.files;
    if (!fileList || fileList.length === 0) return;
    setError(null);
    setUploadStatus("Reading local folder...");
    setBusy(true);
    try {
      const skipDirs = new Set([
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".next",
        "dist",
        "build",
      ]);
      const payloadFiles: { path: string; content: string }[] = [];
      let folderName = "uploaded-app";
      for (const file of Array.from(fileList)) {
        const rel = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
        const parts = rel.split("/").filter(Boolean);
        if (parts.length > 1) {
          folderName = parts[0];
        }
        const stripped = parts.length > 1 ? parts.slice(1) : parts;
        if (stripped.some((p) => skipDirs.has(p))) continue;
        if (file.size > 400_000) continue;
        if (/\.(png|jpe?g|gif|ico|pdf|zip|db|sqlite3|pyc|exe|dll)$/i.test(file.name)) continue;
        const text = await file.text();
        if (text.includes("\u0000")) continue;
        payloadFiles.push({ path: stripped.join("/"), content: text });
        if (payloadFiles.length >= 350) break;
      }
      if (payloadFiles.length === 0) {
        throw new Error("No readable text source files found in that folder.");
      }
      const res = await uploadSourceFolder({ folder_name: folderName, files: payloadFiles });
      setSourcePath(res.source_path);
      setAnalysis(null);
      setUploadStatus(`Uploaded ${res.file_count} file(s) from "${folderName}"`);
    } catch (err) {
      setUploadStatus(null);
      setError(err instanceof Error ? err.message : "Could not upload folder");
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  }

  async function handleBrowseWorkspaces() {
    setError(null);
    try {
      const items = await browseSources();
      setWorkspaceChoices(items);
      setShowWorkspacePicker((v) => !v);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not list container workspaces");
    }
  }

  function handlePromptFileUpload(file: File) {
    const validExtensions = [".md", ".markdown", ".txt", ".text", ".rst", ".json", ".yaml", ".yml"];
    const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    const isTextMime = file.type.startsWith("text/") || file.type === "application/json";
    if (!validExtensions.includes(ext) && !isTextMime) {
      setError(`Unsupported requirements file: "${file.name}". Please upload a Markdown (.md) or text (.txt) file.`);
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError(`File "${file.name}" is too large (${(file.size / (1024 * 1024)).toFixed(1)} MB). Limit is 5 MB.`);
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result;
      if (typeof text === "string") {
        setPrompt(text);
        setPromptFileMeta({ name: file.name, size: file.size });
        setAnalysis(null);
        setError(null);
      }
    };
    reader.onerror = () => {
      setError(`Failed to read "${file.name}".`);
    };
    reader.readAsText(file, "UTF-8");
  }

  function handlePromptDragOver(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(true);
  }

  function handlePromptDragLeave(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(false);
  }

  function handlePromptDrop(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      handlePromptFileUpload(files[0]);
    }
  }

  async function handleSaveToFolder() {
    if (!detail) return;
    setError(null);
    setExportStatus(null);
    const picker = (
      window as unknown as {
        showDirectoryPicker?: () => Promise<FileSystemDirectoryHandle>;
      }
    ).showDirectoryPicker;
    if (!picker) {
      setError(
        "Direct folder saving requires Chrome or Edge on desktop. Use Download .zip instead."
      );
      return;
    }
    try {
      const dirHandle = await picker();
      setExportStatus("Saving files...");
      const data = await getRunFiles(detail.id);
      for (const f of data.files) {
        const parts = f.path.split("/").filter(Boolean);
        let currentDir = dirHandle;
        for (let i = 0; i < parts.length - 1; i++) {
          currentDir = await currentDir.getDirectoryHandle(parts[i], { create: true });
        }
        const fileHandle = await currentDir.getFileHandle(parts[parts.length - 1], {
          create: true,
        });
        const writable = await fileHandle.createWritable();
        await writable.write(f.content);
        await writable.close();
      }
      setExportStatus(`Saved ${data.files.length} file(s) to selected folder.`);
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") {
        setExportStatus(null);
        return;
      }
      setExportStatus(null);
      setError(err instanceof Error ? err.message : "Failed to save files to folder");
    }
  }

  async function handlePushToGitHub(e: React.FormEvent) {
    e.preventDefault();
    if (!detail) return;
    setGitHubError(null);
    setGitHubSuccess(null);
    setGitHubBusy(true);
    try {
      const res = await pushToGitHub(detail.id, {
        repo_url: gitHubRepoUrl.trim(),
        branch: gitHubBranch.trim() || "main",
        token: gitHubToken.trim() || undefined,
        force: gitHubForce,
      });
      setGitHubSuccess(res.message);
    } catch (err) {
      setGitHubError(err instanceof Error ? err.message : "GitHub push failed");
    } finally {
      setGitHubBusy(false);
    }
  }

  async function handleRollbackToTask(taskId: string, taskTitle: string, stepNumber: number) {
    if (!detail) return;
    const ok = window.confirm(
      `Roll back project to Step ${stepNumber} (${taskTitle})?\n\n` +
      `This will revert all workspace files to this checkpoint and reset subsequent tasks to pending.`
    );
    if (!ok) return;

    setError(null);
    setBusy(true);
    try {
      await rollbackRun(detail.id, { task_id: taskId });
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback failed");
    } finally {
      setBusy(false);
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

  async function handleStartOrResume(action: "start" | "resume") {
    if (!detail) return;
    setError(null);
    setBusy(true);
    try {
      if (action === "start") await startRun(detail.id, provider, llmOverrides);
      else await resumeRun(detail.id, provider, llmOverrides);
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
      await applyApprovedFixes(detail.id, provider, undefined, llmOverrides);
      setActiveTab("git_diff");
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply approved fixes");
    } finally {
      setBusy(false);
    }
  }

  async function handleIterateFileSelect(files: FileList | File[] | null) {
    if (!files || files.length === 0) return;
    const incoming = Array.from(files).filter((f) => f.type.startsWith("image/"));
    if (incoming.length === 0) return;
    const remaining = Math.max(0, 4 - iterateScreenshots.length);
    const toRead = incoming.slice(0, remaining);
    const loaded = await Promise.all(
      toRead.map(
        (file) =>
          new Promise<{
            filename: string;
            mime_type: string;
            data_base64: string;
            previewUrl: string;
          }>((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => {
              const dataUrl = String(reader.result || "");
              const base64 = dataUrl.includes(",") ? dataUrl.split(",", 2)[1] : dataUrl;
              resolve({
                filename: file.name || "screenshot.png",
                mime_type: file.type || "image/png",
                data_base64: base64,
                previewUrl: dataUrl,
              });
            };
            reader.onerror = () => reject(new Error("Could not read screenshot file"));
            reader.readAsDataURL(file);
          })
      )
    );
    setIterateScreenshots((prev) => [...prev, ...loaded].slice(0, 4));
  }

  async function handleIterateRun() {
    if (!detail) return;
    const text = iterateInstruction.trim();
    if (text.length < 3) {
      setError("Please describe the feature or modification you want to apply.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const screenshotPayload = iterateScreenshots.map(({ filename, mime_type, data_base64 }) => ({
        filename,
        mime_type,
        data_base64,
      }));
      await iterateRun(
        detail.id,
        text,
        provider,
        undefined,
        llmOverrides,
        screenshotPayload.length > 0 ? screenshotPayload : null
      );
      setIterateInstruction("");
      setIterateScreenshots([]);
      setShowIterateBox(false);
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply follow-up changes");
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
      await resumeRun(detail.id, provider, llmOverrides);
      setGateComment("");
      await refreshDetail(detail.id);
      await refreshRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit gate decision");
    } finally {
      setBusy(false);
    }
  }

  function handleClearView(resetForm = false) {
    setSelectedId(null);
    setDetail(null);
    setSelectedArtifact(null);
    setDiffData(null);
    setSelectedDiffPath(null);
    setShowIterateBox(false);
    setIterateInstruction("");
    setIterateScreenshots([]);
    setExportStatus(null);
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
            {health ? `API ${health.status.toUpperCase()} · DB ${health.db.toUpperCase()}` : "Checking..."}
          </div>
          <button
            type="button"
            className="approve"
            onClick={() => handleClearView(true)}
            title="Clear current run from view and start a fresh project (keeps previous runs in history)"
          >
            + New Project
          </button>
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
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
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
                    Output path: <code>workspaces/{targetDir.trim() || projectName.trim() || "[run-id]"}</code>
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
                  <option value="ollama">Ollama (local)</option>
                  <option value="fake">Offline Demo (free)</option>
                </select>
              </div>

              {(provider === "gemini" || provider === "openai" || provider === "anthropic") && (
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
                          : "AIza... (optional)"
                      }
                    />
                  </div>
                  <div>
                    <label htmlFor="llmModel">Model override (optional)</label>
                    <input
                      id="llmModel"
                      value={llmModel}
                      onChange={(e) => setLlmModel(e.target.value)}
                      placeholder={
                        provider === "openai"
                          ? "gpt-4o-mini"
                          : provider === "anthropic"
                          ? "claude-sonnet-4-5"
                          : "gemini-3.8-flash"
                      }
                    />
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
                <div className="stack" style={{ gap: 8 }}>
                  <div>
                    <label htmlFor="source">Source folder or Git URL</label>
                    <input
                      id="source"
                      value={sourcePath}
                      onChange={(e) => {
                        setSourcePath(e.target.value);
                        setAnalysis(null);
                      }}
                      placeholder="Pick a folder below, or enter Git URL / container path"
                      required
                    />
                  </div>
                  <div className="row">
                    <input
                      ref={folderInputRef}
                      type="file"
                      // @ts-expect-error webkitdirectory is supported in Chromium/Firefox/Safari
                      webkitdirectory=""
                      multiple
                      style={{ display: "none" }}
                      onChange={handleFolderPicked}
                    />
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => folderInputRef.current?.click()}
                      disabled={busy}
                    >
                      Choose Windows Folder...
                    </button>
                    <button
                      type="button"
                      className="secondary"
                      onClick={handleBrowseWorkspaces}
                      disabled={busy}
                    >
                      Browse Workspaces
                    </button>
                  </div>
                  {uploadStatus && <div className="muted">{uploadStatus}</div>}
                  {showWorkspacePicker && (
                    <div className="verification-box stack" style={{ gap: 6 }}>
                      <div className="muted" style={{ fontWeight: 600 }}>
                        Container Workspaces:
                      </div>
                      {workspaceChoices.length === 0 ? (
                        <div className="muted">No workspaces found yet.</div>
                      ) : (
                        workspaceChoices.map((w) => (
                          <button
                            key={w.path}
                            type="button"
                            className="artifact-btn"
                            onClick={() => {
                              setSourcePath(w.path);
                              setShowWorkspacePicker(false);
                              setAnalysis(null);
                            }}
                          >
                            {w.name}
                          </button>
                        ))
                      )}
                    </div>
                  )}
                </div>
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
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
                  <label htmlFor="prompt" style={{ marginBottom: 0 }}>
                    {mode === "ingest_existing" ? "Improvement / audit goal" : "Application prompt"}
                  </label>
                  <div>
                    <input
                      type="file"
                      ref={promptFileInputRef}
                      style={{ display: "none" }}
                      accept=".md,.markdown,.txt,.text,.rst,.json"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) {
                          handlePromptFileUpload(file);
                          e.target.value = "";
                        }
                      }}
                    />
                    <button
                      type="button"
                      className="secondary"
                      style={{
                        fontSize: "12px",
                        padding: "3px 8px",
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "4px",
                        cursor: "pointer",
                      }}
                      onClick={() => promptFileInputRef.current?.click()}
                      title="Upload requirements from a .md or .txt file"
                    >
                      📄 Upload File (.md, .txt)
                    </button>
                  </div>
                </div>

                {promptFileMeta && (
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      background: "var(--panel-alt)",
                      border: "1px solid var(--accent)",
                      borderRadius: "6px",
                      padding: "6px 10px",
                      marginBottom: "8px",
                      fontSize: "12px",
                      color: "var(--text)",
                    }}
                  >
                    <span>
                      📋 Loaded from <strong>{promptFileMeta.name}</strong> ({(promptFileMeta.size / 1024).toFixed(1)} KB · {prompt.length.toLocaleString()} chars)
                    </span>
                    <button
                      type="button"
                      style={{
                        background: "transparent",
                        border: "none",
                        color: "var(--danger)",
                        cursor: "pointer",
                        fontWeight: 700,
                        padding: "0 4px",
                      }}
                      onClick={() => setPromptFileMeta(null)}
                      title="Dismiss file attachment badge"
                    >
                      ✕
                    </button>
                  </div>
                )}

                <div
                  onDragOver={handlePromptDragOver}
                  onDragLeave={handlePromptDragLeave}
                  onDrop={handlePromptDrop}
                  style={{
                    position: "relative",
                    borderRadius: "6px",
                    outline: isDraggingPromptFile ? "2px dashed var(--accent)" : "none",
                    outlineOffset: "2px",
                  }}
                >
                  <textarea
                    id="prompt"
                    value={prompt}
                    onChange={(e) => {
                      setPrompt(e.target.value);
                      setAnalysis(null);
                      if (!e.target.value.trim()) {
                        setPromptFileMeta(null);
                      }
                    }}
                    placeholder={
                      isDraggingPromptFile
                        ? "Drop your requirements .md or .txt file here..."
                        : "Describe what to build or analyze, or upload / drag & drop a .md or .txt requirements file..."
                    }
                    rows={8}
                    required
                  />
                  {isDraggingPromptFile && (
                    <div
                      style={{
                        position: "absolute",
                        inset: 0,
                        backgroundColor: "rgba(15, 23, 42, 0.88)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        borderRadius: "6px",
                        color: "var(--accent)",
                        fontWeight: 600,
                        fontSize: "14px",
                        pointerEvents: "none",
                      }}
                    >
                      📥 Drop your .md or .txt file here to load requirements
                    </div>
                  )}
                </div>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    marginTop: "4px",
                    fontSize: "11px",
                    color: "var(--muted)",
                  }}
                >
                  <span>Supports Markdown (.md) and plain text (.txt) specifications</span>
                  {prompt.length > 0 && <span>{prompt.length.toLocaleString()} / 500,000 characters</span>}
                </div>
              </div>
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
            ) : analyzing ? (
              <div className="card stack">
                <div className="row" style={{ alignItems: "center", gap: 10 }}>
                  <span className="health-dot ok" style={{ background: "var(--accent)" }} />
                  <h2 style={{ margin: 0 }}>Project Studio — Analyzing Requirements...</h2>
                </div>
                <div className="muted">
                  Reviewing your prompt, detecting architecture tier &amp; Vault blueprints, and
                  preparing clarifying questions.
                </div>
              </div>
            ) : analysis ? (
              <div className="card stack" style={{ gap: 16 }}>
                <div className="space-between">
                  <div>
                    <div className="row" style={{ alignItems: "center", gap: 10 }}>
                      <h2 style={{ margin: 0 }}>Project Studio — Requirement Readiness</h2>
                      <span className={`badge ${analysis.is_sufficient ? "passed" : "not_run"}`}>
                        {analysis.is_sufficient
                          ? `READY (${analysis.readiness_score}%)`
                          : `NEEDS CLARIFICATION (${analysis.readiness_score}%)`}
                      </span>
                    </div>
                    <div className="muted" style={{ marginTop: 6 }}>
                      {analysis.understanding}
                    </div>
                  </div>
                  <div className="row">
                    {analysis.is_sufficient && (
                      <button
                        type="button"
                        className="approve"
                        disabled={busy || analyzing}
                        onClick={(e) => void handleCreateAndStart(e as unknown as React.FormEvent)}
                      >
                        {busy ? "Starting..." : "Create & Start Run"}
                      </button>
                    )}
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => handleClearView(true)}
                      disabled={busy || analyzing}
                    >
                      Reset Studio
                    </button>
                  </div>
                </div>

                <div className="verification-box stack" style={{ gap: 8 }}>
                  <div style={{ fontSize: 13 }}>
                    <strong>Recommended Stack ({analysis.stack.architecture_tier}):</strong>{" "}
                    {analysis.stack.frontend} · {analysis.stack.backend} · {analysis.stack.database}
                    {analysis.stack.auth_mode && analysis.stack.auth_mode !== "none" && (
                      <> · Auth: {analysis.stack.auth_mode}</>
                    )}
                  </div>
                  {analysis.missing_details.length > 0 && (
                    <div className="muted">
                      <strong>Missing details to clarify:</strong> {analysis.missing_details.join("; ")}
                    </div>
                  )}
                </div>

                {analysis.questions.length > 0 && (
                  <div className="stack" style={{ gap: 12 }}>
                    <div className="space-between">
                      <h3 style={{ margin: 0 }}>
                        Clarifying Questions ({analysis.questions.length})
                      </h3>
                      <span className="muted">
                        Pick an option or type your own answer, then click Apply Answers &amp; Re-Analyze
                      </span>
                    </div>
                    <div className="studio-questions-grid">
                      {analysis.questions.map((q, idx) => (
                        <div key={q.id} className="studio-question-card">
                          <div style={{ fontSize: 13.5, fontWeight: 600 }}>
                            {idx + 1}. {q.question}
                          </div>
                          <div className="muted" style={{ fontSize: 12 }}>
                            {q.why}
                          </div>
                          {q.options.length > 0 && (
                            <div className="row" style={{ gap: 6 }}>
                              {q.options.map((opt) => (
                                <button
                                  key={opt}
                                  type="button"
                                  className={`chip ${answers[q.id] === opt ? "active" : ""}`}
                                  onClick={() =>
                                    setAnswers((prev) => ({ ...prev, [q.id]: opt }))
                                  }
                                >
                                  {opt}
                                </button>
                              ))}
                            </div>
                          )}
                          <input
                            value={answers[q.id] || ""}
                            onChange={(e) =>
                              setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                            }
                            placeholder="Or type your custom answer..."
                          />
                        </div>
                      ))}
                    </div>
                    <div className="row">
                      <button
                        type="button"
                        className="approve"
                        onClick={() => void handleAnalyze(true)}
                        disabled={analyzing || busy}
                      >
                        {analyzing ? "Re-analyzing..." : "Apply Answers & Re-Analyze"}
                      </button>
                      <button
                        type="button"
                        className="secondary"
                        onClick={() => void handleAnalyze(false)}
                        disabled={analyzing || busy}
                      >
                        Re-run Fresh Analysis
                      </button>
                    </div>
                  </div>
                )}

                {analysis.is_sufficient && analysis.refined_prompt && (
                  <div className="stack" style={{ gap: 8 }}>
                    <h3 style={{ margin: 0 }}>Compiled Build Specification (Ready to Launch)</h3>
                    <pre className="code-viewer" style={{ maxHeight: 260 }}>
                      {analysis.refined_prompt}
                    </pre>
                    <div className="row">
                      <button
                        type="button"
                        className="approve"
                        disabled={busy || analyzing}
                        onClick={(e) => void handleCreateAndStart(e as unknown as React.FormEvent)}
                      >
                        {busy ? "Starting Pipeline..." : "2. Create & Start Run"}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="card stack" style={{ gap: 10 }}>
                <h2 style={{ margin: 0 }}>Project Studio — Ready for a New Build</h2>
                <div className="muted">
                  Enter your project slug, theme, and prompt in the left panel, then click{" "}
                  <strong>1. Analyze Requirements</strong> to open the full-width specification &amp;
                  clarification studio here — or click any previous run in the left sidebar to
                  inspect its artifacts, Git diff, and Live Preview.
                </div>
              </div>
            )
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
                    {(detail.status === "completed" || detail.status === "failed") &&
                      detail.artifacts.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setShowIterateBox((v) => !v)}
                          disabled={busy}
                          title="Add a new feature or modify files in this workspace using surgical patches"
                        >
                          {showIterateBox ? "Hide Iterate" : "Add Feature / Modify"}
                        </button>
                      )}
                    {detail.artifacts.length > 0 && (
                      <>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => void handleSaveToFolder()}
                          disabled={busy}
                          title="Save generated project files into any local folder on your PC"
                        >
                          Save to Folder...
                        </button>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => {
                            setShowGitHubModal(true);
                            setGitHubSuccess(null);
                            setGitHubError(null);
                          }}
                          disabled={busy}
                          title="Link and push workspace commits directly to a remote GitHub repository"
                        >
                          Push to GitHub...
                        </button>
                        <a
                          className="btn-link secondary"
                          href={downloadWorkspaceUrl(detail.id)}
                          download
                        >
                          Download .zip
                        </a>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => setAppView("docker")}
                        >
                          Docker Desktop
                        </button>
                      </>
                    )}
                    {detail.status !== "running" && (
                      <>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => handleClearView(false)}
                          disabled={busy}
                          title="Clear this run from the screen without deleting it"
                        >
                          Clear View
                        </button>
                        <button className="danger" onClick={handleDeleteRun} disabled={busy}>
                          Delete
                        </button>
                      </>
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
                  <strong>Workspace:</strong>{" "}
                  <code>
                    workspaces/{detail.target_dir ? detail.target_dir.replace(/^workspaces\//, "") : detail.id}/
                  </code>
                </div>
                {exportStatus && <div className="muted">{exportStatus}</div>}
                <div className="muted">
                  <strong>Tokens:</strong> {detail.prompt_tokens} in / {detail.completion_tokens}{" "}
                  out · <strong>Estimated cost:</strong> ${detail.estimated_cost_usd}
                </div>

                {detail.status === "running" && (() => {
                  const activeTask =
                    [...detail.tasks].reverse().find((t) => t.status === "running") ||
                    detail.tasks[detail.tasks.length - 1];
                  const isVisualRework = activeTask?.title.startsWith("Visual Rework:");
                  const isIterate = activeTask?.title.startsWith("Iterate:") || isVisualRework;
                  const stageMatch = activeTask?.result_summary?.match(/\[Stage (\d)\/4\]/);
                  const currentStage = stageMatch ? Number(stageMatch[1]) : 1;
                  const startedMs = activeTask?.started_at
                    ? new Date(activeTask.started_at).getTime()
                    : null;
                  const elapsedSec =
                    startedMs && !Number.isNaN(startedMs)
                      ? Math.max(0, Math.floor((liveNow - startedMs) / 1000))
                      : null;
                  const stages = isVisualRework
                    ? [
                        "1. Context & Screenshots",
                        "2. Vision Diagnosis & Patch",
                        "3. Static & Test Verify",
                        "4. Git Checkpoint",
                      ]
                    : [
                        "1. Load Workspace",
                        "2. AI Patch Generation",
                        "3. Static & Test Verify",
                        "4. Git Checkpoint",
                      ];

                  return (
                    <div
                      className="verification-box stack"
                      style={{
                        gap: "0.65rem",
                        borderColor: "var(--accent, #38bdf8)",
                        background: "rgba(56, 189, 248, 0.08)",
                      }}
                    >
                      <div className="space-between" style={{ alignItems: "center" }}>
                        <div className="row" style={{ alignItems: "center", gap: "0.5rem" }}>
                          <span
                            className="health-dot ok"
                            style={{
                              background: "var(--accent, #38bdf8)",
                              boxShadow: "0 0 8px var(--accent, #38bdf8)",
                            }}
                          />
                          <strong>
                            {isVisualRework
                              ? "Visual Rework Agent Re-Engineering..."
                              : isIterate
                              ? "Re-Engineering Workspace..."
                              : "Pipeline Executing..."}
                          </strong>
                        </div>
                        <span className="muted" style={{ fontSize: "12px", fontFamily: "monospace" }}>
                          {elapsedSec !== null ? `Elapsed: ${elapsedSec}s` : "Live"} · Auto-refreshing every 2s
                        </span>
                      </div>
                      {activeTask ? (
                        <>
                          <div style={{ fontSize: "13px" }}>
                            <strong>Active Step:</strong> {activeTask.sequence + 1}. {activeTask.title}{" "}
                            <span className="muted">(Role: {activeTask.agent_role})</span>
                          </div>
                          {activeTask.result_summary && (
                            <div
                              style={{
                                fontSize: "12.5px",
                                color: "var(--accent, #38bdf8)",
                                fontFamily: "monospace",
                              }}
                            >
                              ▸ {activeTask.result_summary}
                            </div>
                          )}
                        </>
                      ) : (
                        <div className="muted" style={{ fontSize: "13px" }}>
                          ▸ Initializing background worker and preparing workspace...
                        </div>
                      )}
                      {isIterate && (
                        <div
                          style={{
                            display: "grid",
                            gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
                            gap: "6px",
                            marginTop: "2px",
                          }}
                        >
                          {stages.map((label, i) => {
                            const stageNum = i + 1;
                            const isDone = stageNum < currentStage;
                            const isActive = stageNum === currentStage;
                            return (
                              <div
                                key={label}
                                style={{
                                  padding: "5px 8px",
                                  borderRadius: "6px",
                                  fontSize: "11px",
                                  fontWeight: isActive ? 700 : 500,
                                  textAlign: "center",
                                  border: `1px solid ${
                                    isActive
                                      ? "var(--accent, #38bdf8)"
                                      : isDone
                                      ? "#22c55e"
                                      : "var(--border, #334155)"
                                  }`,
                                  background: isActive
                                    ? "rgba(56, 189, 248, 0.18)"
                                    : isDone
                                    ? "rgba(34, 197, 94, 0.14)"
                                    : "transparent",
                                  color: isActive
                                    ? "var(--text, #f8fafc)"
                                    : isDone
                                    ? "#4ade80"
                                    : "var(--muted, #94a3b8)",
                                }}
                              >
                                {isDone ? "✓ " : isActive ? "● " : ""}
                                {label}
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })()}

                {showIterateBox &&
                  (detail.status === "completed" || detail.status === "failed") && (
                    <div className="gate-banner stack">
                      <div>
                        <strong>Iterate on Workspace (Add Feature / Modify)</strong>
                        <div className="muted">
                          Describe a follow-up feature, UI tweak, or bug fix. The factory will
                          apply surgical patches, re-verify in the isolated runner, and create a
                          new Git checkpoint.
                        </div>
                      </div>
                      <textarea
                        rows={3}
                        value={iterateInstruction}
                        onChange={(e) => setIterateInstruction(e.target.value)}
                        onPaste={(e) => {
                          const items = e.clipboardData?.files;
                          if (items && items.length > 0) {
                            void handleIterateFileSelect(items);
                          }
                        }}
                        placeholder="e.g. Fix the squished contact form cards and make the destination filter buttons switch cards... (Tip: paste screenshots with Ctrl+V or upload below!)"
                        disabled={busy}
                      />
                      <div className="stack" style={{ gap: "0.5rem" }}>
                        <div className="row" style={{ alignItems: "center", gap: "0.75rem" }}>
                          <label
                            htmlFor="iterate-screenshot-input"
                            style={{
                              cursor: busy ? "not-allowed" : "pointer",
                              padding: "0.4rem 0.75rem",
                              borderRadius: "6px",
                              border: "1px dashed var(--border, #64748b)",
                              fontSize: "0.85rem",
                              display: "inline-flex",
                              alignItems: "center",
                              gap: "0.4rem",
                            }}
                          >
                            📷 Attach Screenshots ({iterateScreenshots.length}/4)
                          </label>
                          <input
                            id="iterate-screenshot-input"
                            type="file"
                            accept="image/png,image/jpeg,image/webp"
                            multiple
                            disabled={busy || iterateScreenshots.length >= 4}
                            style={{ display: "none" }}
                            onChange={(e) => {
                              void handleIterateFileSelect(e.target.files);
                              e.target.value = "";
                            }}
                          />
                          <span className="muted" style={{ fontSize: "0.8rem" }}>
                            Optional: upload or paste (Ctrl+V) screenshots for Visual Rework Agent analysis
                          </span>
                        </div>
                        {iterateScreenshots.length > 0 && (
                          <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
                            {iterateScreenshots.map((shot, idx) => (
                              <div
                                key={`${shot.filename}-${idx}`}
                                style={{
                                  position: "relative",
                                  border: "1px solid var(--border, #334155)",
                                  borderRadius: "6px",
                                  overflow: "hidden",
                                  width: "96px",
                                  height: "64px",
                                }}
                              >
                                <img
                                  src={shot.previewUrl}
                                  alt={shot.filename}
                                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                                />
                                <button
                                  type="button"
                                  aria-label={`Remove ${shot.filename}`}
                                  onClick={() =>
                                    setIterateScreenshots((prev) =>
                                      prev.filter((_, i) => i !== idx)
                                    )
                                  }
                                  style={{
                                    position: "absolute",
                                    top: "2px",
                                    right: "2px",
                                    background: "rgba(0,0,0,0.75)",
                                    color: "#fff",
                                    border: "none",
                                    borderRadius: "999px",
                                    width: "18px",
                                    height: "18px",
                                    fontSize: "11px",
                                    lineHeight: "18px",
                                    padding: 0,
                                    cursor: "pointer",
                                  }}
                                >
                                  ×
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                      <div className="row">
                        <button
                          type="button"
                          className="approve"
                          onClick={() => void handleIterateRun()}
                          disabled={busy || iterateInstruction.trim().length < 3}
                        >
                          {iterateScreenshots.length > 0
                            ? `Run Visual Rework (${iterateScreenshots.length} photo${iterateScreenshots.length > 1 ? "s" : ""})`
                            : "Apply Follow-Up Changes"}
                        </button>
                        <button
                          type="button"
                          className="secondary"
                          onClick={() => setShowIterateBox(false)}
                          disabled={busy}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}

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
                        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                          {t.status === "completed" && detail.status !== "running" && (
                            <button
                              type="button"
                              className="secondary"
                              style={{ padding: "2px 8px", fontSize: "11px" }}
                              onClick={() => void handleRollbackToTask(t.id, t.title, t.sequence + 1)}
                              disabled={busy}
                              title={`Roll back workspace files and reset subsequent tasks back to Step ${t.sequence + 1}`}
                            >
                              ↺ Revert to this step
                            </button>
                          )}
                          <span className={`badge ${t.status}`}>{t.status}</span>
                        </div>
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
                  {previewStatus?.available && (
                    <button
                      type="button"
                      className={`tab-btn ${activeTab === "preview" ? "active" : ""}`}
                      onClick={() => setActiveTab("preview")}
                    >
                      Live Preview 👁️
                    </button>
                  )}
                  <button
                    type="button"
                    className={`tab-btn ${activeTab === "git_diff" ? "active" : ""}`}
                    onClick={() => setActiveTab("git_diff")}
                  >
                    Git Diff
                    {diffData && diffData.files.length > 0 ? ` (${diffData.files.length})` : ""}
                  </button>
                </div>

                {activeTab === "preview" && previewStatus?.available ? (
                  <LivePreview
                    runId={detail.id}
                    entryPath={previewStatus.entry_path}
                    revisionKey={`${detail.tasks.length}-${detail.status}-${detail.artifacts.length}`}
                  />
                ) : activeTab === "artifacts" ? (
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
      )}

      {showGitHubModal && (
        <div className="modal-backdrop" onClick={() => !gitHubBusy && setShowGitHubModal(false)}>
          <div className="modal-card stack" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h2 style={{ margin: 0, fontSize: "18px" }}>Push Project to GitHub</h2>
              <button
                type="button"
                className="secondary"
                style={{ padding: "2px 8px", fontSize: "14px" }}
                onClick={() => !gitHubBusy && setShowGitHubModal(false)}
                disabled={gitHubBusy}
              >
                ✕
              </button>
            </div>
            <p className="muted" style={{ margin: "4px 0 12px", fontSize: "13px" }}>
              Push all commits and generated files from workspace{" "}
              <code>{detail?.id.slice(0, 8)}</code> to your remote GitHub repository.
            </p>

            <form onSubmit={handlePushToGitHub} className="stack">
              <div>
                <label style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}>
                  <strong>GitHub Repository URL *</strong>
                </label>
                <input
                  type="text"
                  placeholder="https://github.com/username/repository.git"
                  value={gitHubRepoUrl}
                  onChange={(e) => setGitHubRepoUrl(e.target.value)}
                  required
                  disabled={gitHubBusy}
                  style={{ width: "100%" }}
                />
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: "12px" }}>
                <div>
                  <label style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}>
                    <strong>Branch</strong>
                  </label>
                  <input
                    type="text"
                    placeholder="main"
                    value={gitHubBranch}
                    onChange={(e) => setGitHubBranch(e.target.value)}
                    disabled={gitHubBusy}
                    style={{ width: "100%" }}
                  />
                </div>
                <div>
                  <label style={{ display: "block", fontSize: "12px", marginBottom: "4px" }}>
                    <strong>Personal Access Token (PAT)</strong>
                  </label>
                  <input
                    type="password"
                    placeholder="ghp_... (or leave blank if set in .env)"
                    value={gitHubToken}
                    onChange={(e) => setGitHubToken(e.target.value)}
                    disabled={gitHubBusy}
                    style={{ width: "100%" }}
                  />
                </div>
              </div>

              <label style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "12px", cursor: "pointer" }}>
                <input
                  type="checkbox"
                  checked={gitHubForce}
                  onChange={(e) => setGitHubForce(e.target.checked)}
                  disabled={gitHubBusy}
                />
                <span>Force push (<code>--force</code>, overwrite remote branch history)</span>
              </label>

              {gitHubError && (
                <div className="alert danger" style={{ fontSize: "13px" }}>
                  {gitHubError}
                </div>
              )}
              {gitHubSuccess && (
                <div className="alert ok" style={{ fontSize: "13px" }}>
                  {gitHubSuccess}
                </div>
              )}

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "8px" }}>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => setShowGitHubModal(false)}
                  disabled={gitHubBusy}
                >
                  Close
                </button>
                <button
                  type="submit"
                  className="approve"
                  disabled={gitHubBusy || !gitHubRepoUrl.trim()}
                >
                  {gitHubBusy ? "Pushing..." : "Push to GitHub"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
