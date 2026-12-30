"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { TopNav } from "@/components/layout/TopNav";
import { LlmSettingsBar } from "@/components/layout/LlmSettingsBar";
import { useLlmSettings } from "@/lib/llm-context";
import {
  approveProgrammeStage,
  createProgramme,
  deleteProgramme,
  getProgramme,
  getProgrammeDossier,
  launchProgrammeStage,
  listProgrammes,
  parseStagesPlan,
  rollbackProgrammeToStage,
  runProgrammeStageSmokeTest,
  type ProgrammeDetail,
  type ProgrammeSummary,
  type StageDraft,
  type StageSmokeTestResult,
} from "@/lib/programmes-api";

const GATE_LABELS: Array<{ key: string; label: string }> = [
  { key: "artifacts_verified", label: "Artifacts & deliverables verified" },
  { key: "tests_passed", label: "Automated tests passed" },
  { key: "contracts_synced", label: "API & DB contracts synced" },
  { key: "security_reviewed", label: "Security audit reviewed" },
  { key: "human_approved", label: "Human sign-off granted" },
];

export default function ProgrammesPage() {
  const { provider, llmOverrides } = useLlmSettings();
  const [programmes, setProgrammes] = useState<ProgrammeSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ProgrammeDetail | null>(null);
  const [creating, setCreating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Create form state
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [masterPlanMd, setMasterPlanMd] = useState("");
  const [stagesMarkdown, setStagesMarkdown] = useState("");
  const [parsedStages, setParsedStages] = useState<StageDraft[]>([]);

  // Approval drawer state (stageId -> gate_checks + summary)
  const [approvingStageId, setApprovingStageId] = useState<string | null>(null);
  const [gateChecks, setGateChecks] = useState<Record<string, boolean>>({});
  const [approvalSummary, setApprovalSummary] = useState("");
  const [smokeResults, setSmokeResults] = useState<Record<string, StageSmokeTestResult>>({});

  const refreshList = useCallback(async () => {
    try {
      const items = await listProgrammes();
      setProgrammes(items);
      if (!selectedId && items.length > 0 && !creating) {
        setSelectedId(items[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load programmes");
    } finally {
      setLoading(false);
    }
  }, [selectedId, creating]);

  useEffect(() => {
    void refreshList();
  }, [refreshList]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    let active = true;
    void getProgramme(selectedId)
      .then((d) => {
        if (active) setDetail(d);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load programme");
      });
    return () => {
      active = false;
    };
  }, [selectedId]);

  const handleParseStages = async () => {
    if (!stagesMarkdown.trim()) return;
    setError(null);
    setBusy("parse");
    try {
      const res = await parseStagesPlan(stagesMarkdown);
      setParsedStages(res.stages);
      if (res.stages.length === 0) {
        setError("No stage headings found. Use markdown headings like '## Stage 1: Foundation'.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to parse stages markdown");
    } finally {
      setBusy(null);
    }
  };

  const handleCreateProgramme = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setError(null);
    setBusy("create");
    try {
      const stagesToSave =
        parsedStages.length > 0
          ? parsedStages
          : [
              {
                stage_number: 1,
                title: "Stage 1: Core Foundation",
                goal: description.trim() || "Bootstrap repository, core models, and health checks.",
                expected_outputs: [],
              },
            ];
      const created = await createProgramme({
        name: name.trim(),
        description: description.trim(),
        master_plan_md: masterPlanMd,
        stages: stagesToSave,
      });
      setCreating(false);
      setName("");
      setDescription("");
      setMasterPlanMd("");
      setStagesMarkdown("");
      setParsedStages([]);
      setSelectedId(created.id);
      setDetail(created);
      await refreshList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create programme");
    } finally {
      setBusy(null);
    }
  };

  // Live 4s polling whenever any stage in the active programme is running
  const hasRunningStage = Boolean(
    detail?.stages.some((s) => s.status === "running" || s.run_status === "running")
  );
  useEffect(() => {
    if (!selectedId || !hasRunningStage) return;
    const timer = setInterval(() => {
      void getProgramme(selectedId)
        .then((d) => setDetail(d))
        .catch(() => {
          // ignore transient polling errors
        });
    }, 4000);
    return () => clearInterval(timer);
  }, [selectedId, hasRunningStage]);

  const handleLaunchStage = async (stageId: string) => {
    if (!detail) return;
    setError(null);
    setBusy(`launch:${stageId}`);
    try {
      const llmHeaders: Record<string, string> = {};
      if (llmOverrides.apiKey) llmHeaders["X-LLM-API-Key"] = llmOverrides.apiKey;
      if (llmOverrides.model) llmHeaders["X-LLM-Model"] = llmOverrides.model;
      if (llmOverrides.baseUrl) llmHeaders["X-LLM-Base-URL"] = llmOverrides.baseUrl;
      await launchProgrammeStage(detail.id, stageId, {
        workspaceProfile: "dynamic-web",
        autoStart: true,
        provider: provider || undefined,
        llmHeaders,
      });
      const updated = await getProgramme(detail.id);
      setDetail(updated);
      await refreshList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch stage");
    } finally {
      setBusy(null);
    }
  };

  const handleRollbackStage = async (stageId: string, stageNumber: number) => {
    if (!detail) return;
    setError(null);
    setBusy(`rollback:${stageId}`);
    try {
      const res = await rollbackProgrammeToStage(detail.id, stageId);
      setDetail(res.programme);
      setApprovingStageId(null);
      await refreshList();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : `Failed to roll back to Stage ${stageNumber}`
      );
    } finally {
      setBusy(null);
    }
  };

  const handleSmokeTestStage = async (stageId: string) => {
    if (!detail) return;
    setError(null);
    setBusy(`smoke:${stageId}`);
    try {
      const res = await runProgrammeStageSmokeTest(detail.id, stageId);
      setSmokeResults((prev) => ({ ...prev, [stageId]: res }));
      const updated = await getProgramme(detail.id);
      setDetail(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run stage smoke test");
    } finally {
      setBusy(null);
    }
  };

  const handleApproveStage = async (stageId: string) => {
    if (!detail) return;
    setError(null);
    setBusy(`approve:${stageId}`);
    try {
      const updated = await approveProgrammeStage(detail.id, stageId, {
        gate_checks: gateChecks,
        summary: approvalSummary.trim() || undefined,
      });
      setDetail(updated);
      setApprovingStageId(null);
      setApprovalSummary("");
      await refreshList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to approve stage");
    } finally {
      setBusy(null);
    }
  };

  const handleExportDossier = async (id: string) => {
    setError(null);
    setBusy(`dossier:${id}`);
    try {
      const dossier = await getProgrammeDossier(id);
      const blob = new Blob([dossier.markdown], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = dossier.filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export delivery dossier");
    } finally {
      setBusy(null);
    }
  };

  const handleDeleteProgramme = async (id: string) => {
    setError(null);
    setBusy(`delete:${id}`);
    try {
      await deleteProgramme(id);
      if (selectedId === id) {
        setSelectedId(null);
        setDetail(null);
      }
      await refreshList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete programme");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="page-shell">
      <TopNav />
      <main className="main-grid" style={{ maxWidth: 1320, margin: "0 auto", padding: "1.5rem" }}>
        <div style={{ marginBottom: "1rem" }}>
          <LlmSettingsBar />
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(260px, 320px) minmax(0, 1fr)",
            gap: "1.5rem",
            alignItems: "start",
          }}
        >
          {/* Left Sidebar: Saved Programmes */}
          <aside className="card" style={{ padding: "1rem" }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "0.75rem",
              }}
            >
              <h2 style={{ margin: 0, fontSize: "1.05rem" }}>Enterprise Programmes</h2>
              <button
                type="button"
                className="approve"
                onClick={() => {
                  setCreating(true);
                  setError(null);
                }}
              >
                + New
              </button>
            </div>
            <p className="muted" style={{ fontSize: "0.82rem", marginTop: 0 }}>
              Multi-stage delivery sharing one persistent workspace repository with 5-gate stage
              approvals.
            </p>
            {loading ? (
              <p className="muted">Loading programmes...</p>
            ) : programmes.length === 0 ? (
              <p className="muted" style={{ fontSize: "0.85rem" }}>
                No programmes yet. Click <strong>+ New</strong> to import a multi-stage plan (e.g.
                13-stage NEXUS AI).
              </p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {programmes.map((p) => {
                  const pct =
                    p.total_stages > 0 ? Math.round((p.approved_stages / p.total_stages) * 100) : 0;
                  const active = !creating && selectedId === p.id;
                  return (
                    <button
                      key={p.id}
                      type="button"
                      className={active ? "approve" : "secondary"}
                      style={{
                        textAlign: "left",
                        padding: "0.7rem",
                        display: "flex",
                        flexDirection: "column",
                        gap: "0.25rem",
                      }}
                      onClick={() => {
                        setCreating(false);
                        setSelectedId(p.id);
                      }}
                    >
                      <div style={{ fontWeight: 600 }}>{p.name}</div>
                      <div style={{ fontSize: "0.78rem", opacity: 0.85 }}>
                        {p.approved_stages}/{p.total_stages} stages approved ({pct}%) ·{" "}
                        {p.status.toUpperCase()}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </aside>

          {/* Right Main Content */}
          <section style={{ display: "flex", flexDirection: "column", gap: "1rem", minWidth: 0 }}>
            {error && (
              <div
                className="card"
                style={{
                  borderColor: "var(--danger, #dc2626)",
                  background: "rgba(220,38,38,0.08)",
                  padding: "0.85rem 1rem",
                }}
              >
                {error}
              </div>
            )}

            {creating ? (
              <form className="card" onSubmit={handleCreateProgramme} style={{ padding: "1.25rem" }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: "1rem",
                  }}
                >
                  <h2 style={{ margin: 0 }}>Create Multi-Stage Programme</h2>
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => setCreating(false)}
                  >
                    Cancel
                  </button>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
                  <label>
                    <div style={{ fontWeight: 600, marginBottom: "0.25rem" }}>Programme Name</div>
                    <input
                      type="text"
                      required
                      placeholder="e.g., NEXUS AI Enterprise Platform"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      style={{ width: "100%" }}
                    />
                  </label>

                  <label>
                    <div style={{ fontWeight: 600, marginBottom: "0.25rem" }}>Short Description</div>
                    <input
                      type="text"
                      placeholder="13-stage AI knowledge & analytics platform"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      style={{ width: "100%" }}
                    />
                  </label>

                  <label>
                    <div style={{ fontWeight: 600, marginBottom: "0.25rem" }}>
                      Paste <code>stages.md</code> (Auto-Importer — 0 LLM tokens)
                    </div>
                    <textarea
                      rows={7}
                      placeholder={
                        "## Stage 1: Repository & Docker Scaffold\n- Create FastAPI + Postgres + Redis\n\n## Stage 2: Authentication & RBAC\n- JWT + Argon2id + roles"
                      }
                      value={stagesMarkdown}
                      onChange={(e) => setStagesMarkdown(e.target.value)}
                      style={{ width: "100%", fontFamily: "monospace", fontSize: "0.85rem" }}
                    />
                  </label>

                  <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
                    <button
                      type="button"
                      className="secondary"
                      disabled={busy === "parse" || !stagesMarkdown.trim()}
                      onClick={() => void handleParseStages()}
                    >
                      {busy === "parse" ? "Parsing..." : "Parse Stages Preview"}
                    </button>
                    {parsedStages.length > 0 && (
                      <span className="muted" style={{ fontSize: "0.85rem" }}>
                        Parsed <strong>{parsedStages.length}</strong> stages ready to import.
                      </span>
                    )}
                  </div>

                  {parsedStages.length > 0 && (
                    <div
                      style={{
                        border: "1px solid var(--border, #334155)",
                        borderRadius: 8,
                        padding: "0.75rem",
                        maxHeight: 220,
                        overflowY: "auto",
                      }}
                    >
                      {parsedStages.map((s) => (
                        <div key={s.stage_number} style={{ marginBottom: "0.4rem" }}>
                          <strong>
                            Stage {s.stage_number}: {s.title}
                          </strong>{" "}
                          <span className="muted" style={{ fontSize: "0.8rem" }}>
                            ({s.expected_outputs.length} deliverable bullets)
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                  <label>
                    <div style={{ fontWeight: 600, marginBottom: "0.25rem" }}>
                      Master Architecture Plan (Optional — passed as context to every stage)
                    </div>
                    <textarea
                      rows={4}
                      placeholder="Paste plan.md or architecture overview..."
                      value={masterPlanMd}
                      onChange={(e) => setMasterPlanMd(e.target.value)}
                      style={{ width: "100%", fontFamily: "monospace", fontSize: "0.85rem" }}
                    />
                  </label>

                  <div>
                    <button type="submit" className="approve" disabled={busy === "create"}>
                      {busy === "create" ? "Creating..." : "Create Programme"}
                    </button>
                  </div>
                </div>
              </form>
            ) : detail ? (
              <>
                <div className="card" style={{ padding: "1.25rem" }}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      gap: "1rem",
                      flexWrap: "wrap",
                    }}
                  >
                    <div>
                      <h2 style={{ margin: "0 0 0.25rem 0" }}>{detail.name}</h2>
                      {detail.description && (
                        <p className="muted" style={{ margin: "0 0 0.5rem 0" }}>
                          {detail.description}
                        </p>
                      )}
                      <div className="muted" style={{ fontSize: "0.82rem" }}>
                        Shared Workspace: <code>programmes/{detail.workspace_slug}</code> · Status:{" "}
                        <strong>{detail.status.toUpperCase()}</strong> · Progress:{" "}
                        <strong>
                          {detail.approved_stages}/{detail.total_stages}
                        </strong>{" "}
                        stages approved
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className="approve"
                        disabled={busy === `dossier:${detail.id}`}
                        onClick={() => void handleExportDossier(detail.id)}
                      >
                        {busy === `dossier:${detail.id}`
                          ? "Exporting..."
                          : "Export Dossier (.md)"}
                      </button>
                      <button
                        type="button"
                        className="secondary"
                        disabled={busy === `delete:${detail.id}`}
                        onClick={() => void handleDeleteProgramme(detail.id)}
                      >
                        Delete Programme
                      </button>
                    </div>
                  </div>
                </div>

                {/* Stage Stepper Cards */}
                <div style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
                  {detail.stages.map((st, idx) => {
                    const prevApproved =
                      idx === 0 || detail.stages[idx - 1]?.status === "approved";
                    const isApproving = approvingStageId === st.id;
                    return (
                      <div key={st.id} className="card" style={{ padding: "1rem 1.25rem" }}>
                        <div
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            gap: "0.75rem",
                            flexWrap: "wrap",
                          }}
                        >
                          <div>
                            <div style={{ fontWeight: 700, fontSize: "1rem" }}>
                              Stage {st.stage_number}: {st.title}
                            </div>
                            <div className="muted" style={{ fontSize: "0.8rem" }}>
                              Status: <strong>{st.status.toUpperCase()}</strong>
                              {st.run_status && ` · Run: ${st.run_status.toUpperCase()}`}
                              {st.git_tag && ` · Tag: ${st.git_tag}`}
                              {st.tests_passed_count !== null &&
                                st.tests_passed_count !== undefined &&
                                ` · Tests: ${st.tests_passed_count} passed`}
                              {st.baseline_tests_expected !== null &&
                                st.baseline_tests_expected !== undefined &&
                                ` (baseline ≥ ${st.baseline_tests_expected})`}
                              {st.approved_by && ` · Approved by ${st.approved_by}`}
                            </div>
                          </div>

                          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                            {st.run_id && (
                              <Link href={`/projects/${st.run_id}`} className="btn-link secondary">
                                Inspect Run →
                              </Link>
                            )}
                            {st.status === "approved" &&
                              detail.stages.some(
                                (other) =>
                                  other.stage_number > st.stage_number && other.status !== "pending"
                              ) && (
                                <button
                                  type="button"
                                  className="secondary"
                                  disabled={busy === `rollback:${st.id}`}
                                  title="Reset shared workspace Git repo & downstream stages to this checkpoint"
                                  onClick={() => void handleRollbackStage(st.id, st.stage_number)}
                                >
                                  {busy === `rollback:${st.id}`
                                    ? "Rolling back..."
                                    : `↩ Rollback to Stage ${st.stage_number}`}
                                </button>
                              )}
                            {st.run_id && (
                              <button
                                type="button"
                                className="secondary"
                                disabled={busy === `smoke:${st.id}`}
                                title="Boot docker-compose stack, probe /health, and tear down cleanly"
                                onClick={() => void handleSmokeTestStage(st.id)}
                              >
                                {busy === `smoke:${st.id}` ? "Testing..." : "Smoke Test"}
                              </button>
                            )}
                            {st.status !== "approved" && (
                              <button
                                type="button"
                                className="approve"
                                disabled={!prevApproved || busy === `launch:${st.id}`}
                                title={
                                  prevApproved
                                    ? "Create & launch this stage in the shared workspace"
                                    : `Approve Stage ${st.stage_number - 1} first`
                                }
                                onClick={() => void handleLaunchStage(st.id)}
                              >
                                {busy === `launch:${st.id}`
                                  ? "Launching..."
                                  : st.run_id
                                    ? "Re-Launch Stage"
                                    : "Launch Stage"}
                              </button>
                            )}
                            {st.run_id && (
                              <button
                                type="button"
                                className="secondary"
                                disabled={busy === `smoke:${st.id}`}
                                title="Boot docker-compose stack, probe /health, and tear down cleanly"
                                onClick={() => void handleSmokeTestStage(st.id)}
                              >
                                {busy === `smoke:${st.id}` ? "Testing..." : "Smoke Test"}
                              </button>
                            )}
                            {st.status !== "approved" && (
                              <button
                                type="button"
                                className="secondary"
                                disabled={!prevApproved}
                                onClick={() => {
                                  setApprovingStageId(isApproving ? null : st.id);
                                  setGateChecks({ ...st.gate_checks });
                                  setApprovalSummary(st.summary || "");
                                }}
                              >
                                {isApproving ? "Close Gate" : "5-Gate Approval"}
                              </button>
                            )}
                          </div>
                        </div>

                        {st.goal && (
                          <p
                            className="muted"
                            style={{
                              margin: "0.6rem 0 0 0",
                              fontSize: "0.86rem",
                              whiteSpace: "pre-wrap",
                              maxHeight: 110,
                              overflowY: "auto",
                            }}
                          >
                            {st.goal}
                          </p>
                        )}

                        {st.regression_detected && st.regression_warning && (
                          <div
                            style={{
                              marginTop: "0.6rem",
                              fontSize: "0.82rem",
                              padding: "0.55rem 0.75rem",
                              borderRadius: 6,
                              background: "rgba(220,38,38,0.12)",
                              border: "1px solid rgba(220,38,38,0.45)",
                            }}
                          >
                            <strong>⚠ Cross-Stage Regression Blocker:</strong>{" "}
                            {st.regression_warning}
                          </div>
                        )}

                        {smokeResults[st.id] && (
                          <div
                            style={{
                              marginTop: "0.6rem",
                              fontSize: "0.82rem",
                              padding: "0.55rem 0.75rem",
                              borderRadius: 6,
                              background: smokeResults[st.id].passed
                                ? "rgba(34,197,94,0.1)"
                                : "rgba(220,38,38,0.1)",
                            }}
                          >
                            <div>
                              <strong>
                                {smokeResults[st.id].passed
                                  ? "✓ Smoke Test Passed"
                                  : "✕ Smoke Test Failed"}
                              </strong>{" "}
                              ({smokeResults[st.id].duration_seconds}s
                              {smokeResults[st.id].torn_down ? " · torn down cleanly" : ""}) —{" "}
                              {smokeResults[st.id].message}
                            </div>
                            {smokeResults[st.id].logs_excerpt && (
                              <pre
                                style={{
                                  margin: "0.4rem 0 0 0",
                                  maxHeight: 140,
                                  overflow: "auto",
                                  fontSize: "0.74rem",
                                  whiteSpace: "pre-wrap",
                                }}
                              >
                                {smokeResults[st.id].logs_excerpt}
                              </pre>
                            )}
                          </div>
                        )}

                        {st.summary && st.status === "approved" && (
                          <div
                            style={{
                              marginTop: "0.6rem",
                              fontSize: "0.84rem",
                              padding: "0.5rem 0.75rem",
                              borderRadius: 6,
                              background: "rgba(34,197,94,0.08)",
                            }}
                          >
                            <strong>Stage Sign-Off Summary:</strong> {st.summary}
                          </div>
                        )}

                        {isApproving && (
                          <div
                            style={{
                              marginTop: "0.85rem",
                              paddingTop: "0.85rem",
                              borderTop: "1px solid var(--border, #334155)",
                              display: "flex",
                              flexDirection: "column",
                              gap: "0.6rem",
                            }}
                          >
                            <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                              5-Gate Stage Verification Checklist
                            </div>
                            <div
                              style={{
                                display: "grid",
                                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                                gap: "0.4rem",
                              }}
                            >
                              {GATE_LABELS.map((g) => {
                                const ev = st.auto_gate_evidence?.[g.key];
                                return (
                                  <label
                                    key={g.key}
                                    style={{
                                      display: "flex",
                                      flexDirection: "column",
                                      gap: "0.15rem",
                                      fontSize: "0.85rem",
                                    }}
                                  >
                                    <span
                                      style={{
                                        display: "flex",
                                        alignItems: "center",
                                        gap: "0.45rem",
                                      }}
                                    >
                                      <input
                                        type="checkbox"
                                        checked={Boolean(gateChecks[g.key])}
                                        onChange={(e) =>
                                          setGateChecks((prev) => ({
                                            ...prev,
                                            [g.key]: e.target.checked,
                                          }))
                                        }
                                      />
                                      {g.label}
                                    </span>
                                    {ev && (
                                      <span
                                        className="muted"
                                        style={{ fontSize: "0.74rem", paddingLeft: "1.4rem" }}
                                      >
                                        ✓ Auto-verified: {ev}
                                      </span>
                                    )}
                                  </label>
                                );
                              })}
                            </div>
                            <input
                              type="text"
                              placeholder="Stage sign-off summary (passed forward into Stage N+1)..."
                              value={approvalSummary}
                              onChange={(e) => setApprovalSummary(e.target.value)}
                              style={{ width: "100%" }}
                            />
                            <div>
                              <button
                                type="button"
                                className="approve"
                                disabled={busy === `approve:${st.id}`}
                                onClick={() => void handleApproveStage(st.id)}
                              >
                                {busy === `approve:${st.id}`
                                  ? "Approving..."
                                  : `Approve Stage ${st.stage_number}`}
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </>
            ) : (
              <div className="card" style={{ padding: "2rem", textAlign: "center" }}>
                <h2 style={{ marginTop: 0 }}>Enterprise Programme Mode</h2>
                <p className="muted">
                  Break large enterprise platforms into ordered, gate-controlled stages sharing one
                  persistent repository.
                </p>
                <button
                  type="button"
                  className="approve"
                  onClick={() => setCreating(true)}
                >
                  + Create Your First Programme
                </button>
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
