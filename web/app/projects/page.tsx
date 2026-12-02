"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { TopNav } from "@/components/layout/TopNav";
import { RunList } from "@/components/runs/RunList";
import { deleteRun, listRuns, type RunSummary } from "@/lib/api";
import {
  BUILD_PROFILES,
  WORKSPACE_PROFILES,
  resolveProfileForRun,
  type WorkspaceProfileId,
} from "@/lib/workspace-profiles";

type ProfileFilter = "all" | WorkspaceProfileId;

const PROFILE_FILTERS: Array<{ id: ProfileFilter; label: string }> = [
  { id: "all", label: "All Workspaces" },
  { id: "static-web", label: "Static Web" },
  { id: "dynamic-web", label: "Full-Stack App" },
  { id: "backend-api", label: "Backend API" },
  { id: "mobile-app", label: "Mobile App" },
  { id: "repo-refactor", label: "Refactor" },
];

export default function ProjectsPage() {
  const router = useRouter();
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [profileFilter, setProfileFilter] = useState<ProfileFilter>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadRuns = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listRuns();
      setRuns(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load projects");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRuns();
  }, [loadRuns]);

  const scopedRuns = useMemo(() => {
    if (profileFilter === "all") return runs;
    return runs.filter((r) => resolveProfileForRun(r).id === profileFilter);
  }, [runs, profileFilter]);

  async function handleDelete(run: RunSummary) {
    const ok = window.confirm(
      `Delete project "${run.project_name}" (${run.id.slice(0, 8)}) and its workspace files?`
    );
    if (!ok) return;
    setError(null);
    try {
      await deleteRun(run.id);
      await loadRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete project");
    }
  }

  return (
    <>
      <TopNav
        actions={
          <button type="button" className="secondary" onClick={() => void loadRuns()}>
            Refresh
          </button>
        }
      />

      <main style={{ maxWidth: 1200, margin: "0 auto", padding: "20px 24px" }} className="stack">
        <div className="card space-between" style={{ flexWrap: "wrap", gap: 12 }}>
          <div>
            <h2 style={{ margin: 0 }}>My Projects</h2>
            <div className="muted" style={{ marginTop: 4 }}>
              Inspect generated code, live previews, diffs, and approval gates across all your
              workspaces.
            </div>
          </div>
          <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
            {BUILD_PROFILES.map((p) => (
              <Link key={p.id} href={p.route} className="btn-link secondary">
                {p.icon} New {p.shortTitle}
              </Link>
            ))}
          </div>
        </div>

        <div className="row" role="group" aria-label="Filter by workspace profile">
          {PROFILE_FILTERS.map((pf) => (
            <button
              key={pf.id}
              type="button"
              className={`chip ${profileFilter === pf.id ? "active" : ""}`}
              aria-pressed={profileFilter === pf.id}
              onClick={() => setProfileFilter(pf.id)}
            >
              {pf.label}
              {pf.id !== "all"
                ? ` (${runs.filter((r) => resolveProfileForRun(r).id === pf.id).length})`
                : ` (${runs.length})`}
            </button>
          ))}
        </div>

        {error && <div className="error-box">{error}</div>}

        {loading && runs.length === 0 ? (
          <div className="card muted">Loading your projects...</div>
        ) : scopedRuns.length === 0 ? (
          <div className="card stack" style={{ gap: 10, padding: 24, textAlign: "center" }}>
            <h3 style={{ margin: 0 }}>No projects in this workspace yet</h3>
            <p className="muted" style={{ margin: 0 }}>
              {profileFilter === "all"
                ? "Start your first project from the Launcher Hub."
                : `Launch a new ${WORKSPACE_PROFILES[profileFilter].title} project to see it here.`}
            </p>
            <div style={{ display: "flex", justifyContent: "center", gap: 10, marginTop: 6 }}>
              <Link
                href={profileFilter === "all" ? "/" : WORKSPACE_PROFILES[profileFilter].route}
                className="btn-link approve"
              >
                {profileFilter === "all"
                  ? "Open Launcher Hub"
                  : `Create ${WORKSPACE_PROFILES[profileFilter].shortTitle}`}
              </Link>
            </div>
          </div>
        ) : (
          <RunList
            runs={scopedRuns}
            selectedId={null}
            onSelect={(id) => router.push(`/projects/${id}`)}
            onDelete={(run) => void handleDelete(run)}
            showProfileTags
          />
        )}
      </main>
    </>
  );
}
