"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { LlmSettingsBar } from "@/components/layout/LlmSettingsBar";
import { TopNav } from "@/components/layout/TopNav";
import { GitHubPushModal } from "@/components/runs/GitHubPushModal";
import { RunInspector } from "@/components/runs/RunInspector";
import { getPreviewStatus, getRun, type PreviewStatus, type RunDetail } from "@/lib/api";
import { resolveProfileForRun } from "@/lib/workspace-profiles";

export default function ProjectDetailPage() {
  const params = useParams<{ id?: string }>();
  const router = useRouter();
  const runId = typeof params?.id === "string" ? params.id : "";

  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [previewStatus, setPreviewStatus] = useState<PreviewStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showGitHubModal, setShowGitHubModal] = useState(false);

  const refreshDetail = useCallback(async () => {
    if (!runId) return;
    try {
      const data = await getRun(runId);
      setDetail(data);
      try {
        setPreviewStatus(await getPreviewStatus(runId));
      } catch {
        setPreviewStatus(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project details");
    } finally {
      setLoading(false);
    }
  }, [runId]);

  useEffect(() => {
    setLoading(true);
    void refreshDetail();
  }, [refreshDetail]);

  // Auto-poll every 2 seconds while running.
  useEffect(() => {
    if (!runId || detail?.status !== "running") return;
    const timer = setInterval(() => {
      void refreshDetail();
    }, 2000);
    return () => clearInterval(timer);
  }, [runId, detail?.status, refreshDetail]);

  const profile = detail ? resolveProfileForRun(detail) : null;

  return (
    <>
      <TopNav
        actions={
          <div className="row" style={{ gap: 6 }}>
            <Link href="/projects" className="btn-link secondary">
              ← All Projects
            </Link>
            <button type="button" className="secondary" onClick={() => void refreshDetail()}>
              Refresh
            </button>
          </div>
        }
      />

      <main style={{ maxWidth: 1400, margin: "0 auto", padding: "18px 24px" }} className="stack">
        <LlmSettingsBar />

        {profile && (
          <div className="row" style={{ gap: 8, alignItems: "center" }}>
            <span className="badge" style={{ borderColor: profile.accentHex }}>
              {profile.icon} {profile.title}
            </span>
            <Link href={profile.route} className="muted" style={{ fontSize: 12.5 }}>
              + New {profile.shortTitle}
            </Link>
          </div>
        )}

        {error && <div className="error-box">{error}</div>}

        {loading && !detail ? (
          <div className="card muted">Loading project workspace...</div>
        ) : !detail ? (
          <div className="card stack" style={{ gap: 10 }}>
            <h2 style={{ margin: 0 }}>Project Not Found</h2>
            <p className="muted" style={{ margin: 0 }}>
              Could not find project run <code>{runId}</code>.
            </p>
            <div>
              <Link href="/projects" className="btn-link approve">
                Return to My Projects
              </Link>
            </div>
          </div>
        ) : (
          <RunInspector
            detail={detail}
            previewStatus={previewStatus}
            busy={busy}
            setBusy={setBusy}
            setError={setError}
            onRefresh={refreshDetail}
            onClearView={() => router.push("/projects")}
            onDeleted={() => router.push("/projects")}
            onOpenDocker={() => router.push(`/admin/docker?runId=${encodeURIComponent(detail.id)}`)}
            onOpenGitHubPush={() => setShowGitHubModal(true)}
            runViewConfig={profile?.runViewConfig}
          />
        )}
      </main>

      <GitHubPushModal
        open={showGitHubModal}
        runId={detail?.id ?? null}
        onClose={() => setShowGitHubModal(false)}
      />
    </>
  );
}
