"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { LivePreview } from "@/components/LivePreview";
import {
  applyApprovedFixes,
  deleteRun,
  downloadWorkspaceUrl,
  gateNameForMode,
  getArtifactContent,
  getRunDiff,
  getRunFiles,
  iterateRun,
  resumeRun,
  rollbackRun,
  startRun,
  submitGateDecision,
  type ArtifactContent,
  type GateDecisionType,
  type PreviewStatus,
  type RunDetail,
  type RunDiff,
  type ScreenshotAttachment,
} from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";
import type { RunViewConfig } from "@/lib/workspace-profiles";
import { AdaptiveDecisionsCard } from "./AdaptiveDecisionsCard";
import { ArtifactsPanel } from "./ArtifactsPanel";
import { ExecutionTelemetryCard } from "./ExecutionTelemetryCard";
import { GateApprovalBanner } from "./GateApprovalBanner";
import { GitDiffPanel } from "./GitDiffPanel";
import { IteratePanel } from "./IteratePanel";
import { RunProgressPanel } from "./RunProgressPanel";
import { RunTaskTimeline } from "./RunTaskTimeline";

export type DetailTab = "artifacts" | "preview" | "git_diff";

export interface RunInspectorProps {
  detail: RunDetail;
  previewStatus: PreviewStatus | null;
  busy: boolean;
  setBusy: (b: boolean) => void;
  setError: (msg: string | null) => void;
  onRefresh: () => Promise<void>;
  onClearView: () => void;
  onDeleted: () => void | Promise<void>;
  onOpenDocker?: () => void;
  onOpenGitHubPush?: () => void;
  activeTab?: DetailTab;
  onActiveTabChange?: (t: DetailTab) => void;
  runViewConfig?: RunViewConfig;
}

function defaultDetailTabFromConfig(config?: RunViewConfig): DetailTab {
  if (!config) return "artifacts";
  if (config.defaultTab === "diff") return "git_diff";
  if (config.defaultTab === "preview") return "preview";
  return "artifacts";
}

export function RunInspector({
  detail,
  previewStatus,
  busy,
  setBusy,
  setError,
  onRefresh,
  onClearView,
  onDeleted,
  onOpenDocker,
  onOpenGitHubPush,
  activeTab: controlledTab,
  onActiveTabChange,
  runViewConfig,
}: RunInspectorProps) {
  const { provider, llmOverrides } = useLlmSettings();

  const [internalTab, setInternalTab] = useState<DetailTab>(() =>
    defaultDetailTabFromConfig(runViewConfig)
  );
  const currentTab = controlledTab ?? internalTab;
  const setCurrentTab = useCallback(
    (next: DetailTab) => {
      if (onActiveTabChange) onActiveTabChange(next);
      else setInternalTab(next);
    },
    [onActiveTabChange]
  );

  const [selectedArtifact, setSelectedArtifact] = useState<ArtifactContent | null>(null);
  const [diffData, setDiffData] = useState<RunDiff | null>(null);
  const [diffLoading, setDiffLoading] = useState(false);
  const [diffError, setDiffError] = useState<string | null>(null);
  const [showIterateBox, setShowIterateBox] = useState(false);
  const [exportStatus, setExportStatus] = useState<string | null>(null);

  // Note: runViewConfig?.showDatabaseTab is reserved for Phase 2/3 Database tab integration.
  const showArtifactsTab = runViewConfig ? runViewConfig.showArtifactsTab : true;
  const showPreviewTab =
    (runViewConfig ? runViewConfig.showPreviewTab : true) && Boolean(previewStatus?.available);
  const showDiffTab = runViewConfig ? runViewConfig.showDiffTab : true;
  const showIterateTab = runViewConfig ? runViewConfig.showIterateTab : true;
  const showGitHubPush =
    (runViewConfig ? runViewConfig.showGitHubPush : true) && Boolean(onOpenGitHubPush);
  const showDockerExport =
    (runViewConfig ? runViewConfig.showDockerExport : true) && Boolean(onOpenDocker);
  const showCheckpointsTab = runViewConfig ? runViewConfig.showCheckpointsTab : true;

  const visibleTabs = useMemo<DetailTab[]>(() => {
    const list: DetailTab[] = [];
    if (showArtifactsTab) list.push("artifacts");
    if (showPreviewTab) list.push("preview");
    if (showDiffTab) list.push("git_diff");
    return list;
  }, [showArtifactsTab, showPreviewTab, showDiffTab]);

  const effectiveTab: DetailTab | null = visibleTabs.includes(currentTab)
    ? currentTab
    : visibleTabs[0] ?? null;

  const refreshDiff = useCallback(async (runId: string) => {
    setDiffLoading(true);
    setDiffError(null);
    try {
      const d = await getRunDiff(runId);
      setDiffData(d);
    } catch (err) {
      setDiffError(err instanceof Error ? err.message : "Failed to load Git diff");
    } finally {
      setDiffLoading(false);
    }
  }, []);

  // Reset per-run state when switching runs.
  useEffect(() => {
    setSelectedArtifact(null);
    setDiffData(null);
    setDiffError(null);
    setShowIterateBox(false);
    setExportStatus(null);
  }, [detail.id]);

  // Auto-open the first artifact when switching to a run that has artifacts.
  useEffect(() => {
    if (detail.artifacts.length === 0) return;
    if (selectedArtifact && selectedArtifact.run_id === detail.id) return;
    const first = detail.artifacts[0];
    void getArtifactContent(detail.id, first.id)
      .then((content) => setSelectedArtifact(content))
      .catch(() => {
        // leave blank if file was removed on disk
      });
  }, [detail, selectedArtifact]);

  // Replicate refreshDetail -> refreshDiff for ingest_existing runs (including polling updates).
  useEffect(() => {
    if (detail.mode === "ingest_existing") {
      void refreshDiff(detail.id);
    }
  }, [detail, refreshDiff]);

  // Load diff whenever switching to the Git Diff tab.
  useEffect(() => {
    if (effectiveTab === "git_diff") {
      void refreshDiff(detail.id);
    }
  }, [effectiveTab, detail.id, refreshDiff]);

  const canApplyFixes = useMemo(() => {
    if (detail.mode !== "ingest_existing") return false;
    if (detail.status !== "completed" && detail.status !== "failed") return false;
    const hasTasksDoc = detail.artifacts.some((a) => a.name === "tasks");
    const gapDecisions = detail.gate_decisions.filter((g) => g.gate_name === "gap_review");
    const latestGap = gapDecisions[gapDecisions.length - 1];
    return hasTasksDoc && latestGap?.decision === "approved";
  }, [detail]);

  async function handleStartOrResume(action: "start" | "resume") {
    setError(null);
    setBusy(true);
    try {
      if (action === "start") await startRun(detail.id, provider, llmOverrides);
      else await resumeRun(detail.id, provider, llmOverrides);
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not ${action} run`);
    } finally {
      setBusy(false);
    }
  }

  async function handleApplyFixes() {
    setError(null);
    setBusy(true);
    try {
      await applyApprovedFixes(detail.id, provider, undefined, llmOverrides);
      setCurrentTab("git_diff");
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply approved fixes");
    } finally {
      setBusy(false);
    }
  }

  async function handleIterate(
    instruction: string,
    screenshots: ScreenshotAttachment[]
  ): Promise<boolean> {
    const text = instruction.trim();
    if (text.length < 3) {
      setError("Please describe the feature or modification you want to apply.");
      return false;
    }
    setError(null);
    setBusy(true);
    try {
      await iterateRun(
        detail.id,
        text,
        provider,
        undefined,
        llmOverrides,
        screenshots.length > 0 ? screenshots : null
      );
      setShowIterateBox(false);
      await onRefresh();
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply follow-up changes");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function handleGate(decision: GateDecisionType, comment: string): Promise<boolean> {
    if (decision === "changes_requested" && !comment.trim()) {
      setError("Please enter a reviewer comment describing the changes you want.");
      return false;
    }
    setError(null);
    setBusy(true);
    try {
      const gateName = gateNameForMode(detail.mode);
      await submitGateDecision(detail.id, {
        gate_name: gateName,
        decision,
        comment: comment.trim() || null,
        decided_by: "web-ui",
      });
      await resumeRun(detail.id, provider, llmOverrides);
      await onRefresh();
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit gate decision");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function handleRollbackToTask(taskId: string, taskTitle: string, stepNumber: number) {
    const ok = window.confirm(
      `Roll back project to Step ${stepNumber} (${taskTitle})?\n\n` +
        `This will revert all workspace files to this checkpoint and reset subsequent tasks to pending.`
    );
    if (!ok) return;

    setError(null);
    setBusy(true);
    try {
      await rollbackRun(detail.id, { task_id: taskId });
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rollback failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveToFolder() {
    setError(null);
    setExportStatus(null);
    const picker = (
      window as unknown as {
        showDirectoryPicker?: () => Promise<FileSystemDirectoryHandle>;
      }
    ).showDirectoryPicker;
    if (!picker) {
      setError("Direct folder saving requires Chrome or Edge on desktop. Use Download .zip instead.");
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

  async function handleDeleteRun() {
    const confirmed = window.confirm(
      `Delete run "${detail.project_name}" (${detail.id.slice(0, 8)}) and its workspace files?`
    );
    if (!confirmed) return;
    setError(null);
    setBusy(true);
    try {
      await deleteRun(detail.id);
      await onDeleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete run");
    } finally {
      setBusy(false);
    }
  }

  async function handleSelectArtifact(artifactId: string) {
    setError(null);
    try {
      const content = await getArtifactContent(detail.id, artifactId);
      setSelectedArtifact(content);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not read artifact");
    }
  }

  async function handleViewTestReport() {
    const reportArt =
      (diffData?.test_report_artifact_id &&
        detail.artifacts.find((a) => a.id === diffData.test_report_artifact_id)) ||
      [...detail.artifacts].reverse().find((a) => a.name === "test_report");
    if (!reportArt) return;
    setCurrentTab("artifacts");
    await handleSelectArtifact(reportArt.id);
  }

  return (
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
              <button
                type="button"
                onClick={() => void handleStartOrResume("start")}
                disabled={busy}
              >
                Start
              </button>
            )}
            {canApplyFixes && (
              <button
                type="button"
                className="approve"
                onClick={() => void handleApplyFixes()}
                disabled={busy}
                title="Create disposable working copy, run baseline pytest, apply approved plan, and verify"
              >
                Apply Approved Fix Plan
              </button>
            )}
            {detail.status === "failed" && (
              <button
                type="button"
                onClick={() => void handleStartOrResume("resume")}
                disabled={busy}
              >
                Retry Failed Step
              </button>
            )}
            {showIterateTab &&
              (detail.status === "completed" || detail.status === "failed") &&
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
                {showGitHubPush && (
                  <button
                    type="button"
                    className="secondary"
                    onClick={onOpenGitHubPush}
                    disabled={busy}
                    title="Link and push workspace commits directly to a remote GitHub repository"
                  >
                    Push to GitHub...
                  </button>
                )}
                <a className="btn-link secondary" href={downloadWorkspaceUrl(detail.id)} download>
                  Download .zip
                </a>
                {showDockerExport && (
                  <button type="button" className="secondary" onClick={onOpenDocker}>
                    Docker Desktop
                  </button>
                )}
              </>
            )}
            {detail.status !== "running" && (
              <>
                <button
                  type="button"
                  className="secondary"
                  onClick={onClearView}
                  disabled={busy}
                  title="Clear this run from the screen without deleting it"
                >
                  Clear View
                </button>
                <button
                  type="button"
                  className="danger"
                  onClick={() => void handleDeleteRun()}
                  disabled={busy}
                >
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
          <strong>Tokens:</strong> {detail.prompt_tokens} in / {detail.completion_tokens} out ·{" "}
          <strong>Estimated cost:</strong> ${detail.estimated_cost_usd}
        </div>

        <RunProgressPanel detail={detail} />

        {showIterateTab && showIterateBox && (
          <IteratePanel
            detail={detail}
            busy={busy}
            onSubmit={handleIterate}
            onCancel={() => setShowIterateBox(false)}
          />
        )}

        {detail.status === "awaiting_approval" && (
          <GateApprovalBanner
            gateName={gateNameForMode(detail.mode)}
            busy={busy}
            onDecision={handleGate}
          />
        )}
      </div>

      <RunTaskTimeline
        detail={detail}
        busy={busy}
        allowRollback={showCheckpointsTab}
        onRollback={(taskId, title, step) => void handleRollbackToTask(taskId, title, step)}
      />

      <AdaptiveDecisionsCard
        runId={detail.id}
        revisionKey={`${detail.tasks.length}-${detail.status}`}
      />

      <ExecutionTelemetryCard
        runId={detail.id}
        revisionKey={`${detail.tasks.length}-${detail.status}-${detail.artifacts.length}`}
      />

      {visibleTabs.length > 0 && effectiveTab && (
        <div className="card">
          <div className="tab-bar" role="tablist" aria-label="Run inspection views">
            {showArtifactsTab && (
              <button
                id="run-tab-artifacts"
                type="button"
                role="tab"
                aria-selected={effectiveTab === "artifacts"}
                aria-controls="run-tabpanel-artifacts"
                className={`tab-btn ${effectiveTab === "artifacts" ? "active" : ""}`}
                onClick={() => setCurrentTab("artifacts")}
              >
                Artifacts ({detail.artifacts.length})
              </button>
            )}
            {showPreviewTab && (
              <button
                id="run-tab-preview"
                type="button"
                role="tab"
                aria-selected={effectiveTab === "preview"}
                aria-controls="run-tabpanel-preview"
                className={`tab-btn ${effectiveTab === "preview" ? "active" : ""}`}
                onClick={() => setCurrentTab("preview")}
              >
                Live Preview 👁️
              </button>
            )}
            {showDiffTab && (
              <button
                id="run-tab-git_diff"
                type="button"
                role="tab"
                aria-selected={effectiveTab === "git_diff"}
                aria-controls="run-tabpanel-git_diff"
                className={`tab-btn ${effectiveTab === "git_diff" ? "active" : ""}`}
                onClick={() => setCurrentTab("git_diff")}
              >
                Git Diff
                {diffData && diffData.files.length > 0 ? ` (${diffData.files.length})` : ""}
              </button>
            )}
          </div>

          <div
            id={`run-tabpanel-${effectiveTab}`}
            role="tabpanel"
            aria-labelledby={`run-tab-${effectiveTab}`}
          >
            {effectiveTab === "preview" && previewStatus?.available ? (
              <LivePreview
                runId={detail.id}
                entryPath={previewStatus.entry_path}
                revisionKey={`${detail.tasks.length}-${detail.status}-${detail.artifacts.length}`}
              />
            ) : effectiveTab === "artifacts" ? (
              <ArtifactsPanel
                detail={detail}
                selectedArtifact={selectedArtifact}
                onSelectArtifact={(id) => void handleSelectArtifact(id)}
              />
            ) : (
              <GitDiffPanel
                detail={detail}
                diffData={diffData}
                diffLoading={diffLoading}
                diffError={diffError}
                canApplyFixes={canApplyFixes}
                busy={busy}
                onApplyFixes={() => void handleApplyFixes()}
                onViewTestReport={() => void handleViewTestReport()}
              />
            )}
          </div>
        </div>
      )}
    </>
  );
}
