"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { TopNav } from "@/components/layout/TopNav";
import { listRuns, type RunSummary } from "@/lib/api";
import { useSession } from "@/lib/session";
import {
  BUILD_PROFILES,
  TOOL_PROFILES,
  WORKSPACE_PROFILES,
  resolveProfileForRun,
} from "@/lib/workspace-profiles";
import "./launcher.css";

export function LauncherHub() {
  const { canAccessAdmin } = useSession();
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [loadingRuns, setLoadingRuns] = useState(true);

  useEffect(() => {
    let active = true;
    void listRuns()
      .then((data) => {
        if (active) setRuns(data);
      })
      .catch(() => {
        // ignore — TopNav health pill surfaces API status
      })
      .finally(() => {
        if (active) setLoadingRuns(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const stats = useMemo(() => {
    const running = runs.filter((r) => r.status === "running").length;
    const gates = runs.filter((r) => r.status === "awaiting_approval").length;
    return { total: runs.length, running, gates };
  }, [runs]);

  const recentRuns = useMemo(() => runs.slice(0, 6), [runs]);
  const masterProfile = WORKSPACE_PROFILES.master;

  return (
    <>
      <TopNav />

      <main className="ws-launcher-main">
        {/* Hero */}
        <section className="ws-launcher-hero">
          <div>
            <h2>What would you like to engineer today?</h2>
            <p>
              Choose a purpose-built workspace to design, generate, audit, or refactor your
              software with multi-agent verification and human approval gates.
            </p>
          </div>
          <div className="ws-launcher-stats" aria-label="Workspace statistics">
            <div className="ws-stat-pill">
              <span className="ws-stat-value">{stats.total}</span>
              <span className="ws-stat-label">Total Projects</span>
            </div>
            <div className="ws-stat-pill">
              <span className="ws-stat-value" style={{ color: "var(--accent)" }}>
                {stats.running}
              </span>
              <span className="ws-stat-label">Running Now</span>
            </div>
            <div className="ws-stat-pill">
              <span className="ws-stat-value" style={{ color: "var(--warn)" }}>
                {stats.gates}
              </span>
              <span className="ws-stat-label">Awaiting Gate</span>
            </div>
          </div>
        </section>

        {/* Build Workspaces */}
        <section aria-labelledby="launcher-build-heading">
          <div className="ws-section-head">
            <h3 id="launcher-build-heading">Start a New Build</h3>
            <span className="muted" style={{ fontSize: 12.5 }}>
              Scoped studios tailored to each target architecture
            </span>
          </div>
          <div className="ws-grid-4">
            {BUILD_PROFILES.map((p) => (
              <Link
                key={p.id}
                href={p.route}
                className="ws-profile-card"
                style={{ borderTopColor: p.accentHex }}
              >
                <div className="ws-profile-top">
                  <span className="ws-profile-icon" aria-hidden="true">
                    {p.icon}
                  </span>
                  <span className="badge" style={{ borderColor: p.accentHex }}>
                    {p.badge}
                  </span>
                </div>
                <h4 className="ws-profile-title">{p.title}</h4>
                <p className="ws-profile-desc">{p.description}</p>
                <div className="ws-profile-tags">
                  {p.highlights.map((h) => (
                    <span key={h} className="ws-profile-tag">
                      {h}
                    </span>
                  ))}
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Engineering Tools */}
        <section aria-labelledby="launcher-tools-heading">
          <div className="ws-section-head">
            <h3 id="launcher-tools-heading">Engineering Tools</h3>
            <span className="muted" style={{ fontSize: 12.5 }}>
              Standalone schema design, repository refactoring &amp; code auditing
            </span>
          </div>
          <div className="ws-grid-3">
            {TOOL_PROFILES.map((p) => (
              <Link
                key={p.id}
                href={p.route}
                className="ws-profile-card"
                style={{ borderTopColor: p.accentHex }}
              >
                <div className="ws-profile-top">
                  <span className="ws-profile-icon" aria-hidden="true">
                    {p.icon}
                  </span>
                  <span className="badge" style={{ borderColor: p.accentHex }}>
                    {p.badge}
                  </span>
                </div>
                <h4 className="ws-profile-title">{p.title}</h4>
                <p className="ws-profile-desc">{p.description}</p>
                <div className="ws-profile-tags">
                  {p.highlights.map((h) => (
                    <span key={h} className="ws-profile-tag">
                      {h}
                    </span>
                  ))}
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Recent Projects */}
        <section aria-labelledby="launcher-recent-heading">
          <div className="ws-section-head">
            <h3 id="launcher-recent-heading">Recent Projects</h3>
            <Link href="/projects" className="btn-link secondary" style={{ fontSize: 12.5 }}>
              View All Projects ({runs.length}) →
            </Link>
          </div>

          {loadingRuns ? (
            <div className="card muted">Loading recent projects...</div>
          ) : recentRuns.length === 0 ? (
            <div className="card muted">
              No projects yet. Select any build studio above to launch your first multi-agent run.
            </div>
          ) : (
            <div className="ws-recent-grid">
              {recentRuns.map((run) => {
                const profile = resolveProfileForRun(run);
                return (
                  <Link key={run.id} href={`/projects/${run.id}`} className="ws-recent-card">
                    <div className="space-between" style={{ gap: 8 }}>
                      <strong
                        style={{
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                      >
                        {run.project_name}
                      </strong>
                      <span className={`badge ${run.status}`}>{run.status}</span>
                    </div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      {profile.icon} {profile.shortTitle} ·{" "}
                      {(run.prompt_tokens + run.completion_tokens).toLocaleString()} tok · $
                      {run.estimated_cost_usd}
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </section>

        {/* Admin Operations Banner */}
        {canAccessAdmin && (
          <section className="ws-admin-banner" aria-label="Admin Master Control Plane">
            <div style={{ minWidth: 0 }}>
              <div className="row" style={{ gap: 8, alignItems: "center" }}>
                <span aria-hidden="true" style={{ fontSize: 20 }}>
                  {masterProfile.icon}
                </span>
                <strong>{masterProfile.title}</strong>
                <span className="badge" style={{ borderColor: masterProfile.accentHex }}>
                  {masterProfile.badge}
                </span>
              </div>
              <div className="muted" style={{ fontSize: 13, marginTop: 4 }}>
                {masterProfile.description}
              </div>
            </div>
            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              <Link href="/admin/agents" className="btn-link secondary">
                🤖 Agent Workforce
              </Link>
              <Link href="/admin/docker" className="btn-link secondary">
                🐳 Docker Fleet
              </Link>
              <Link href="/admin/vault" className="btn-link secondary">
                📦 Asset Vault
              </Link>
              <Link href="/admin/settings" className="btn-link secondary">
                ⚙️ Settings
              </Link>
              <Link href={masterProfile.route} className="btn-link approve">
                Open Master Dashboard →
              </Link>
            </div>
          </section>
        )}
      </main>
    </>
  );
}
