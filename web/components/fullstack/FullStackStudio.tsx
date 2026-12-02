"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import type { LlmOverrides, LlmProviderOption } from "@/lib/api";
import {
  DbContract,
  DbProjectSummary,
  getDatabaseProject,
  listDatabaseProjects,
} from "@/lib/db-api";
import { analyzeFullStack, buildFullStack, getFullStackRegistry } from "@/lib/fullstack-api";
import {
  FsAdminModule,
  FsApiStyle,
  FsArchetype,
  FsArchitecturePattern,
  FsAuthMode,
  FsBackendStack,
  FsCornerStyle,
  FsDbEngine,
  FsDeployTarget,
  FsFrontendTier,
  FsGateMode,
  FsNormalization,
  FsPrimaryKey,
  FsPublicPage,
  FsRegistration,
  FsRegistry,
  FsReviewDepth,
  FsSurfaceStyle,
  FsTestDepth,
  FsThemePreset,
  FullStackAnalyzeResponse,
  FullStackStudioConfig,
  createDefaultFullStackConfig,
} from "@/lib/fullstack-types";
import "./fullstack-studio.css";

const DRAFT_KEY = "factory_fullstack_draft_v1";

const STEPS = [
  { id: 1, label: "Brief & Domain" },
  { id: 2, label: "Backend & API" },
  { id: 3, label: "Database" },
  { id: 4, label: "Auth & RBAC" },
  { id: 5, label: "UI & Admin" },
  { id: 6, label: "Verify & Deploy" },
] as const;

const PUBLIC_PAGE_OPTIONS: { id: FsPublicPage; label: string }[] = [
  { id: "home", label: "Home / Landing" },
  { id: "catalog", label: "Dynamic Catalog / Search" },
  { id: "detail", label: "Item Detail View" },
  { id: "booking_form", label: "Booking / Order Form (DB)" },
  { id: "login_register", label: "Login / Register Portal" },
  { id: "profile", label: "User Profile / My Records" },
  { id: "about", label: "About Page" },
  { id: "contact", label: "Contact Page" },
  { id: "legal", label: "Legal / Privacy Docs" },
];

const ADMIN_MODULE_OPTIONS: { id: FsAdminModule; label: string }[] = [
  { id: "admin_shell", label: "Protected Admin Shell (/admin)" },
  { id: "entity_crud", label: "Entity CRUD Tables & Modals" },
  { id: "kpi_cards", label: "KPI Analytics Overview" },
  { id: "user_role_manager", label: "User & Role Manager" },
  { id: "audit_log_viewer", label: "Audit Log Viewer" },
  { id: "csv_export", label: "CSV Export" },
];

const THEME_PRESETS: { id: FsThemePreset; label: string }[] = [
  { id: "auto", label: "Auto (AI-matched)" },
  { id: "nebula-glass", label: "Nebula Glass" },
  { id: "arctic-saas", label: "Arctic SaaS" },
  { id: "emerald-studio", label: "Emerald Studio" },
  { id: "warm-editorial", label: "Warm Editorial" },
  { id: "sunset-coral", label: "Sunset Coral" },
  { id: "ocean-enterprise", label: "Ocean Enterprise" },
  { id: "cyber-neon", label: "Cyber Neon" },
  { id: "minimal-mono", label: "Minimal Mono" },
];

interface FullStackStudioProps {
  provider: LlmProviderOption;
  llmOverrides: LlmOverrides;
  onOpenDatabaseStudio: () => void;
  onRunCreated: (runId: string) => void;
  apiOnly?: boolean;
}

export function FullStackStudio({
  provider,
  llmOverrides,
  onOpenDatabaseStudio,
  onRunCreated,
  apiOnly = false,
}: FullStackStudioProps) {
  const draftStorageKey = apiOnly ? "factory_backend_api_draft_v1" : DRAFT_KEY;
  const visibleSteps = useMemo(
    () => (apiOnly ? STEPS.filter((s) => s.id !== 5) : STEPS),
    [apiOnly]
  );

  const [step, setStep] = useState<number>(1);
  const [registry, setRegistry] = useState<FsRegistry | null>(null);
  const [dbProjects, setDbProjects] = useState<DbProjectSummary[]>([]);
  const [attachedContract, setAttachedContract] = useState<DbContract | null>(null);

  const [config, setConfig] = useState<FullStackStudioConfig>(() => {
    const base = createDefaultFullStackConfig("custom");
    if (apiOnly) {
      return {
        ...base,
        project_name: "my-backend-api",
        frontend: { ...base.frontend, public_pages: [], admin_modules: [] },
      };
    }
    return base;
  });
  const [prompt, setPrompt] = useState("");
  const [targetDir, setTargetDir] = useState("");
  const [newRoleInput, setNewRoleInput] = useState("");
  const [hydrated, setHydrated] = useState(false);

  const [analyzing, setAnalyzing] = useState(false);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<FullStackAnalyzeResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [launchedRunId, setLaunchedRunId] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Hydrate draft from localStorage + fetch registry & Database Studio projects
  useEffect(() => {
    try {
      const saved = localStorage.getItem(draftStorageKey);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed?.config?.schema_version === 1) {
          const loadedConfig = apiOnly
            ? {
                ...parsed.config,
                frontend: { ...parsed.config.frontend, public_pages: [], admin_modules: [] },
              }
            : parsed.config;
          setConfig(loadedConfig);
          if (typeof parsed.prompt === "string") setPrompt(parsed.prompt);
          if (typeof parsed.targetDir === "string") setTargetDir(parsed.targetDir);
        }
      }
    } catch {
      // ignore invalid draft
    } finally {
      setHydrated(true);
    }

    getFullStackRegistry().then(setRegistry).catch(() => {});
    listDatabaseProjects().then(setDbProjects).catch(() => {});
  }, [draftStorageKey, apiOnly]);

  // Autosave draft
  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(draftStorageKey, JSON.stringify({ config, prompt, targetDir }));
    } catch {
      // ignore quota error
    }
  }, [hydrated, draftStorageKey, config, prompt, targetDir]);

  // Load attached Database Studio project's db_contract.json when selected
  useEffect(() => {
    const slug = config.database.db_project_slug;
    if (config.database.source !== "attach_existing" || !slug) {
      setAttachedContract(null);
      return;
    }
    let cancelled = false;
    getDatabaseProject(slug)
      .then((detail) => {
        if (cancelled) return;
        setAttachedContract(detail.contract);
        if (detail.contract?.tables?.length) {
          setConfig((prev) => ({
            ...prev,
            entities: detail.contract.tables.map((t) => ({
              table: t.name,
              expose_api: true,
              in_admin: true,
            })),
          }));
        }
      })
      .catch(() => {
        if (!cancelled) setAttachedContract(null);
      });
    return () => {
      cancelled = true;
    };
  }, [config.database.source, config.database.db_project_slug]);

  const archetypeEntries = useMemo(() => {
    if (!registry) return [];
    return Object.entries(registry.archetypes) as [FsArchetype, FsRegistry["archetypes"][FsArchetype]][];
  }, [registry]);

  function applyArchetype(archId: FsArchetype) {
    const next = createDefaultFullStackConfig(archId, registry);
    setConfig((prev) => ({
      ...next,
      project_name: prev.project_name || next.project_name,
      backend: prev.backend,
      database: {
        ...next.database,
        source: prev.database.source,
        db_project_slug: prev.database.db_project_slug,
        engine: prev.database.engine,
      },
    }));
  }

  function resetStudio() {
    setConfig(createDefaultFullStackConfig("custom", registry));
    setPrompt("");
    setTargetDir("");
    setAnalysis(null);
    setAnswers({});
    setError(null);
    setLaunchedRunId(null);
    setStep(1);
    try {
      localStorage.removeItem(DRAFT_KEY);
    } catch {
      // ignore
    }
  }

  async function handleFileUpload(file: File) {
    const text = await file.text();
    setPrompt(text.slice(0, 500_000));
  }

  async function handleAnalyze() {
    if (!prompt.trim()) {
      setError("Please describe the Full-Stack web application you want to build first.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzeFullStack(
        {
          project_name: config.project_name.trim() || "my-fullstack-app",
          prompt: prompt.trim(),
          config,
          answers,
        },
        provider,
        llmOverrides
      );
      setAnalysis(res);
      if (
        res.detected_archetype !== "custom" &&
        config.archetype === "custom" &&
        res.detected_confidence >= 0.6
      ) {
        applyArchetype(res.detected_archetype);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleBuild() {
    if (!prompt.trim()) {
      setError("Please enter a project brief before starting the build.");
      return;
    }
    setError(null);
    setBuilding(true);
    try {
      const effectiveConfig: FullStackStudioConfig = apiOnly
        ? {
            ...config,
            frontend: { ...config.frontend, public_pages: [], admin_modules: [] },
          }
        : config;
      const res = await buildFullStack(
        {
          project_name:
            effectiveConfig.project_name.trim() ||
            (apiOnly ? "my-backend-api" : "my-fullstack-app"),
          prompt: prompt.trim(),
          config: effectiveConfig,
          target_dir: targetDir.trim() || null,
          llm_provider: provider,
        },
        provider,
        llmOverrides
      );
      setLaunchedRunId(res.run.id);
      onRunCreated(res.run.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start full-stack build.");
    } finally {
      setBuilding(false);
    }
  }

  function addRole() {
    const clean = newRoleInput.trim().toLowerCase().replace(/[^a-z0-9_-]/g, "");
    if (!clean || config.auth.roles.includes(clean)) return;
    setConfig((prev) => ({
      ...prev,
      auth: { ...prev.auth, roles: [...prev.auth.roles, clean] },
    }));
    setNewRoleInput("");
  }

  function removeRole(role: string) {
    setConfig((prev) => ({
      ...prev,
      auth: { ...prev.auth, roles: prev.auth.roles.filter((r) => r !== role) },
    }));
  }

  function togglePublicPage(page: FsPublicPage) {
    setConfig((prev) => {
      const exists = prev.frontend.public_pages.includes(page);
      const next = exists
        ? prev.frontend.public_pages.filter((p) => p !== page)
        : [...prev.frontend.public_pages, page];
      return { ...prev, frontend: { ...prev.frontend, public_pages: next } };
    });
  }

  function toggleAdminModule(mod: FsAdminModule) {
    setConfig((prev) => {
      const exists = prev.frontend.admin_modules.includes(mod);
      const next = exists
        ? prev.frontend.admin_modules.filter((m) => m !== mod)
        : [...prev.frontend.admin_modules, mod];
      return { ...prev, frontend: { ...prev.frontend, admin_modules: next } };
    });
  }

  const stackLabel =
    registry?.backend_stacks?.[config.backend.stack]?.label ?? config.backend.stack;
  const activeDbLabel =
    config.database.source === "attach_existing" && config.database.db_project_slug
      ? `${config.database.db_project_slug} (${attachedContract?.engine ?? "DB Studio"})`
      : `Inline ${config.database.engine.toUpperCase()} (${config.database.normalization.toUpperCase()})`;

  return (
    <section className="fs-root">
      {/* Header Bar */}
      <div className="fs-header">
        <div className="fs-header-title">
          <h2>{apiOnly ? "Backend API Service Studio" : "Full-Stack Dynamic Web App Studio"}</h2>
          <p>
            {apiOnly
              ? "Configure REST/GraphQL Backend API, verified Database Studio schema, OWASP Auth/RBAC, OpenAPI docs, and turnkey Docker deployment."
              : "Configure Backend API, verified Database Studio schema, OWASP Auth/RBAC, Admin CRUD Dashboard, and turnkey Docker deployment."}
          </p>
        </div>
        <div className="fs-header-actions">
          <span className="fs-pill ok">Draft autosaved</span>
          <button type="button" className="secondary" onClick={onOpenDatabaseStudio}>
            Open Database Studio ↗
          </button>
          <button type="button" className="secondary" onClick={resetStudio}>
            Reset Defaults
          </button>
        </div>
      </div>

      {/* Horizontal Stepper */}
      <nav
        className="fs-stepper"
        aria-label={apiOnly ? "Backend API Studio steps" : "Full-Stack Studio steps"}
      >
        {visibleSteps.map((s, idx) => (
          <button
            key={s.id}
            type="button"
            className={`fs-step-btn ${step === s.id ? "active" : ""}`}
            onClick={() => setStep(s.id)}
          >
            <span className="fs-step-num">{idx + 1}</span>
            <span>{s.label}</span>
          </button>
        ))}
      </nav>

      {error && (
        <div className="fs-card" style={{ borderColor: "rgba(239,68,68,0.5)", color: "#fca5a5" }}>
          <strong>Error:</strong> {error}
        </div>
      )}

      {launchedRunId && (
        <div className="fs-card" style={{ borderColor: "rgba(16,185,129,0.5)", color: "#6ee7b7" }}>
          <strong>Full-Stack Build Launched!</strong> Run ID: <code>{launchedRunId}</code>
        </div>
      )}

      {/* Main 2-Column Workspace */}
      <div className="fs-layout">
        <div className="fs-main">
          {/* STEP 1: BRIEF & ARCHETYPE */}
          {step === 1 && (
            <div className="fs-card">
              <h3>1. Project Identity, Brief &amp; Domain Archetype</h3>
              <p className="fs-card-sub">
                Describe the dynamic web application you want to build, upload a spec, and pick a
                domain preset to pre-populate sensible defaults.
              </p>

              <div className="fs-grid-2">
                <div className="fs-field">
                  <label htmlFor="fs-project-name">Project Name / Slug</label>
                  <input
                    id="fs-project-name"
                    className="fs-input"
                    value={config.project_name}
                    onChange={(e) =>
                      setConfig((prev) => ({ ...prev, project_name: e.target.value }))
                    }
                    placeholder="apex-car-dealership"
                  />
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-target-dir">Custom Workspace Folder (Optional)</label>
                  <input
                    id="fs-target-dir"
                    className="fs-input"
                    value={targetDir}
                    onChange={(e) => setTargetDir(e.target.value)}
                    placeholder="Leave blank for automatic workspace ID"
                  />
                </div>
              </div>

              <div className="fs-field">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <label htmlFor="fs-prompt">Application Requirements Prompt</label>
                  <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                    <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>
                      {prompt.length.toLocaleString()} / 500,000 chars
                    </span>
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".md,.markdown,.txt,.json"
                      style={{ display: "none" }}
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) void handleFileUpload(f);
                      }}
                    />
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      Upload .md / .txt
                    </button>
                  </div>
                </div>
                <textarea
                  id="fs-prompt"
                  className="fs-textarea"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    const f = e.dataTransfer.files?.[0];
                    if (f) void handleFileUpload(f);
                  }}
                  placeholder="Example: Build a full-stack car dealership web app with searchable vehicle inventory, test-drive bookings saved in MySQL, customer login/registration, and a Dealer Admin Dashboard to manage cars and bookings..."
                />
              </div>

              <div className="fs-field">
                <label>Full-Stack Domain Archetype (10 Presets)</label>
                <div className="fs-archetype-grid">
                  {archetypeEntries.map(([id, meta]) => (
                    <button
                      key={id}
                      type="button"
                      className={`fs-choice-card ${config.archetype === id ? "selected" : ""}`}
                      onClick={() => applyArchetype(id)}
                    >
                      <span className="fs-choice-title">{meta.label}</span>
                      <span className="fs-choice-desc">{meta.description}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 2: BACKEND & API */}
          {step === 2 && (
            <div className="fs-card">
              <h3>2. Backend Stack &amp; API Architecture</h3>
              <p className="fs-card-sub">
                Choose the server language, architecture pattern, and REST API capabilities.
              </p>

              <div className="fs-field">
                <label>Backend Stack</label>
                <div className="fs-grid-2">
                  {(
                    [
                      ["fastapi", "Python 3.12 / FastAPI + SQLAlchemy 2", "Flagship: deterministic OWASP auth templates + isolated pytest"],
                      ["php_pdo", "PHP 8.3+ / Strict PDO MVC", "Strict types, prepared statements, php -l verified"],
                      ["node_ts", "Node.js 22 / TypeScript (Express/Fastify + Prisma)", "Strict TS, Zod validation, tsc --noEmit verified"],
                      ["java_spring", "Java 21 / Spring Boot", "Java records, Spring Data JPA, offline JUnit 5 verified"],
                    ] as [FsBackendStack, string, string][]
                  ).map(([id, title, desc]) => (
                    <button
                      key={id}
                      type="button"
                      className={`fs-choice-card ${config.backend.stack === id ? "selected" : ""}`}
                      onClick={() =>
                        setConfig((prev) => ({
                          ...prev,
                          backend: { ...prev.backend, stack: id },
                        }))
                      }
                    >
                      <span className="fs-choice-title">{title}</span>
                      <span className="fs-choice-desc">{desc}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="fs-grid-2">
                <div className="fs-field">
                  <label htmlFor="fs-arch">Architecture Pattern</label>
                  <select
                    id="fs-arch"
                    className="fs-select"
                    value={config.backend.architecture}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        backend: {
                          ...prev.backend,
                          architecture: e.target.value as FsArchitecturePattern,
                        },
                      }))
                    }
                  >
                    <option value="layered">Layered (Router → Service → Repository)</option>
                    <option value="modular_monolith">Modular Monolith (Domain Modules)</option>
                    <option value="hexagonal">Clean / Hexagonal Architecture</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-api-style">API Style</label>
                  <select
                    id="fs-api-style"
                    className="fs-select"
                    value={config.backend.api_style}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        backend: { ...prev.backend, api_style: e.target.value as FsApiStyle },
                      }))
                    }
                  >
                    <option value="rest_openapi">REST JSON + OpenAPI / Swagger</option>
                    <option value="rest_server_rendered">REST + Server-Rendered Templates</option>
                  </select>
                </div>
              </div>

              <div className="fs-field">
                <label>API Capabilities</label>
                <div className="fs-toggle-grid">
                  {(
                    [
                      ["pagination", "Pagination (limit / offset)"],
                      ["search_filtering", "Search & SQL Filtering"],
                      ["sorting", "Multi-column Sorting"],
                      ["structured_errors", "RFC-7807 Structured Errors"],
                      ["healthcheck", "GET /health Endpoint"],
                      ["seed_cli", "Database Seed CLI"],
                    ] as const
                  ).map(([key, label]) => (
                    <label key={key} className="fs-toggle">
                      <input
                        type="checkbox"
                        checked={config.backend[key]}
                        onChange={(e) =>
                          setConfig((prev) => ({
                            ...prev,
                            backend: { ...prev.backend, [key]: e.target.checked },
                          }))
                        }
                      />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 3: DATABASE */}
          {step === 3 && (
            <div className="fs-card">
              <h3>3. Database &amp; Persistence (Database Studio Integration)</h3>
              <p className="fs-card-sub">
                Attach a verified Database Studio project for 1:1 schema binding, or generate and
                verify a new database automatically as Step 0.
              </p>

              <div className="fs-grid-2" style={{ marginBottom: "1rem" }}>
                <button
                  type="button"
                  className={`fs-choice-card ${
                    config.database.source === "attach_existing" ? "selected" : ""
                  }`}
                  onClick={() =>
                    setConfig((prev) => ({
                      ...prev,
                      database: { ...prev.database, source: "attach_existing" },
                    }))
                  }
                >
                  <span className="fs-choice-title">Attach Verified Database Studio Project</span>
                  <span className="fs-choice-desc">
                    Import an existing db_contract.json + schema.sql + seed.sql ({dbProjects.length}{" "}
                    available)
                  </span>
                </button>
                <button
                  type="button"
                  className={`fs-choice-card ${
                    config.database.source === "generate_inline" ? "selected" : ""
                  }`}
                  onClick={() =>
                    setConfig((prev) => ({
                      ...prev,
                      database: { ...prev.database, source: "generate_inline" },
                    }))
                  }
                >
                  <span className="fs-choice-title">Generate &amp; Verify Database Inline</span>
                  <span className="fs-choice-desc">
                    Runs DatabaseArchitectAgent + live SQL verifier automatically as Step 0
                  </span>
                </button>
              </div>

              {config.database.source === "attach_existing" ? (
                <div className="fs-field">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <label htmlFor="fs-db-picker">Select Database Studio Project</label>
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => listDatabaseProjects().then(setDbProjects).catch(() => {})}
                    >
                      Refresh List
                    </button>
                  </div>
                  <select
                    id="fs-db-picker"
                    className="fs-select"
                    value={config.database.db_project_slug}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        database: { ...prev.database, db_project_slug: e.target.value },
                      }))
                    }
                  >
                    <option value="">-- Choose a Database Studio project --</option>
                    {dbProjects.map((p) => (
                      <option key={p.slug} value={p.slug}>
                        {p.slug} ({p.engine.toUpperCase()} · {p.table_count} tables
                        {p.verified ? " · Verified ✓" : ""})
                      </option>
                    ))}
                  </select>

                  {attachedContract && (
                    <div style={{ marginTop: "0.75rem" }}>
                      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                        <span className="fs-pill ok">
                          Contract loaded: {attachedContract.tables.length} tables
                        </span>
                        <span className="fs-pill">Engine: {attachedContract.engine}</span>
                        <span className="fs-pill">Auth: {attachedContract.auth_mode}</span>
                      </div>
                      <table className="fs-entity-table">
                        <thead>
                          <tr>
                            <th>Table</th>
                            <th>Columns</th>
                            <th>Expose CRUD API</th>
                            <th>In Admin UI</th>
                          </tr>
                        </thead>
                        <tbody>
                          {config.entities.map((ent, idx) => {
                            const tbl = attachedContract.tables.find((t) => t.name === ent.table);
                            return (
                              <tr key={ent.table}>
                                <td>
                                  <code>{ent.table}</code>
                                </td>
                                <td style={{ color: "#94a3b8" }}>
                                  {tbl ? tbl.columns.map((c) => c.name).slice(0, 5).join(", ") : "-"}
                                </td>
                                <td>
                                  <input
                                    type="checkbox"
                                    checked={ent.expose_api}
                                    onChange={(e) =>
                                      setConfig((prev) => ({
                                        ...prev,
                                        entities: prev.entities.map((item, i) =>
                                          i === idx ? { ...item, expose_api: e.target.checked } : item
                                        ),
                                      }))
                                    }
                                  />
                                </td>
                                <td>
                                  <input
                                    type="checkbox"
                                    checked={ent.in_admin}
                                    onChange={(e) =>
                                      setConfig((prev) => ({
                                        ...prev,
                                        entities: prev.entities.map((item, i) =>
                                          i === idx ? { ...item, in_admin: e.target.checked } : item
                                        ),
                                      }))
                                    }
                                  />
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              ) : (
                <>
                  <div className="fs-grid-3">
                    <div className="fs-field">
                      <label htmlFor="fs-db-engine">Database Engine</label>
                      <select
                        id="fs-db-engine"
                        className="fs-select"
                        value={config.database.engine}
                        onChange={(e) =>
                          setConfig((prev) => ({
                            ...prev,
                            database: { ...prev.database, engine: e.target.value as FsDbEngine },
                          }))
                        }
                      >
                        <option value="mysql">MySQL 8.4 (InnoDB)</option>
                        <option value="postgresql">PostgreSQL 16</option>
                        <option value="sqlite">SQLite 3 (Embedded)</option>
                        <option value="mariadb">MariaDB 11</option>
                      </select>
                    </div>
                    <div className="fs-field">
                      <label htmlFor="fs-db-norm">Normalization</label>
                      <select
                        id="fs-db-norm"
                        className="fs-select"
                        value={config.database.normalization}
                        onChange={(e) =>
                          setConfig((prev) => ({
                            ...prev,
                            database: {
                              ...prev.database,
                              normalization: e.target.value as FsNormalization,
                            },
                          }))
                        }
                      >
                        <option value="3nf">3NF (Recommended)</option>
                        <option value="2nf">2NF (Pragmatic)</option>
                      </select>
                    </div>
                    <div className="fs-field">
                      <label htmlFor="fs-db-pk">Primary Key Strategy</label>
                      <select
                        id="fs-db-pk"
                        className="fs-select"
                        value={config.database.primary_key}
                        onChange={(e) =>
                          setConfig((prev) => ({
                            ...prev,
                            database: {
                              ...prev.database,
                              primary_key: e.target.value as FsPrimaryKey,
                            },
                          }))
                        }
                      >
                        <option value="bigint_auto">BIGINT AUTO_INCREMENT</option>
                        <option value="uuid_v7">UUID v7</option>
                      </select>
                    </div>
                  </div>

                  <div className="fs-toggle-grid">
                    {(
                      [
                        ["timestamps", "created_at / updated_at"],
                        ["soft_deletes", "Soft Deletes (deleted_at)"],
                        ["audit_logs", "Audit Logs Table"],
                        ["seed_data", "Realistic Seed Data"],
                        ["rollback_migrations", "Rollback Down Migrations"],
                      ] as const
                    ).map(([key, label]) => (
                      <label key={key} className="fs-toggle">
                        <input
                          type="checkbox"
                          checked={config.database[key]}
                          onChange={(e) =>
                            setConfig((prev) => ({
                              ...prev,
                              database: { ...prev.database, [key]: e.target.checked },
                            }))
                          }
                        />
                        <span>{label}</span>
                      </label>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {/* STEP 4: AUTH & SECURITY */}
          {step === 4 && (
            <div className="fs-card">
              <h3>4. Authentication, RBAC &amp; OWASP Security</h3>
              <p className="fs-card-sub">
                Configure user authentication, role-based access control, and security hardening.
              </p>

              <div className="fs-grid-2">
                <div className="fs-field">
                  <label htmlFor="fs-auth-mode">Authentication Mode</label>
                  <select
                    id="fs-auth-mode"
                    className="fs-select"
                    value={config.auth.mode}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        auth: { ...prev.auth, mode: e.target.value as FsAuthMode },
                      }))
                    }
                  >
                    <option value="rbac_full">Full User + Admin Accounts (RBAC)</option>
                    <option value="admin_only">Admin-Only Portal</option>
                    <option value="multi_tenant">Multi-Tenant Organizations + RBAC</option>
                    <option value="api_key">API Key Only (X-API-Key)</option>
                    <option value="managed">Managed OAuth 2.0 / OIDC</option>
                    <option value="none">None (Public App)</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-reg">Registration Policy</label>
                  <select
                    id="fs-reg"
                    className="fs-select"
                    value={config.auth.registration}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        auth: { ...prev.auth, registration: e.target.value as FsRegistration },
                      }))
                    }
                  >
                    <option value="open">Open Self-Signup</option>
                    <option value="admin_created">Admin-Created Only</option>
                    <option value="invite_only">Invite-Only</option>
                  </select>
                </div>
              </div>

              <div className="fs-field">
                <label>Application Roles</label>
                <div className="fs-roles-wrap">
                  {config.auth.roles.map((r) => (
                    <span key={r} className="fs-role-chip">
                      {r}
                      <button type="button" onClick={() => removeRole(r)} aria-label={`Remove ${r}`}>
                        ×
                      </button>
                    </span>
                  ))}
                </div>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <input
                    className="fs-input"
                    value={newRoleInput}
                    onChange={(e) => setNewRoleInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        addRole();
                      }
                    }}
                    placeholder="Add custom role (e.g. dealer, staff, manager)"
                  />
                  <button type="button" className="secondary" onClick={addRole}>
                    + Add Role
                  </button>
                </div>
              </div>

              <div className="fs-field">
                <label>OWASP Hardening Controls</label>
                <div className="fs-toggle-grid">
                  {(
                    [
                      ["argon2id", "Argon2id Password Hashing"],
                      ["secure_cookies", "HttpOnly + SameSite Cookies"],
                      ["csrf", "Double-Submit CSRF Tokens"],
                      ["rate_limiting", "Login Rate Limiting"],
                      ["password_reset", "Password Reset Flow"],
                      ["strict_cors", "Strict CORS Allowlist"],
                    ] as const
                  ).map(([key, label]) => (
                    <label key={key} className="fs-toggle">
                      <input
                        type="checkbox"
                        checked={config.auth[key]}
                        onChange={(e) =>
                          setConfig((prev) => ({
                            ...prev,
                            auth: { ...prev.auth, [key]: e.target.checked },
                          }))
                        }
                      />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 5: FRONTEND UI & ADMIN */}
          {step === 5 && (
            <div className="fs-card">
              <h3>5. Frontend UI, Public Pages &amp; Admin Dashboard</h3>
              <p className="fs-card-sub">
                Choose your frontend stack, theme preset, public dynamic views, and protected admin
                modules.
              </p>

              <div className="fs-grid-2" style={{ marginBottom: "1rem" }}>
                <button
                  type="button"
                  className={`fs-choice-card ${
                    config.frontend.tier === "vanilla_vault" ? "selected" : ""
                  }`}
                  onClick={() =>
                    setConfig((prev) => ({
                      ...prev,
                      frontend: { ...prev.frontend, tier: "vanilla_vault" as FsFrontendTier },
                    }))
                  }
                >
                  <span className="fs-choice-title">Enhanced Vanilla HTML5/CSS3/JS + Vault UI</span>
                  <span className="fs-choice-desc">
                    Zero build step, instant preview, reuses js-api-client, ui-auth-portal &amp;
                    ui-admin-dashboard
                  </span>
                </button>
                <button
                  type="button"
                  className={`fs-choice-card ${
                    config.frontend.tier === "react_next" ? "selected" : ""
                  }`}
                  onClick={() =>
                    setConfig((prev) => ({
                      ...prev,
                      frontend: { ...prev.frontend, tier: "react_next" as FsFrontendTier },
                    }))
                  }
                >
                  <span className="fs-choice-title">React / Next.js + TypeScript SPA</span>
                  <span className="fs-choice-desc">
                    Component-driven TypeScript frontend consuming the REST JSON API
                  </span>
                </button>
              </div>

              <div className="fs-grid-3">
                <div className="fs-field">
                  <label htmlFor="fs-theme">WCAG AA Theme Preset</label>
                  <select
                    id="fs-theme"
                    className="fs-select"
                    value={config.frontend.theme_preset}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        frontend: {
                          ...prev.frontend,
                          theme_preset: e.target.value as FsThemePreset,
                        },
                      }))
                    }
                  >
                    {THEME_PRESETS.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-surface">Surface Style</label>
                  <select
                    id="fs-surface"
                    className="fs-select"
                    value={config.frontend.surface_style}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        frontend: {
                          ...prev.frontend,
                          surface_style: e.target.value as FsSurfaceStyle,
                        },
                      }))
                    }
                  >
                    <option value="glass">Glassmorphism</option>
                    <option value="elevated">Elevated Cards</option>
                    <option value="bordered">Crisp Bordered</option>
                    <option value="flat">Minimal Flat</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-corners">Corner Radius</label>
                  <select
                    id="fs-corners"
                    className="fs-select"
                    value={config.frontend.corner_style}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        frontend: {
                          ...prev.frontend,
                          corner_style: e.target.value as FsCornerStyle,
                        },
                      }))
                    }
                  >
                    <option value="balanced">Balanced</option>
                    <option value="rounded">Rounded</option>
                    <option value="sharp">Sharp</option>
                  </select>
                </div>
              </div>

              <div className="fs-field">
                <label>Public Dynamic Pages</label>
                <div className="fs-toggle-grid">
                  {PUBLIC_PAGE_OPTIONS.map((p) => (
                    <label key={p.id} className="fs-toggle">
                      <input
                        type="checkbox"
                        checked={config.frontend.public_pages.includes(p.id)}
                        onChange={() => togglePublicPage(p.id)}
                      />
                      <span>{p.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="fs-field">
                <label>Protected Admin Dashboard Modules</label>
                <div className="fs-toggle-grid">
                  {ADMIN_MODULE_OPTIONS.map((m) => (
                    <label key={m.id} className="fs-toggle">
                      <input
                        type="checkbox"
                        checked={config.frontend.admin_modules.includes(m.id)}
                        onChange={() => toggleAdminModule(m.id)}
                      />
                      <span>{m.label}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* STEP 6: VERIFICATION & DEPLOY */}
          {step === 6 && (
            <div className="fs-card">
              <h3>6. Verification, Approval Gates &amp; Turnkey Docker</h3>
              <p className="fs-card-sub">
                Configure automated testing depth, adversarial security review, and Docker Desktop
                packaging.
              </p>

              <div className="fs-grid-2">
                <div className="fs-field">
                  <label htmlFor="fs-test-depth">Automated Test Suite</label>
                  <select
                    id="fs-test-depth"
                    className="fs-select"
                    value={config.verification.test_depth}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        verification: {
                          ...prev.verification,
                          test_depth: e.target.value as FsTestDepth,
                        },
                      }))
                    }
                  >
                    <option value="standard">Unit + API Integration Tests (Recommended)</option>
                    <option value="comprehensive">Comprehensive (Auth + CRUD + Edge Cases)</option>
                    <option value="smoke">Smoke Tests Only</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-review-depth">Adversarial Security Review Depth</label>
                  <select
                    id="fs-review-depth"
                    className="fs-select"
                    value={config.verification.review_depth}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        verification: {
                          ...prev.verification,
                          review_depth: e.target.value as FsReviewDepth,
                        },
                      }))
                    }
                  >
                    <option value="standard">Standard (OWASP + API Contracts)</option>
                    <option value="deep">Deep Adversarial + Auto-Fix</option>
                    <option value="quick">Quick Scan</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-gate-mode">Approval Gate Policy</label>
                  <select
                    id="fs-gate-mode"
                    className="fs-select"
                    value={config.verification.gate_mode}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        verification: {
                          ...prev.verification,
                          gate_mode: e.target.value as FsGateMode,
                        },
                      }))
                    }
                  >
                    <option value="human">Human Design Review Gate (Recommended)</option>
                    <option value="smart_policy">Smart Policy-as-Code (.factory/approvals.yml)</option>
                  </select>
                </div>
                <div className="fs-field">
                  <label htmlFor="fs-deploy-target">Hosting &amp; Docker Packaging</label>
                  <select
                    id="fs-deploy-target"
                    className="fs-select"
                    value={config.verification.deploy_target}
                    onChange={(e) =>
                      setConfig((prev) => ({
                        ...prev,
                        verification: {
                          ...prev.verification,
                          deploy_target: e.target.value as FsDeployTarget,
                        },
                      }))
                    }
                  >
                    <option value="docker_turnkey">
                      Turnkey Docker Desktop (compose + auto-seeded initdb.d)
                    </option>
                    <option value="docker_nginx">Docker + Nginx Reverse Proxy</option>
                    <option value="cloud_guide">Cloud Deployment Guide (AWS / Azure)</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* Full-Width Pre-Flight AI Readiness & Clarifying Q&A Panel */}
          {analysis && (
            <div className="fs-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                <h3 style={{ margin: 0 }}>
                  Pre-Flight Readiness: {analysis.readiness_score} / 100
                </h3>
                <span className={`fs-pill ${analysis.is_sufficient ? "ok" : "warn"}`}>
                  {analysis.is_sufficient ? "Ready to Build ✓" : "Clarifications Recommended"}
                </span>
              </div>
              <div className="fs-meter">
                <div
                  className="fs-meter-fill"
                  style={{ width: `${Math.min(100, Math.max(0, analysis.readiness_score))}%` }}
                />
              </div>
              <p className="fs-card-sub" style={{ marginBottom: "0.75rem" }}>
                {analysis.understanding}
              </p>

              {analysis.questions.length > 0 && (
                <div>
                  {analysis.questions.map((q) => (
                    <div key={q.id} className="fs-qa-card">
                      <div style={{ fontWeight: 600, fontSize: "0.88rem" }}>{q.question}</div>
                      <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginTop: "0.2rem" }}>
                        {q.why}
                      </div>
                      <div className="fs-qa-options">
                        {q.options.map((opt) => (
                          <button
                            key={opt}
                            type="button"
                            className={`fs-opt-btn ${answers[q.id] === opt ? "selected" : ""}`}
                            onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                          >
                            {opt}
                            {q.recommended === opt ? " ★" : ""}
                          </button>
                        ))}
                      </div>
                      <input
                        className="fs-input"
                        value={answers[q.id] || ""}
                        onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                        placeholder="Or type a custom answer..."
                      />
                    </div>
                  ))}
                  <button
                    type="button"
                    className="secondary"
                    disabled={analyzing}
                    onClick={() => void handleAnalyze()}
                  >
                    {analyzing ? "Re-analyzing..." : "Apply Clarifications & Re-Analyze"}
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Step Footer Navigation */}
          <div className="fs-footer-nav">
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <button
                type="button"
                className="secondary"
                disabled={visibleSteps.findIndex((s) => s.id === step) <= 0}
                onClick={() => {
                  const idx = visibleSteps.findIndex((s) => s.id === step);
                  if (idx > 0) setStep(visibleSteps[idx - 1].id);
                }}
              >
                ← Back
              </button>
              <button
                type="button"
                className="secondary"
                disabled={visibleSteps.findIndex((s) => s.id === step) >= visibleSteps.length - 1}
                onClick={() => {
                  const idx = visibleSteps.findIndex((s) => s.id === step);
                  if (idx >= 0 && idx < visibleSteps.length - 1) setStep(visibleSteps[idx + 1].id);
                }}
              >
                Next Step →
              </button>
            </div>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              <button
                type="button"
                className="secondary"
                disabled={analyzing}
                onClick={() => void handleAnalyze()}
              >
                {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
              </button>
              <button
                type="button"
                className="approve"
                disabled={building || !prompt.trim()}
                onClick={() => void handleBuild()}
              >
                {building ? "Starting Build..." : "2. Create & Start Full-Stack Build"}
              </button>
            </div>
          </div>
        </div>

        {/* Right Sticky Live Compilation Rail */}
        <aside className="fs-rail" aria-label="Full-Stack Compilation Summary">
          <h3>Live Compilation Rail</h3>
          <div className="fs-rail-row">
            <span>Project</span>
            <span>{config.project_name || "my-fullstack-app"}</span>
          </div>
          <div className="fs-rail-row">
            <span>Archetype</span>
            <span>{registry?.archetypes?.[config.archetype]?.label ?? config.archetype}</span>
          </div>
          <div className="fs-rail-row">
            <span>Backend</span>
            <span>{stackLabel}</span>
          </div>
          <div className="fs-rail-row">
            <span>Database</span>
            <span>{activeDbLabel}</span>
          </div>
          <div className="fs-rail-row">
            <span>Auth &amp; Roles</span>
            <span>
              {config.auth.mode} ({config.auth.roles.join(", ") || "none"})
            </span>
          </div>
          <div className="fs-rail-row">
            <span>Frontend</span>
            <span>
              {config.frontend.tier === "vanilla_vault" ? "Vanilla + Vault UI" : "React / Next.js"}
            </span>
          </div>
          <div className="fs-rail-row">
            <span>Public Pages</span>
            <span>{config.frontend.public_pages.length} selected</span>
          </div>
          <div className="fs-rail-row">
            <span>Admin Modules</span>
            <span>
              {config.auth.mode === "none" ? "Disabled (no auth)" : `${config.frontend.admin_modules.length} active`}
            </span>
          </div>
          <div className="fs-rail-row">
            <span>Deploy Target</span>
            <span>{config.verification.deploy_target}</span>
          </div>

          {analysis?.compiled?.vault_slugs?.length ? (
            <div>
              <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginBottom: "0.35rem" }}>
                Pinned Full-Stack Vault Packs
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
                {analysis.compiled.vault_slugs.map((slug) => (
                  <span key={slug} className="fs-pill">
                    {slug}
                  </span>
                ))}
              </div>
            </div>
          ) : null}

          {analysis?.compiled?.issues?.length ? (
            <div>
              <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginBottom: "0.35rem" }}>
                Consistency Checks
              </div>
              {analysis.compiled.issues.map((iss) => (
                <div
                  key={`${iss.code}-${iss.path}`}
                  className={`fs-pill ${
                    iss.severity === "block" ? "err" : iss.severity === "repair" ? "warn" : ""
                  }`}
                  style={{ display: "block", borderRadius: "8px", marginBottom: "0.35rem" }}
                >
                  {iss.message}
                </div>
              ))}
            </div>
          ) : null}

          <button
            type="button"
            className="secondary"
            disabled={analyzing}
            onClick={() => void handleAnalyze()}
          >
            {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
          </button>
          <button
            type="button"
            className="approve"
            disabled={building || !prompt.trim()}
            onClick={() => void handleBuild()}
          >
            {building ? "Starting Build..." : "2. Create & Start Build"}
          </button>
        </aside>
      </div>
    </section>
  );
}
