"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { AdminShell } from "@/components/layout/AdminShell";
import { TopNav } from "@/components/layout/TopNav";
import {
  getAgentProfileDetail,
  getCapabilityCatalogue,
  listAgentProfiles,
  matchCapabilities,
  type CapabilityCatalogueResponse,
  type CapabilityMatchResult,
  type CapabilityProfileDetail,
  type CapabilityProfileSummary,
} from "@/lib/agents-api";

type SourceFilter = "all" | "builtin_specialist" | "builtin_role";

const MATCH_PRESETS: Array<{ label: string; prompt: string; files: string; workspace: string }> = [
  {
    label: "Python FastAPI + SQL",
    prompt: "Build a FastAPI microservice with SQLAlchemy 2.0 models, Alembic migrations, and pytest tests.",
    files: "backend/app/main.py, backend/db/schema.sql",
    workspace: "backend-api",
  },
  {
    label: "Rust / Actix (Gap Test)",
    prompt: "Build a high-throughput Rust microservice using Actix-web, Tokio async runtime, and Cargo.toml workspace.",
    files: "src/main.rs, Cargo.toml",
    workspace: "backend-api",
  },
  {
    label: "Solidity Web3 (Gap Test)",
    prompt: "Create an ERC-721 Solidity smart contract with Hardhat tests and ethers.js minting scripts.",
    files: "contracts/Token.sol",
    workspace: "",
  },
  {
    label: "React / Next.js UI",
    prompt: "Create a responsive Next.js dashboard with TypeScript TSX components and Tailwind styling.",
    files: "web/app/page.tsx",
    workspace: "dynamic-web",
  },
];

export default function AdminAgentsPage() {
  const [catalogue, setCatalogue] = useState<CapabilityCatalogueResponse | null>(null);
  const [profiles, setProfiles] = useState<CapabilityProfileSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<CapabilityProfileDetail | null>(null);
  const [sourceFilter, setSourceFilter] = useState<SourceFilter>("all");
  const [domainFilter, setDomainFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Matcher sandbox state
  const [matchPrompt, setMatchPrompt] = useState(MATCH_PRESETS[0].prompt);
  const [matchFiles, setMatchFiles] = useState(MATCH_PRESETS[0].files);
  const [matchWorkspace, setMatchWorkspace] = useState(MATCH_PRESETS[0].workspace);
  const [matching, setMatching] = useState(false);
  const [matchResult, setMatchResult] = useState<CapabilityMatchResult | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cat, list] = await Promise.all([getCapabilityCatalogue(), listAgentProfiles()]);
      setCatalogue(cat);
      setProfiles(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load agent workforce catalogue.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const filteredProfiles = useMemo(() => {
    return profiles.filter((p) => {
      if (sourceFilter !== "all" && p.source !== sourceFilter) return false;
      if (domainFilter !== "all" && p.domain !== domainFilter) return false;
      return true;
    });
  }, [profiles, sourceFilter, domainFilter]);

  async function handleRunMatch(e: React.FormEvent) {
    e.preventDefault();
    if (!matchPrompt.trim()) return;
    setError(null);
    setMatching(true);
    try {
      const files = matchFiles
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await matchCapabilities({
        prompt: matchPrompt.trim(),
        files,
        workspace_profile: matchWorkspace || null,
      });
      setMatchResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Capability matching failed.");
    } finally {
      setMatching(false);
    }
  }

  async function handleInspectProfile(profileKey: string) {
    setError(null);
    try {
      setSelectedDetail(await getAgentProfileDetail(profileKey));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load profile details.");
    }
  }

  return (
    <>
      <TopNav />
      <AdminShell
        title="Agent Workforce & Capability Engine (AAIE Stage 1)"
        subtitle="Inspect all built-in specialist packs and pipeline roles, and test zero-token capability matching & gap detection."
        actions={
          <button type="button" className="secondary" onClick={() => void loadData()}>
            Refresh
          </button>
        }
      >
        {error && <div className="error-box">{error}</div>}

        {/* AAIE Runtime Status Strip */}
        {catalogue && (
          <section
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))",
              gap: 12,
            }}
          >
            <div className="card">
              <div className="muted" style={{ fontSize: 12 }}>
                Built-in Specialists
              </div>
              <strong style={{ fontSize: 22 }}>{catalogue.builtin_specialists_count}</strong>
            </div>
            <div className="card">
              <div className="muted" style={{ fontSize: 12 }}>
                Pipeline Agent Roles
              </div>
              <strong style={{ fontSize: 22 }}>{catalogue.builtin_roles_count}</strong>
            </div>
            <div className="card">
              <div className="muted" style={{ fontSize: 12 }}>
                Dynamic Profiles (Stage 2)
              </div>
              <strong style={{ fontSize: 22 }}>{catalogue.dynamic_profiles_count}</strong>
            </div>
            <div className="card">
              <div className="muted" style={{ fontSize: 12 }}>
                Adaptive Engine Mode
              </div>
              <strong style={{ fontSize: 15 }}>
                {catalogue.config.enabled ? catalogue.config.mode.toUpperCase() : "OFF (Safe Default)"}
              </strong>
            </div>
          </section>
        )}

        {/* Zero-Token Capability Matcher Sandbox */}
        <section className="card stack" style={{ gap: 12 }}>
          <div className="space-between" style={{ flexWrap: "wrap", gap: 8 }}>
            <div>
              <h3 style={{ margin: 0 }}>Capability Matcher &amp; Gap Detector Sandbox</h3>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
                Deterministic zero-token routing test — evaluates existing specialist packs and
                flags genuine uncovered domains before spending any LLM tokens.
              </div>
            </div>
            <div className="row" style={{ flexWrap: "wrap", gap: 6 }}>
              {MATCH_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  className="chip"
                  onClick={() => {
                    setMatchPrompt(preset.prompt);
                    setMatchFiles(preset.files);
                    setMatchWorkspace(preset.workspace);
                  }}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={(e) => void handleRunMatch(e)} className="stack" style={{ gap: 10 }}>
            <div>
              <label htmlFor="match-prompt">Task / Project Prompt</label>
              <textarea
                id="match-prompt"
                rows={3}
                value={matchPrompt}
                onChange={(e) => setMatchPrompt(e.target.value)}
                placeholder="Describe a task or technology stack to test capability coverage..."
                required
              />
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "2fr 1fr auto",
                gap: 10,
                alignItems: "end",
              }}
            >
              <div>
                <label htmlFor="match-files">Target File Paths (optional, comma-separated)</label>
                <input
                  id="match-files"
                  value={matchFiles}
                  onChange={(e) => setMatchFiles(e.target.value)}
                  placeholder="e.g. src/main.rs, Cargo.toml"
                />
              </div>
              <div>
                <label htmlFor="match-ws">Workspace Profile (optional)</label>
                <select
                  id="match-ws"
                  value={matchWorkspace}
                  onChange={(e) => setMatchWorkspace(e.target.value)}
                >
                  <option value="">Any Workspace</option>
                  <option value="static-web">static-web</option>
                  <option value="dynamic-web">dynamic-web</option>
                  <option value="backend-api">backend-api</option>
                  <option value="mobile-app">mobile-app</option>
                  <option value="database-studio">database-studio</option>
                  <option value="repo-refactor">repo-refactor</option>
                </select>
              </div>
              <button type="submit" className="approve" disabled={matching}>
                {matching ? "Matching..." : "Test Match (0 tokens)"}
              </button>
            </div>
          </form>

          {matchResult && (
            <div
              className="verification-box stack"
              style={{
                gap: 10,
                borderColor: matchResult.gap_detected ? "var(--warn)" : "var(--ok)",
              }}
            >
              <div className="space-between" style={{ flexWrap: "wrap", gap: 8 }}>
                <div className="row" style={{ gap: 8, alignItems: "center" }}>
                  <span
                    className={`badge ${
                      matchResult.diagnosis_category === "covered"
                        ? "passed"
                        : matchResult.diagnosis_category === "capability_gap"
                        ? "awaiting_approval"
                        : "not_run"
                    }`}
                  >
                    {matchResult.diagnosis_category.toUpperCase()}
                  </span>
                  <strong>
                    {matchResult.selected_profile_name
                      ? `Selected: ${matchResult.selected_profile_name}`
                      : "No built-in specialist selected"}
                  </strong>
                </div>
                <span className="muted" style={{ fontSize: 12 }}>
                  Confidence: {Math.round(matchResult.confidence * 100)}% · Cost: 0 tokens
                </span>
              </div>

              <div style={{ fontSize: 13 }}>{matchResult.explanation}</div>

              {matchResult.uncovered_capabilities.length > 0 && (
                <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                  <strong style={{ fontSize: 12, color: "var(--warn)" }}>Uncovered Gaps:</strong>
                  {matchResult.uncovered_capabilities.map((u) => (
                    <span key={u} className="badge awaiting_approval">
                      {u}
                    </span>
                  ))}
                </div>
              )}

              {matchResult.candidates.length > 0 && (
                <div className="stack" style={{ gap: 6 }}>
                  <strong style={{ fontSize: 12 }}>Ranked Candidates:</strong>
                  {matchResult.candidates.map((c) => (
                    <div key={c.profile_key} className="task-row space-between" style={{ gap: 8 }}>
                      <div>
                        <strong>{c.name}</strong>{" "}
                        <span className="muted" style={{ fontSize: 12 }}>
                          ({c.profile_key} · {c.domain})
                        </span>
                        <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                          Signals: {c.matched_signals.join(", ")}
                        </div>
                      </div>
                      <span className="badge">Score {c.score}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>

        {/* Workforce Catalogue */}
        <section className="card stack" style={{ gap: 12 }}>
          <div className="space-between" style={{ flexWrap: "wrap", gap: 10 }}>
            <h3 style={{ margin: 0 }}>Workforce Catalogue ({filteredProfiles.length})</h3>
            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              <button
                type="button"
                className={`chip ${sourceFilter === "all" ? "active" : ""}`}
                onClick={() => setSourceFilter("all")}
              >
                All ({profiles.length})
              </button>
              <button
                type="button"
                className={`chip ${sourceFilter === "builtin_specialist" ? "active" : ""}`}
                onClick={() => setSourceFilter("builtin_specialist")}
              >
                Specialist Packs ({catalogue?.builtin_specialists_count ?? 10})
              </button>
              <button
                type="button"
                className={`chip ${sourceFilter === "builtin_role" ? "active" : ""}`}
                onClick={() => setSourceFilter("builtin_role")}
              >
                Pipeline Roles ({catalogue?.builtin_roles_count ?? 15})
              </button>
              <select
                aria-label="Filter by domain"
                style={{ width: "auto", padding: "4px 10px", fontSize: 12 }}
                value={domainFilter}
                onChange={(e) => setDomainFilter(e.target.value)}
              >
                <option value="all">All Domains</option>
                {(catalogue?.domains || []).map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {loading ? (
            <div className="muted">Loading workforce catalogue...</div>
          ) : (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fill, minmax(290px, 1fr))",
                gap: 12,
              }}
            >
              {filteredProfiles.map((p) => (
                <button
                  key={p.profile_key}
                  type="button"
                  className={`run-item ${
                    selectedDetail?.profile_key === p.profile_key ? "active" : ""
                  }`}
                  style={{ textAlign: "left" }}
                  onClick={() => void handleInspectProfile(p.profile_key)}
                >
                  <div className="space-between" style={{ gap: 6 }}>
                    <strong>{p.name}</strong>
                    <span className="badge">{p.domain}</span>
                  </div>
                  <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                    {p.description}
                  </div>
                  <div className="meta" style={{ marginTop: 6 }}>
                    <code>{p.profile_key}</code> · v{p.version} · {p.source}
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        {/* Selected Profile Inspector */}
        {selectedDetail && (
          <section className="card stack" style={{ gap: 10 }}>
            <div className="space-between">
              <div>
                <h3 style={{ margin: 0 }}>
                  {selectedDetail.name} (<code>{selectedDetail.profile_key}</code> v
                  {selectedDetail.version})
                </h3>
                <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>
                  Compatible Roles: {selectedDetail.compatible_roles.join(", ") || "—"}
                  {selectedDetail.extensions.length > 0 &&
                    ` · Extensions: ${selectedDetail.extensions.join(", ")}`}
                </div>
              </div>
              <button
                type="button"
                className="secondary"
                onClick={() => setSelectedDetail(null)}
              >
                Close
              </button>
            </div>

            {selectedDetail.build_instructions && (
              <div>
                <strong style={{ fontSize: 12.5 }}>Build Standards &amp; Instructions</strong>
                <pre className="code-viewer" style={{ maxHeight: 220, marginTop: 6 }}>
                  {selectedDetail.build_instructions}
                </pre>
              </div>
            )}

            {selectedDetail.security_rules && (
              <div>
                <strong style={{ fontSize: 12.5 }}>Security Rules</strong>
                <pre className="code-viewer" style={{ maxHeight: 180, marginTop: 6 }}>
                  {selectedDetail.security_rules}
                </pre>
              </div>
            )}
          </section>
        )}
      </AdminShell>
    </>
  );
}
