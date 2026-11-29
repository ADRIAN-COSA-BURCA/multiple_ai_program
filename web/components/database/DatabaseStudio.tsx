"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import "./database-studio.css";
import type { LlmOverrides, LlmProviderOption } from "@/lib/api";
import {
  DatabaseStudioConfig,
  DbAnalyzeResponse,
  DbAuthMode,
  DbDomainPreset,
  DbEngine,
  DbExportFormat,
  DbFeatureFlags,
  DbNormalization,
  DbPrimaryKey,
  DbProjectDetail,
  DbProjectSummary,
  DbRegistry,
  DbSeedMode,
  analyzeDatabaseRequest,
  createDefaultDbConfig,
  deleteDatabaseProject,
  downloadDatabaseZipUrl,
  generateDatabaseProject,
  getDatabaseProject,
  getDbRegistry,
  listDatabaseProjects,
} from "@/lib/db-api";

export interface DatabaseStudioProps {
  provider: LlmProviderOption;
  llmOverrides: LlmOverrides;
}

const FEATURE_LABELS: Array<{ key: keyof DbFeatureFlags; label: string; hint: string }> = [
  { key: "timestamps", label: "Timestamps", hint: "created_at / updated_at" },
  { key: "soft_deletes", label: "Soft Deletes", hint: "deleted_at + indexes" },
  { key: "audit_logs", label: "Audit Logs Table", hint: "actor, old/new JSON" },
  { key: "audit_triggers", label: "Audit Triggers", hint: "DB-level change triggers" },
  { key: "fulltext_indexes", label: "Full-Text Search", hint: "FULLTEXT / GIN indexes" },
  { key: "strict_constraints", label: "Strict FK & CHECK", hint: "Named FKs + CHECK rules" },
  { key: "views_and_reports", label: "Reporting Views", hint: "Pre-built SQL views" },
];

export function DatabaseStudio({ provider, llmOverrides }: DatabaseStudioProps) {
  const [registry, setRegistry] = useState<DbRegistry | null>(null);
  const [projects, setProjects] = useState<DbProjectSummary[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<DbProjectDetail | null>(null);
  const [activeFileTab, setActiveFileTab] = useState<string>("__overview__");

  // Builder state
  const [slug, setSlug] = useState("car-dealership-db");
  const [prompt, setPrompt] = useState("");
  const [existingSchema, setExistingSchema] = useState("");
  const [config, setConfig] = useState<DatabaseStudioConfig>(() => createDefaultDbConfig());
  const [analysis, setAnalysis] = useState<DbAnalyzeResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});

  // UI state
  const [analyzing, setAnalyzing] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const refreshProjects = useCallback(async () => {
    try {
      const list = await listDatabaseProjects();
      setProjects(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load saved databases");
    }
  }, []);

  useEffect(() => {
    void getDbRegistry()
      .then(setRegistry)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load DB registry"));
    void refreshProjects();
  }, [refreshProjects]);

  const lockField = (fieldKey: string) => {
    setConfig((prev) =>
      prev.locked_fields.includes(fieldKey)
        ? prev
        : { ...prev, locked_fields: [...prev.locked_fields, fieldKey] }
    );
  };

  const applyPreset = (presetId: DbDomainPreset) => {
    const p = registry?.presets[presetId];
    setConfig((prev) => ({
      ...prev,
      domain_preset: presetId,
      auth_mode: p ? p.default_auth : prev.auth_mode,
      features: p
        ? { ...prev.features, ...p.default_features }
        : prev.features,
      locked_fields: prev.locked_fields.includes("domain_preset")
        ? prev.locked_fields
        : [...prev.locked_fields, "domain_preset"],
    }));
  };

  const handleOpenProject = async (projSlug: string) => {
    setError(null);
    try {
      const detail = await getDatabaseProject(projSlug);
      setSelectedDetail(detail);
      setActiveFileTab("__overview__");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load database project");
    }
  };

  const handleDeleteProject = async (projSlug: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm(`Delete saved database "${projSlug}"?`)) return;
    try {
      await deleteDatabaseProject(projSlug);
      if (selectedDetail?.slug === projSlug) setSelectedDetail(null);
      await refreshProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete database");
    }
  };

  const handleNewDatabase = () => {
    setSelectedDetail(null);
    setAnalysis(null);
    setAnswers({});
    setError(null);
  };

  const handleSchemaFileUpload = (file: File) => {
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result;
      if (typeof text === "string") {
        setExistingSchema(text);
        setConfig((prev) => ({ ...prev, mode: "audit_upgrade" }));
      }
    };
    reader.readAsText(file, "UTF-8");
  };

  const handleAnalyze = async (withAnswers = false) => {
    if (!prompt.trim()) {
      setError("Describe the database you want to design or audit first.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzeDatabaseRequest(
        {
          project_slug: slug.trim() || "my-database",
          prompt: prompt.trim(),
          config,
          answers: withAnswers ? answers : {},
          existing_schema: config.mode === "audit_upgrade" ? existingSchema : null,
        },
        provider,
        llmOverrides
      );
      setAnalysis(res);
      if (!withAnswers) {
        const defaults: Record<string, string> = {};
        for (const q of res.questions) {
          if (q.recommended) defaults[q.id] = q.recommended;
        }
        setAnswers(defaults);
      }
      if (
        res.detected_preset !== "custom" &&
        !config.locked_fields.includes("domain_preset") &&
        config.domain_preset === "custom"
      ) {
        applyPreset(res.detected_preset);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze database request");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      setError("Please enter a database description first.");
      return;
    }
    if (config.mode === "audit_upgrade" && !existingSchema.trim()) {
      setError("Please upload or paste your existing SQL/ORM schema for Audit & Upgrade mode.");
      return;
    }
    setError(null);
    setGenerating(true);
    try {
      const detail = await generateDatabaseProject(
        {
          project_slug: slug.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-") || "my-database",
          prompt: (analysis?.refined_specification || prompt).trim(),
          config,
          answers,
          existing_schema: config.mode === "audit_upgrade" ? existingSchema : null,
        },
        provider,
        llmOverrides
      );
      setSelectedDetail(detail);
      setActiveFileTab("__overview__");
      await refreshProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate database");
    } finally {
      setGenerating(false);
    }
  };

  const activeFileContent =
    selectedDetail?.files.find((f) => f.path === activeFileTab)?.content ??
    (activeFileTab === "__contract__" && selectedDetail
      ? JSON.stringify(selectedDetail.contract, null, 2)
      : "");

  const handleCopyActive = () => {
    if (!activeFileContent) return;
    void navigator.clipboard.writeText(activeFileContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const engineEntries = registry ? Object.entries(registry.engines) : [];
  const presetEntries = registry ? Object.entries(registry.presets) : [];

  return (
    <div className="dbs-shell">
      {/* Left Rail: Saved Databases */}
      <aside className="dbs-sidebar">
        <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <strong style={{ fontSize: 14 }}>Database Studio</strong>
          <button type="button" className="approve" style={{ padding: "5px 10px", fontSize: 12 }} onClick={handleNewDatabase}>
            + New DB
          </button>
        </div>

        <div className="dbs-chip-row">
          <button
            type="button"
            className={`dbs-chip ${config.mode === "new" ? "active" : ""}`}
            style={{ flex: 1 }}
            onClick={() => {
              setSelectedDetail(null);
              setConfig((c) => ({ ...c, mode: "new" }));
            }}
          >
            Design New DB
          </button>
          <button
            type="button"
            className={`dbs-chip ${config.mode === "audit_upgrade" ? "active" : ""}`}
            style={{ flex: 1 }}
            onClick={() => {
              setSelectedDetail(null);
              setConfig((c) => ({ ...c, mode: "audit_upgrade" }));
            }}
          >
            Audit / Upgrade
          </button>
        </div>

        <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 4 }}>
          Saved Databases ({projects.length}) — reusable in Full-Stack Mode
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {projects.length === 0 ? (
            <div style={{ fontSize: 12, color: "var(--muted)", padding: "8px 0" }}>
              No databases generated yet. Describe one on the right and click{" "}
              <strong>Generate &amp; Verify</strong>.
            </div>
          ) : (
            projects.map((p) => (
              <div
                key={p.slug}
                className={`dbs-proj-item ${selectedDetail?.slug === p.slug ? "active" : ""}`}
                onClick={() => void handleOpenProject(p.slug)}
                role="button"
                tabIndex={0}
              >
                <div className="row" style={{ justifyContent: "space-between", width: "100%" }}>
                  <strong style={{ fontSize: 13 }}>{p.slug}</strong>
                  <button
                    type="button"
                    className="secondary"
                    style={{ padding: "1px 6px", fontSize: 11 }}
                    onClick={(e) => void handleDeleteProject(p.slug, e)}
                    title="Delete database"
                  >
                    ×
                  </button>
                </div>
                <div className="dbs-chip-row">
                  <span className="dbs-pill">{p.engine.toUpperCase()}</span>
                  <span className="dbs-pill">{p.table_count} tables</span>
                  {p.verified && <span className="dbs-pill ok">VERIFIED</span>}
                </div>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="dbs-main">
        {error && <div className="error-box">{error}</div>}

        {selectedDetail ? (
          /* GENERATED DATABASE INSPECTOR */
          <div className="dbs-card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="dbs-topbar">
              <div>
                <div className="row" style={{ gap: 8, alignItems: "center" }}>
                  <h2 style={{ margin: 0 }}>{selectedDetail.slug}</h2>
                  <span className="dbs-pill">{selectedDetail.engine.toUpperCase()}</span>
                  <span className="dbs-pill">{selectedDetail.table_count} tables</span>
                  {selectedDetail.verification && (
                    <span className={`dbs-pill ${selectedDetail.verification.passed ? "ok" : "err"}`}>
                      {selectedDetail.verification.passed ? "VERIFIED" : "ISSUES FOUND"} (
                      {selectedDetail.verification.execution_mode})
                    </span>
                  )}
                </div>
                <p style={{ margin: "6px 0 0", fontSize: 13, color: "var(--muted)" }}>
                  {selectedDetail.summary}
                </p>
              </div>
              <div className="row" style={{ gap: 8 }}>
                <button type="button" className="secondary" onClick={handleNewDatabase}>
                  ← Back to Builder
                </button>
                <a
                  href={downloadDatabaseZipUrl(selectedDetail.slug)}
                  className="approve"
                  style={{
                    padding: "8px 14px",
                    borderRadius: 8,
                    textDecoration: "none",
                    fontSize: 13,
                    fontWeight: 600,
                  }}
                >
                  Download .zip
                </a>
              </div>
            </div>

            {/* Verification Summary Bar */}
            {selectedDetail.verification && (
              <div
                style={{
                  padding: 12,
                  borderRadius: 10,
                  background: "var(--panel-2)",
                  border: "1px solid var(--border)",
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 14,
                  fontSize: 12,
                }}
              >
                <span>
                  Schema DDL: <strong>{selectedDetail.verification.schema_ok ? "PASS" : "FAIL"}</strong>
                </span>
                <span>
                  Seed Data: <strong>{selectedDetail.verification.seed_ok ? "PASS" : "FAIL"}</strong> (
                  {selectedDetail.verification.rows_seeded} rows)
                </span>
                <span>
                  Rollback (down.sql):{" "}
                  <strong>{selectedDetail.verification.rollback_ok ? "PASS" : "FAIL"}</strong>
                </span>
                <span>
                  Auto-Repairs: <strong>{selectedDetail.verification.repair_attempts}</strong>
                </span>
                {selectedDetail.verification.errors.length > 0 && (
                  <div style={{ width: "100%", color: "#fca5a5" }}>
                    Errors: {selectedDetail.verification.errors.join(" | ")}
                  </div>
                )}
                {selectedDetail.verification.warnings.length > 0 && (
                  <div style={{ width: "100%", color: "#fde68a" }}>
                    Warnings: {selectedDetail.verification.warnings.join(" | ")}
                  </div>
                )}
              </div>
            )}

            {/* File Tabs */}
            <div className="dbs-chip-row">
              <button
                type="button"
                className={`dbs-chip ${activeFileTab === "__overview__" ? "active" : ""}`}
                onClick={() => setActiveFileTab("__overview__")}
              >
                Tables &amp; Contract ({selectedDetail.contract.tables.length})
              </button>
              {selectedDetail.files.map((f) => (
                <button
                  key={f.path}
                  type="button"
                  className={`dbs-chip ${activeFileTab === f.path ? "active" : ""}`}
                  onClick={() => setActiveFileTab(f.path)}
                >
                  {f.path}
                </button>
              ))}
              <button
                type="button"
                className={`dbs-chip ${activeFileTab === "__contract__" ? "active" : ""}`}
                onClick={() => setActiveFileTab("__contract__")}
              >
                db_contract.json
              </button>
            </div>

            {activeFileTab === "__overview__" ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {selectedDetail.audit_issues.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    <h3 style={{ margin: 0, fontSize: 14 }}>
                      Audit Findings ({selectedDetail.audit_issues.length})
                    </h3>
                    {selectedDetail.audit_issues.map((iss, idx) => (
                      <div
                        key={idx}
                        style={{
                          padding: 10,
                          borderRadius: 8,
                          background: "var(--panel-2)",
                          border: "1px solid var(--border)",
                          fontSize: 12,
                        }}
                      >
                        <div className="row" style={{ gap: 8, marginBottom: 4 }}>
                          <span
                            className={`dbs-pill ${
                              iss.severity === "critical" || iss.severity === "high" ? "err" : "warn"
                            }`}
                          >
                            {iss.severity.toUpperCase()}
                          </span>
                          <strong>{iss.title}</strong>
                          {iss.table && <code>{iss.table}</code>}
                        </div>
                        <div style={{ color: "var(--muted)" }}>{iss.description}</div>
                        <div style={{ color: "#7dd3fc", marginTop: 4 }}>
                          Fix: {iss.recommendation}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                <div className="dbs-table-grid">
                  {selectedDetail.contract.tables.map((tbl) => (
                    <div key={tbl.name} className="dbs-entity-card">
                      <div className="row" style={{ justifyContent: "space-between" }}>
                        <strong style={{ fontSize: 13 }}>{tbl.name}</strong>
                        <span className="dbs-pill">{tbl.columns.length} cols</span>
                      </div>
                      {tbl.purpose && (
                        <div style={{ fontSize: 11, color: "var(--muted)" }}>{tbl.purpose}</div>
                      )}
                      <div style={{ display: "flex", flexDirection: "column", gap: 3, fontSize: 11 }}>
                        {tbl.columns.slice(0, 10).map((col) => (
                          <div key={col.name} className="row" style={{ justifyContent: "space-between" }}>
                            <span>
                              {col.primary_key ? "🔑 " : col.foreign_key ? "🔗 " : ""}
                              <code>{col.name}</code>
                            </span>
                            <span style={{ color: "var(--muted)" }}>{col.data_type}</span>
                          </div>
                        ))}
                        {tbl.columns.length > 10 && (
                          <span style={{ color: "var(--muted)" }}>
                            + {tbl.columns.length - 10} more column(s)
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
                  <code style={{ fontSize: 12 }}>{activeFileTab}</code>
                  <button type="button" className="secondary" style={{ fontSize: 12, padding: "4px 10px" }} onClick={handleCopyActive}>
                    {copied ? "Copied!" : "Copy Content"}
                  </button>
                </div>
                <pre className="dbs-code-pre">{activeFileContent}</pre>
              </div>
            )}
          </div>
        ) : (
          /* DATABASE STUDIO BUILDER */
          <>
            <div className="dbs-card">
              <div className="dbs-topbar" style={{ marginBottom: 12 }}>
                <div>
                  <h2 style={{ margin: 0, fontSize: 18 }}>
                    {config.mode === "new"
                      ? "Design a Production Database from Scratch"
                      : "Audit, Fix, Upgrade & Seed an Existing Database"}
                  </h2>
                  <p style={{ margin: "3px 0 0", fontSize: 12, color: "var(--muted)" }}>
                    Powered by Principal DBA Agents + Live MySQL 8.4 / SQLite Execution Verifier.
                    Every DB saves a reusable <code>db_contract.json</code> for Full-Stack Apps.
                  </p>
                </div>
                <div className="row" style={{ gap: 8 }}>
                  <input
                    className="input"
                    style={{ width: 190 }}
                    value={slug}
                    onChange={(e) => setSlug(e.target.value)}
                    placeholder="car-dealership-db"
                    title="Database workspace slug"
                  />
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => void handleAnalyze(false)}
                    disabled={analyzing || generating || !prompt.trim()}
                  >
                    {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
                  </button>
                  <button
                    type="button"
                    className="approve"
                    onClick={() => void handleGenerate()}
                    disabled={analyzing || generating || !prompt.trim()}
                  >
                    {generating ? "Generating & Verifying..." : "2. Generate & Verify DB"}
                  </button>
                </div>
              </div>

              <textarea
                className="input"
                rows={4}
                style={{ width: "100%", resize: "vertical" }}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder={
                  config.mode === "new"
                    ? "Example: Design a MySQL 8.4 database for a car dealership website selling new and used vehicles with VIN tracking, multiple photos, trim features, customer test-drive bookings, trade-in quotes, sales orders, staff roles, and audit logs..."
                    : "Example: Audit my existing SQL schema for normalization issues, missing foreign keys/indexes, weak price/date data types, generate safe Up/Down upgrade migrations, and create realistic seed data..."
                }
              />

              {config.mode === "audit_upgrade" && (
                <div style={{ marginTop: 12 }}>
                  <div className="row" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                    <label style={{ fontSize: 12, fontWeight: 600 }}>
                      Existing Schema (.sql, .prisma, models.py)
                    </label>
                    <div>
                      <input
                        ref={fileInputRef}
                        type="file"
                        accept=".sql,.prisma,.py,.txt,.md"
                        style={{ display: "none" }}
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f) handleSchemaFileUpload(f);
                        }}
                      />
                      <button
                        type="button"
                        className="secondary"
                        style={{ fontSize: 12, padding: "4px 10px" }}
                        onClick={() => fileInputRef.current?.click()}
                      >
                        Upload Schema File...
                      </button>
                    </div>
                  </div>
                  <textarea
                    className="input"
                    rows={6}
                    style={{ width: "100%", fontFamily: "monospace", fontSize: 12 }}
                    value={existingSchema}
                    onChange={(e) => setExistingSchema(e.target.value)}
                    placeholder="Paste your existing CREATE TABLE statements or upload a .sql file..."
                  />
                </div>
              )}
            </div>

            {/* Engine Selector */}
            <div className="dbs-card">
              <h3 style={{ margin: "0 0 10px", fontSize: 14 }}>Database Engine</h3>
              <div className="dbs-engine-grid">
                {engineEntries.map(([id, info]) => {
                  const eng = id as DbEngine;
                  return (
                    <button
                      key={id}
                      type="button"
                      className={`dbs-select-card ${config.engine === eng ? "active" : ""}`}
                      onClick={() => {
                        setConfig((c) => ({ ...c, engine: eng }));
                        lockField("engine");
                      }}
                    >
                      <strong style={{ fontSize: 13 }}>{info.label}</strong>
                      <span style={{ fontSize: 10, color: info.supports_live_verification ? "#6ee7b7" : "var(--muted)" }}>
                        {info.supports_live_verification ? "Live SQL Verifier" : "Static Linter"}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Domain Preset Selector (4x2 Grid) */}
            {config.mode === "new" && (
              <div className="dbs-card">
                <h3 style={{ margin: "0 0 10px", fontSize: 14 }}>Domain Database Preset</h3>
                <div className="dbs-preset-grid">
                  {presetEntries.map(([id, info]) => {
                    const pid = id as DbDomainPreset;
                    return (
                      <button
                        key={id}
                        type="button"
                        className={`dbs-select-card ${config.domain_preset === pid ? "active" : ""}`}
                        onClick={() => applyPreset(pid)}
                      >
                        <div style={{ fontSize: 18 }}>{info.icon}</div>
                        <strong style={{ fontSize: 12.5 }}>{info.label}</strong>
                        <span style={{ fontSize: 11, color: "var(--muted)", lineHeight: 1.35 }}>
                          {info.blurb}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* DBA Feature Configurator */}
            <div className="dbs-card">
              <h3 style={{ margin: "0 0 12px", fontSize: 14 }}>
                Database Architecture &amp; Features
              </h3>
              <div className="dbs-field-grid">
                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 6 }}>
                    Normalization Level
                  </label>
                  <div className="dbs-chip-row">
                    {(
                      [
                        { id: "3nf", label: "3NF (Standard OLTP)" },
                        { id: "bcnf", label: "BCNF (Strict)" },
                        { id: "star_analytics", label: "Star Schema (Analytics)" },
                      ] as Array<{ id: DbNormalization; label: string }>
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        className={`dbs-chip ${config.normalization === opt.id ? "active" : ""}`}
                        onClick={() => {
                          setConfig((c) => ({ ...c, normalization: opt.id }));
                          lockField("normalization");
                        }}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 6 }}>
                    Primary Key Strategy
                  </label>
                  <div className="dbs-chip-row">
                    {(
                      [
                        { id: "bigint_auto", label: "BIGINT Auto-Increment" },
                        { id: "uuid_v7", label: "UUID v7" },
                        { id: "ulid", label: "ULID" },
                      ] as Array<{ id: DbPrimaryKey; label: string }>
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        className={`dbs-chip ${config.primary_key === opt.id ? "active" : ""}`}
                        onClick={() => {
                          setConfig((c) => ({ ...c, primary_key: opt.id }));
                          lockField("primary_key");
                        }}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 6 }}>
                    Auth &amp; Access Control Tables
                  </label>
                  <div className="dbs-chip-row">
                    {(
                      [
                        { id: "none", label: "None" },
                        { id: "admin_only", label: "Admin Only" },
                        { id: "rbac_full", label: "Users + Roles + Sessions" },
                        { id: "multi_tenant", label: "Multi-Tenant (org_id)" },
                      ] as Array<{ id: DbAuthMode; label: string }>
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        className={`dbs-chip ${config.auth_mode === opt.id ? "active" : ""}`}
                        onClick={() => {
                          setConfig((c) => ({ ...c, auth_mode: opt.id }));
                          lockField("auth_mode");
                        }}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 6 }}>
                    Seed Data &amp; Extra Export
                  </label>
                  <div className="dbs-chip-row">
                    {(
                      [
                        { id: "none", label: "No Seed" },
                        { id: "minimal", label: "Minimal Seed" },
                        { id: "realistic", label: "Realistic Demo Seed" },
                      ] as Array<{ id: DbSeedMode; label: string }>
                    ).map((opt) => (
                      <button
                        key={opt.id}
                        type="button"
                        className={`dbs-chip ${config.seed_mode === opt.id ? "active" : ""}`}
                        onClick={() => {
                          setConfig((c) => ({ ...c, seed_mode: opt.id }));
                          lockField("seed_mode");
                        }}
                      >
                        {opt.label}
                      </button>
                    ))}
                    <select
                      className="input"
                      style={{ width: "auto", padding: "4px 8px", fontSize: 12 }}
                      value={config.export_format}
                      onChange={(e) => {
                        setConfig((c) => ({
                          ...c,
                          export_format: e.target.value as DbExportFormat,
                        }));
                        lockField("export_format");
                      }}
                    >
                      <option value="docker_compose">SQL + Docker Compose</option>
                      <option value="sql_only">Raw SQL Only</option>
                      <option value="sqlalchemy">SQL + SQLAlchemy ORM</option>
                      <option value="prisma">SQL + Prisma Schema</option>
                      <option value="laravel_php">SQL + PHP/Laravel Migrations</option>
                    </select>
                  </div>
                </div>
              </div>

              <div style={{ marginTop: 14 }}>
                <label style={{ fontSize: 12, fontWeight: 600, display: "block", marginBottom: 6 }}>
                  Built-In DBA Features
                </label>
                <div className="dbs-chip-row">
                  {FEATURE_LABELS.map((feat) => {
                    const active = config.features[feat.key];
                    return (
                      <button
                        key={feat.key}
                        type="button"
                        className={`dbs-chip ${active ? "active" : ""}`}
                        title={feat.hint}
                        onClick={() => {
                          setConfig((c) => ({
                            ...c,
                            features: { ...c.features, [feat.key]: !active },
                          }));
                          lockField(`features.${feat.key}`);
                        }}
                      >
                        {active ? "✓ " : ""}
                        {feat.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* AI DBA Analysis & Clarifications */}
            {analysis && (
              <div className="dbs-card" style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <div className="dbs-topbar">
                  <div>
                    <div className="row" style={{ gap: 8, alignItems: "center" }}>
                      <h3 style={{ margin: 0, fontSize: 15 }}>DBA Readiness Analysis</h3>
                      <span className={`dbs-pill ${analysis.is_sufficient ? "ok" : "warn"}`}>
                        {analysis.is_sufficient
                          ? `READY (${analysis.readiness_score}%)`
                          : `NEEDS CLARIFICATION (${analysis.readiness_score}%)`}
                      </span>
                    </div>
                    <p style={{ margin: "4px 0 0", fontSize: 12.5, color: "var(--muted)" }}>
                      {analysis.understanding}
                    </p>
                  </div>
                  <button
                    type="button"
                    className="approve"
                    onClick={() => void handleGenerate()}
                    disabled={generating}
                  >
                    {generating ? "Generating & Verifying..." : "Generate & Verify Database →"}
                  </button>
                </div>

                {analysis.proposed_entities.length > 0 && (
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 6 }}>
                      Proposed Tables ({analysis.proposed_entities.length})
                    </div>
                    <div className="dbs-table-grid">
                      {analysis.proposed_entities.map((ent) => (
                        <div key={ent.name} className="dbs-entity-card">
                          <strong style={{ fontSize: 13 }}>{ent.name}</strong>
                          <span style={{ fontSize: 11, color: "var(--muted)" }}>{ent.purpose}</span>
                          <code style={{ fontSize: 11, color: "#7dd3fc" }}>
                            {ent.key_columns.join(", ")}
                          </code>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {analysis.questions.length > 0 && (
                  <div>
                    <div className="row" style={{ justifyContent: "space-between", marginBottom: 8 }}>
                      <strong style={{ fontSize: 13 }}>
                        DBA Clarifying Questions ({analysis.questions.length})
                      </strong>
                      <button
                        type="button"
                        className="secondary"
                        style={{ fontSize: 12, padding: "4px 10px" }}
                        onClick={() => void handleAnalyze(true)}
                        disabled={analyzing}
                      >
                        {analyzing ? "Re-analyzing..." : "Apply Answers & Re-Analyze"}
                      </button>
                    </div>
                    <div className="dbs-field-grid">
                      {analysis.questions.map((q) => (
                        <div key={q.id} className="dbs-entity-card">
                          <strong style={{ fontSize: 12.5 }}>{q.question}</strong>
                          <span style={{ fontSize: 11, color: "var(--muted)" }}>{q.why}</span>
                          <div className="dbs-chip-row">
                            {q.options.map((opt) => (
                              <button
                                key={opt}
                                type="button"
                                className={`dbs-chip ${answers[q.id] === opt ? "active" : ""}`}
                                onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                              >
                                {opt}
                              </button>
                            ))}
                          </div>
                          <input
                            className="input"
                            style={{ fontSize: 12 }}
                            value={answers[q.id] || ""}
                            placeholder="Or type your custom answer..."
                            onChange={(e) =>
                              setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                            }
                          />
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
