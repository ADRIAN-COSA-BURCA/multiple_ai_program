"use client";

import { useEffect, useMemo, useState } from "react";
import type { DiffFileItem, RunDetail, RunDiff } from "@/lib/api";

export interface GitDiffPanelProps {
  detail: RunDetail;
  diffData: RunDiff | null;
  diffLoading: boolean;
  diffError: string | null;
  canApplyFixes: boolean;
  busy: boolean;
  onApplyFixes: () => void;
  onViewTestReport: () => void;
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

export function GitDiffPanel({
  detail,
  diffData,
  diffLoading,
  diffError,
  canApplyFixes,
  busy,
  onApplyFixes,
  onViewTestReport,
}: GitDiffPanelProps) {
  const [selectedDiffPath, setSelectedDiffPath] = useState<string | null>(null);
  const [patchCopied, setPatchCopied] = useState(false);

  useEffect(() => {
    setSelectedDiffPath(null);
  }, [detail.id]);

  useEffect(() => {
    if (!diffData) return;
    setSelectedDiffPath((prev) =>
      prev && diffData.files.some((f) => f.path === prev) ? prev : diffData.files[0]?.path || null
    );
  }, [diffData]);

  const selectedDiffFile: DiffFileItem | null = useMemo(() => {
    if (!diffData || diffData.files.length === 0) return null;
    return diffData.files.find((f) => f.path === selectedDiffPath) || diffData.files[0] || null;
  }, [diffData, selectedDiffPath]);

  async function handleCopyPatch() {
    if (!diffData?.patch) return;
    await navigator.clipboard.writeText(diffData.patch);
    setPatchCopied(true);
    setTimeout(() => setPatchCopied(false), 1500);
  }

  function handleDownloadPatch() {
    if (!diffData?.patch) return;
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

  return (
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
            Approve a fix plan to create a working copy. Audit-only ingestion leaves the imported
            repository untouched until you explicitly apply an approved fix plan.
          </div>
          {diffData?.error && <div className="error-box">{diffData.error}</div>}
          {canApplyFixes && (
            <div>
              <button type="button" className="approve" onClick={onApplyFixes} disabled={busy}>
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
                · Comparing baseline (<code>{diffData.baseline_commit || "base"}</code>) → working
                copy (<code>{diffData.working_commit || "HEAD"}</code>)
              </div>
            </div>
            <div className="row">
              <button
                type="button"
                className="secondary"
                onClick={() => void handleCopyPatch()}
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
              <strong style={{ fontSize: 12, letterSpacing: "0.04em" }}>VERIFICATION</strong>
              {(diffData.test_report_artifact_id ||
                detail.artifacts.some((a) => a.name === "test_report")) && (
                <button type="button" className="secondary" onClick={onViewTestReport}>
                  View test report
                </button>
              )}
            </div>
            <div className="verification-grid">
              <div>
                <span className="muted">Baseline: </span>
                <strong>{formatSuiteVerdict(diffData.baseline_test, "Not recorded")}</strong>
              </div>
              <div>
                <span className="muted">After fix: </span>
                <strong>{formatSuiteVerdict(diffData.final_test, "Not recorded")}</strong>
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
              No changes detected between the recorded Git baseline and the working copy.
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
                    aria-current={selectedDiffFile?.path === file.path ? "true" : undefined}
                    onClick={() => setSelectedDiffPath(file.path)}
                  >
                    <div className="space-between">
                      <span>
                        {file.path}
                        {file.is_test && <span className="badge test-flag">TEST FILE</span>}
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
                  {diffData.files.length} file(s) changed (+{diffData.total_additions} −
                  {diffData.total_deletions}) ·{" "}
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
                        <span style={{ color: "#86efac" }}>+{selectedDiffFile.additions}</span>{" "}
                        <span style={{ color: "#fca5a5" }}>−{selectedDiffFile.deletions}</span>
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
                                  <td className="diff-lineno">{ln.old_lineno ?? ""}</td>
                                  <td className="diff-lineno">{ln.new_lineno ?? ""}</td>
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
  );
}
