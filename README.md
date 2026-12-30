# Personal AI Software Factory

A local-first, autonomous multi-agent software engineering platform built as a modular monolith (FastAPI, SQLAlchemy 2 async, MySQL 8.4, and LangGraph) with an isolated disposable test runner and a Next.js 15 dashboard. Designed to build production-grade web applications from scratch as well as forensically analyze, refactor, and repair existing codebases with automated verification and human approval gates.

## Roadmap & Current Progress

- [x] **Phase 1: Foundation & Infrastructure** — Completed & verified
- [x] **Phase 2: Core Agent Framework & Orchestrator** — Completed & verified
- [x] **Post-Phase 2 Audit & Hardening** — Completed (4 fixes, 37 tests)
- [x] **Phase 3: MVP Agent Pipeline (Build From Scratch)** — Completed (59 tests)
- [x] **Phase 4: Existing Project Ingestion** — Completed (65 tests)
- [x] **Phase 5: Web UI (Next.js)** — Completed & upgraded (67 backend tests + Next.js build verified)
- [x] **Phase 6A: Automated Test Execution & Self-Healing Loop** — Completed (71 backend tests)
- [x] **Phase 6B: Reviewer Feedback Loop (`changes_requested` Rework)** — Completed (73 backend tests)
- [x] **Phase 6C: Startup Recovery & Security Reviewer Agent** — Completed (75 backend tests)
- [x] **Phase 7A: Full-Stack & Multi-Language Support** — Completed (79 backend tests)
- [x] **Phase 7B: Ingest-to-Refactor (Apply Fixes on Existing Apps) & Diff Viewer** — Completed (86 backend tests + Next.js build + live Todo API acceptance verified)
- [x] **Multi-Provider LLM Support & In-UI Key Overrides** — Completed (Gemini, OpenAI, Anthropic, **OpenRouter [DeepSeek V4.1 Flash, Qwen 3.8 Flash / Flash Next, Kimi K3.1 Pro, `openrouter/free` with exact `usage.cost` & optional ZDR privacy routing]**, Ollama, Offline Demo + ephemeral `X-LLM-*` headers)
- [x] **Pre-Flight Analysis Gate, Blueprints & Folder Pickers** — Completed (94 backend tests + gated `POST /runs/analyze` + `blueprint.py` + folder upload/export)
- [x] **Multi-Language Isolated Test Runner Profiles** — Completed (Python pytest, TS/JS `tsc --noEmit`, PHP lint, Java JUnit 5 Maven offline cache)
- [x] **Upgrade 1: GitHub Remote Push & Sync with Token Sanitization** — Completed (One-click push to remote Git repositories)
- [x] **Upgrade 4: In-Dashboard Live Web Preview** — Completed (Multi-device viewports: Desktop, Tablet, Mobile)
- [x] **Upgrade 5: One-Click Step Rollback & Git Undo** — Completed (Instant rewind to any task checkpoint)
- [x] **Requirements File Upload & Drag-and-Drop (.md, .txt)** — Completed (500k-char capacity + MySQL MEDIUMTEXT)
- [x] **Upgrade 2: Dedicated Auth & Identity Agent** — Completed & verified (OWASP-compliant AuthN/AuthZ, Argon2id, RBAC, CSRF, rate limiting; runner-verified templates)
- [x] **Phase B: Polyglot Scanner, Surgical Patching & Workspace Iteration** — Completed (Web/Mobile symbol & route extraction, search-and-replace editing up to 48 KB/file, `POST /runs/{id}/iterate` + UI)
- [x] **Phase C: HTML/CSS/Asset & Config Runner QA + Cross-Platform Mobile** — Completed (HTML5/CSS/local-asset & JSON/YAML runner checks, React Native/Expo, Flutter/Dart, Cloud Edge blueprints)
- [x] **Code Inspector & Improver Tab** — Completed (Standalone `POST /inspect` tab for full files & partial snippets: zero-token static checks, security/alignment/bug audit, upgrade suggestions, rewrite & unified diff; **140 tests**)
- [x] **Dynamic Specialist Expert System (Option A)** — Completed (10 cohesive domain expert packs: Python, PHP, Node/TS, Java, Web UI, React/Next.js, Mobile, SQL, DevOps, General; dynamic prompt routing & UI badge integration; **161 tests**)
- [x] **Turnkey Docker Desktop Environment & DevOps Agent** — Completed (Docker-out-of-Docker bridge, automated host port conflict resolution, dedicated DevOps agent for self-contained compose/Dockerfile/env packaging, and interactive Next.js management panel with live container logs; **169 tests**)
- [x] **Upgrade 3: Universal Code & Asset Vault (v2)** — Completed (Zero-token reusable component & style library with structured `VaultMetadata` (`tier`, `stack`, `tokens_used`, `adaptable_slots`), YAML frontmatter blueprint auto-ingestor `POST /vault/ingest-blueprint`, stack-aware scored selector preventing cross-stack pollution, and automatic `docs/vault_manifest.md` handoff to Architect/Backend/Frontend agents; **192 tests**)
- [x] **3-Tier Visual Media & Asset System** — Completed (Tier 1 zero-token Vault SVG icon/hero/placeholder pack + Tier 2 curated photography rules in `FrontendAgent` + Tier 3 on-demand Google Imagen generator with safe SVG fallback & `docs/media_manifest.md`; **180 tests**)
- [x] **Adversarial Code & Security Review with Auto-Fix** — Completed (3-lens review: Security/OWASP, Frontend↔Backend API contracts, Logic & Edge Cases; configurable `quick | standard | deep` depth; strict separation-of-duties auto-fix via `BackendAgent.repair` & `FrontendAgent.repair`; **183 tests**)
- [x] **Policy-as-Code Smart Approval Gates (`.factory/approvals.yml`)** — Completed (Zero-token deterministic Python gate evaluator: auto-approves low-risk runs with full `GateDecision` audit trail while enforcing human approval on auth, migrations, billing, sensitive paths, excess files, or verified CRITICAL/HIGH review blockers; **188 tests**)
- [x] **Theme & Style Preset Engine + UI Swatch Picker** — Completed (8 WCAG 2.1 AA presets: `nebula-glass`, `arctic-saas`, `warm-editorial`, `emerald-studio`, `sunset-coral`, `ocean-enterprise`, `cyber-neon`, `minimal-mono`; 4 surface styles, 3 corner profiles, optional custom brand hex colors, `GET /vault/themes`, automatic `theme-preset.css` injection + Batch 1 `ui-theme-switcher` sync, and interactive Next.js color-swatch picker; **197 tests**)
- [x] **Studio S1/S2: Dashboard Layout Overhaul & No-Overflow Polish** — Completed (Zero horizontal scroll, flexible layout, + New Project / Clear View, full-width readiness & clarification cards)
- [x] **Studio S3: Dynamic, Domain-Aware Project Studio** — Completed (5-step visual configurator, 10 full-stack-ready archetypes in 5×2 grid, 18+ Vault blueprints, deterministic resolver, Auto/Locked controls, live compilation rail, draft autosave; **227 tests**)
- [x] **Blueprint & UI Design Overhauls (Contact Hub, Map Loader, Legal Reader, Clean Footer)** — Completed (Stacked centered cards for `page-contact-hub`, direct Google Maps fallback embed on click for `ui-location-hours`, clean non-redundant footer in `ui-static-header-footer`, full-width 1200px reader for `page-legal-docs`)
- [x] **Dedicated Database Studio: Phase DB-1 (Engine Schemas, Presets & AI DBA Agents)** — Completed (6 SQL/NoSQL engines, 8 domain presets, 7 DBA feature flags, `DatabaseAnalystAgent` & `DatabaseArchitectAgent`; **233 tests**)
- [x] **Dedicated Database Studio: Phase DB-2 (Live MySQL/SQLite Verifier, Self-Healing & API)** — Completed (Automated execution against live disposable MySQL 8.4 temp DB & SQLite in-memory, syntax linter, up to 2 self-healing auto-repair cycles, `/databases` REST API; **243 tests**)
- [x] **Dedicated Database Studio: Phase DB-3 (Database Studio Dashboard, Tabs & Contracts)** — Completed (Dedicated top-level dashboard tab, live prompt analyzer, schema customizer, engine selector, syntax-highlighted editor, `.zip` exporter, and canonical `db_contract.json` ready for Full-Stack Dynamic Web App Mode)
- [x] **Full Forensic Agent Modernization (P0 / P1 / P2)** — Completed (Least-privilege MySQL verifier, OWASP `AuthAgent` template hardening, `SecurityReviewer` secret-leak guard + rollback + `approvals.py` sync, `BaseAgent` error-feedback retries, cross-provider LLM JSON Schema sanitizer + Anthropic/Ollama vision support, unique `AgentRole`s for all 15 agents; **278/278 tests green**)
- [x] **Full-Stack Dynamic Web App Mode (Phases FS-1 through FS-5)** — Completed (Dedicated **`Full-Stack Studio`** top-level tab with 6-step configurator, 10 full-stack archetypes, 4 backend stacks [FastAPI, PHP 8.3 PDO, Node 22 TS, Java 21 Spring Boot], live Database Studio project picker + Step 0 inline DB generation, 3 zero-token Full-Stack Vault packs [`js-api-client`, `ui-auth-portal`, `ui-admin-dashboard`], `AuthAgent` ↔ `db_contract.json` reconciliation, `/fullstack` REST API, and turnkey Docker `initdb.d` auto-seeding; **303+ tests green**)
- [x] **Multi-Workspace Frontend Architecture (Phases 1–3)** — Completed (Monolith decomposition of `page.tsx` into `web/components/runs/*` & `web/components/layout/*`, **`LauncherHub`** on `/`, scoped build routes `/create/static-web`, `/create/dynamic-web`, `/create/backend-api` (`apiOnly` mode), `/create/mobile-app` (`MobileAppComposer`), `/projects`, `/projects/[id]`, `/databases`, `/inspector`, `/refactor`, Admin Control Plane `/admin/master`, `/admin/docker`, `/admin/vault`, `/admin/settings`, centralized `LlmSettingsProvider`, and `runs.workspace_profile` Alembic `0006`)
- [x] **Multi-User Authentication & Backend RBAC (Phase 4 — Option A, Strict Single-Admin)** — Completed (Opt-in `AUTH_ENABLED=true`, salted **Argon2id** password hashing, 256-bit `HttpOnly` DB-backed sessions + instant revocation, Alembic `0007` [`users`, `user_sessions`, `runs.owner_user_id`], one-time locked `/setup` wizard, `/login`, `/change-password`, Admin-provisioned `/admin/users` console, per-user run ownership isolation, and Admin-only `/docker/*` & mutating `/vault/*` guards)
- [x] **Adaptive Agent Intelligence Engine (AAIE v2.0 — Stages 1–4)** — Completed (Zero-token canonical capability catalogue & deterministic gap detector across specialist packs + 15 pipeline roles, Alembic `0008` [`specialist_profiles`, `adaptive_decisions`, `specialist_metrics`], declarative dynamic specialist profile factory + 6-point policy/file-scope/anti-injection validator, `BaseAgent` dynamic profile injection, deterministic failure classifier & escalation, `RunInspector` Adaptive Decisions timeline, evidence-based performance metrics with `≥ 3` minimum-sample rule, opt-in safe `Backend || Frontend` parallel execution with disjoint ownership guard, and `/admin/agents` Workforce UI)
- [x] **Enterprise Factory v3.0 (Stages E1–E5)** — Completed (**Stage E1**: Bounded Workspace Tool Loop `AgentToolGateway` + `BaseAgent.run_with_tools()` with OWASP LLM06 secret blocklist & role write prefixes; **Stage E2**: Per-Task Execution Engine `task_executor.py` breaking the 25-file ceiling via ordered `docs/tasks.md` waves; **Stage E3**: Multi-Stage Programme Mode with Alembic `0009` [`programmes`, `programme_stages`], shared workspace repository, zero-token `stages.md` importer, strict sequential stage gates & `/programmes` UI; **Stage E4**: Contract-First OpenAPI → TypeScript Sync `contract_sync.py` via zero-RCE Python AST + QA `tsc` verification; **Stage E5**: Offline Runner v2 `/capabilities`, offline `tsc --noEmit`, pre-warmed `numpy`/`pandas`, and 3 AI/Data AAIE specialist packs [`rag_pgvector`, `python_analytics_pandas`, `react_vite_bi`])
- [x] **Enterprise Factory v3.5 — Autonomous Governance & Telemetry (K1–K4)** — Completed (**K1**: One-click `auto_start` stage execution in `/programmes`, live 4s polling, auto-populated 4/5 gate evidence from QA/Security/Contract Sync, automatic `git tag stage-NN` on approval & one-click Git+DB rollback; **K2**: Live **Execution Telemetry Panel** (`GET /runs/{id}/telemetry` + `ExecutionTelemetryCard`) surfacing E1 Tool Audit, E2 Sub-Task Waves, and E4 Contract Sync in `RunInspector`; **K3**: One-Click **Stage Smoke-Test Verifier** (`smoke_tester.py` + `POST /programmes/{id}/stages/{stage_id}/smoke-test`) booting generated `docker-compose.yml` stacks, probing `/health`, capturing logs & tearing down cleanly; **K4**: **Cross-Stage Regression Baseline Guard** blocking auto-approval on test count drops + one-click **Executive Delivery Dossier (.md)** export → **13 built-in specialists, 18 Next.js routes, 347+ backend tests green**)
- [ ] **Phase 6D: Redis Job Queue & Qdrant Semantic Search** — Optional scale-up

---

## System Overview & Architecture

The Personal AI Software Factory functions as a complete software engineering department running locally inside your workstation. Instead of generating unvalidated code snippets in a vacuum, it organizes autonomous LLM agents into an orchestrated pipeline where every decision, architecture document, code file, and test report is versioned, verified in an isolated container, and governed by human approval gates.

```
                           +----------------------------------------------------+
                           |             Next.js 15 Web Dashboard               |
                           |   (Runs, Gates, Diff Viewer, Live Preview, Push)   |
                           +-------------------------+--------------------------+
                                                     | HTTP / REST
                                                     v
+----------------------------------------------------+--------------------------------------------------+
|                                        FastAPI Core Gateway                                            |
|                                                                                                        |
|  +--------------------+   +-----------------------+   +--------------------+   +--------------------+  |
|  |   LangGraph Hub    |   |  Pre-Flight Analysis  |   |   Git Versioning   |   |  Artifact Storage  |  |
|  |   & Spoke Engine   |   |     Gate & Scanners   |   |   & Step Rollback  |   |   & Path Sandbox   |  |
|  +---------+----------+   +-----------------------+   +--------------------+   +--------------------+  |
|            |                                                                                           |
|            v                                                                                           |
|   +--------+---------------------------------------------------------------------------------------+   |
|   | 10 Domain Agents: PM, Architect, Auth, Tech Lead, Backend, Frontend, QA, Security, Code Analyst, PA |   |
|   +------------------------------------------------------------------------------------------------+   |
+-------------------+-------------------------------------------------------------------+---------------+
                    |                                                                   |
                    | Snapshot Payload (HTTP)                                           | SQL (aiomysql)
                    v                                                                   v
+-------------------+--------------------+                             +----------------+---------------+
|     Hardened Isolated Test Runner      |                             |           MySQL 8.4            |
| (Network: None, Read-Only, POSIX Caps) |                             | (Runs, Tasks, Artifacts, Gates)|
|  Python | TypeScript | PHP | Java JUnit|                             +--------------------------------+
+----------------------------------------+
```

### The 11 Specialized Domain Agents

| Agent | Role | Input Sources | Primary Output Artifacts |
|---|---|---|---|
| **Prompt Analyst** | Pre-Flight Gatekeeper | User prompt, answers, optional repo scan | Requirement sufficiency score (`0-100`), clarifying Q&A, and stack recommendations. |
| **Product Manager** | Requirements Architect | Approved prompt & clarified answers | `docs/prd.md` (goals, user stories, functional/non-functional scope). |
| **Architect** | Systems & Data Architect | `docs/prd.md` + Engineering Blueprints | `docs/architecture.md` (components, data models, endpoints, stack decisions). |
| **Tech Lead** | Task Planner & Coordinator | `docs/prd.md`, `docs/architecture.md`, `docs/repo_map.md` | `docs/tasks.md` (ordered, dependency-tracked implementation steps). |
| **Backend Engineer** | Backend & API Implementer | Architecture, tasks, earlier code, repair feedback | Server source files (`app/`, `src/`, etc.), configs, database migrations, tests. |
| **Frontend Engineer** | UI & Client Implementer | PRD, architecture, backend notes, UI blueprints | Client source files (`frontend/`), HTML/CSS/JS/React components, `docs/frontend.md`. |
| **QA Verifier** | Automated Test & Repair Loop | Workspace files, test suites, isolated runner | `docs/test_report.md`, multi-cycle self-healing code repair patches (`v2`, `v3`). |
| **Security Reviewer** | Adversarial Code & Security Auditor | Complete workspace source files | `docs/security_review.md` (3-lens OWASP, Frontend↔Backend contracts, logic edge cases; `quick/standard/deep` depth; routes verified CRITICAL/HIGH blockers to specialist auto-fix). |
| **Code Analyst** | Legacy Codebase Forensic Auditor | `docs/repo_map.md` (AST & symbol trees), user goal | `docs/gap_analysis.md` (code defects, missing tests, refactoring roadmap). |
| **Database Analyst** | Database Pre-Flight & Schema Advisor | Natural language database prompt, domain presets, DBA feature toggles | 0–100 sufficiency score, clarifying DBA questions, recommended engine, entity list, 3NF schema strategy. |
| **Database Architect** | Production DDL & Data Architect | Approved schema specification, engine target (MySQL, Postgres, SQLite, MariaDB, SQL Server, Mongo), DBA flags | Production DDL (`schema.sql` / Mongoose models), rich seed data (`seed.sql`), `db_contract.json` canonical contract, and `docs/db_design.md`. |

---

## Two Core Engineering Pipelines

### 1. Build From Scratch (`build_new`)
Creates a full-stack, tested, and audited web application from raw requirements:
```
[Requirements File / Prompt]
         │
         ▼
[1. Prompt Analyst] ──(Score < 85)──> [Clarifying Q&A Interactive Gate]
         │ (Score >= 85)
         ▼
[2. Product Manager] ──> docs/prd.md
         │
         ▼
[3. System Architect] ──> docs/architecture.md
         │
         ▼
[HUMAN GATE: Design Review] ──(Changes Requested)──> [Rework Loop (v2/v3)]
         │ (Approved)
         ▼
[4. Auth & Identity Agent] ──> docs/auth_spec.md, app/auth/**, tests/test_auth_*.py
         │
         ▼
[5. Tech Lead] ──> docs/tasks.md
         │
         ▼
[6. Backend Engineer] ──> Backend source files, configs, tests (integrates auth)
         │
         ▼
[7. Frontend Engineer] ──> Frontend UI (HTML5/CSS3/JS/Next.js/React with CSRF & cookies)
         │
         ▼
[8. QA Verifier] <──> [Isolated Test Runner] (Auto-repairs up to 2 cycles) ──> docs/test_report.md
         │
         ▼
[9. Security Reviewer] ──> docs/security_review.md
         │
         ▼
[Completed Run: Live Web Preview 👁️ | Step Rollback ↺ | Push to GitHub 🚀 | Download .zip 📦]
```

### 2. Ingest Existing Repository & Refactor (`ingest_existing`)
Audits and repairs legacy codebases without touching original source files until explicitly commanded:
```
[Local Folder / Git URL]
         │
         ▼
[Repository Intake & AST Walk] ──> docs/repo_map.md (Classes, methods, imports, routes)
         │
         ▼
[Code Analyst Forensic Audit] ──> docs/gap_analysis.md (Defect identification, test gaps)
         │
         ▼
[HUMAN GATE: Gap Review] ──(Approved)──> [Tech Lead] ──> docs/tasks.md
         │
         ▼
[Audit Completed — "AUDIT ONLY" State]
         │
         ▼ (User clicks "Apply Approved Fix Plan")
[Disposable Working Copy (work/)] ──> Record Git Baseline Commit
         │
         ▼
[Baseline Test Run (Isolated Runner)] ──> e.g. 11 passed, 3 failed
         │
         ▼
[Backend Scoped Repair] (Strictly rejects out-of-scope paths, test tampering, symlinks)
         │
         ▼
[Final Test Run (Isolated Runner)] ──> e.g. 14 passed, 0 failed
         │
         ▼
[Dashboard Git Diff Tab] ──> Line-by-line hunks, test-file indicators, Copy/Download patch
```

---

## Phase 1: Foundation & Infrastructure (Completed)

Phase 1 established the monorepo scaffold, containerized runtime, database schema, typed contracts, and automated test baseline.

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Project & tooling setup | `pyproject.toml`, `uv.lock`, `.python-version` | Pinned Python 3.12 with `uv`, `ruff` linting/formatting, and `pytest` (`pytest-asyncio`, `httpx`, `aiosqlite`). |
| Environment & Git hygiene | `.env.example`, `.gitignore`, `.gitattributes`, `.dockerignore` | Safe env template (secrets excluded from Git) and LF line-ending normalization for Linux containers while keeping PowerShell scripts CRLF. |
| Containerized stack | `Dockerfile`, `docker-compose.yml` | MySQL 8.4 (`utf8mb4`, host port `3307` to avoid local `3306` conflicts) and FastAPI API container on port `8000` with polling hot reload (`WATCHFILES_FORCE_POLLING=true`) and health checks. Redis and Qdrant deferred until needed. |
| Typed configuration | `src/factory/config.py` | `pydantic-settings` configuration loading from `.env` and environment variables. |
| Shared Pydantic v2 schemas | `src/factory/schemas/` | Strict input/output contracts (`common.py`, `run.py`, `task.py`, `artifact.py`), including path-traversal protection for workspace artifacts. |
| Async database & migrations | `src/factory/db/`, `alembic.ini` | SQLAlchemy 2 async (`aiomysql`) models and Alembic migration `0001_initial.py` creating `runs`, `tasks`, `artifacts`, and `gate_decisions` tables in `utf8mb4`. |
| FastAPI gateway | `src/factory/api/` | Application entry point and `GET /health` endpoint that actively runs `SELECT 1` against MySQL (returns `200 {"status": "ok", "db": "ok"}` or `503` when unreachable). |
| Automated tests | `tests/` | 16 baseline tests covering `/health`, Alembic upgrade/downgrade, and Pydantic schema validation rules. |
| Windows PowerShell helpers | `scripts/up.ps1`, `down.ps1`, `test.ps1` | One-command startup, migration, health verification, linting, and testing inside Docker. |

---

## Phase 2: Core Agent Framework & Orchestrator (Completed)

Phase 2 built the reusable multi-agent runtime, provider-agnostic LLM layer, sandboxed workspace tools, token/cost persistence, and the LangGraph Hub-and-Spoke orchestrator.

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Dependencies | `pyproject.toml`, `uv.lock` | Added `langgraph` and `google-genai` (official Gemini SDK) on Python 3.12. |
| LLM client abstraction | `src/factory/llm/` | `LLMClient` ABC (`base.py`), `GeminiLLMClient` (`gemini.py`) with structured JSON schema output, `FakeLLMClient` (`fake.py`) for deterministic zero-cost tests, `estimate_cost_usd` (`pricing.py`), and `create_llm_client` factory. |
| Token & cost tracking | `src/factory/db/migrations/versions/0002_token_usage.py`, `models.py`, `schemas/` | Added `prompt_tokens`, `completion_tokens`, and `estimated_cost_usd` columns to `runs` and `tasks`, exposed in `RunRead`, `RunDetailRead`, and `TaskRead`. |
| Sandboxed workspace & versioned artifacts | `src/factory/tools/` | `WorkspaceTool` confines file reads/writes strictly to `workspaces/<run_id>/` (blocking `../`, absolute paths, Windows drive paths, and symlink escapes). `ArtifactStore` writes files, auto-increments `version` per `(run_id, name)`, and records SHA-256 and byte sizes in `artifacts`. |
| Core agent framework | `src/factory/agents/` | `BaseAgent[T]` abstract class with single-pass structured Pydantic output validation, `AgentContext`, `ArtifactSpec`, `AgentResult`, and `AgentRegistry`. |
| LangGraph Hub-and-Spoke orchestrator | `src/factory/orchestrator/` | `FactoryOrchestrator` (`graph.py`, `state.py`) coordinating `hub`, `spoke`, and `gate_check` nodes against SQLAlchemy persistence, passing prior artifacts downstream, pausing at `awaiting_approval` for human gates, and resuming or cancelling based on `gate_decisions`. |
| Runs & gates API | `src/factory/api/routers/runs.py`, `main.py` | Added `POST /runs`, `GET /runs`, `GET /runs/{run_id}`, and `POST /runs/{run_id}/gates`. |
| Automated tests | `tests/test_llm.py`, `test_workspace.py`, `test_agent.py`, `test_orchestrator.py`, `test_runs_api.py` | Expanded test suite from 16 to 32 tests covering LLM abstraction, workspace boundary security, artifact versioning, `BaseAgent`, LangGraph gate pause/resume/reject, and `/runs` endpoints. |

### Phase 2 Verification Results

- `docker compose up -d --build` — rebuilt `ai-factory-api` with `langgraph` and `google-genai`; both containers `(healthy)`.
- `alembic upgrade head` — migration `0001 -> 0002` applied cleanly; `DESCRIBE runs;` confirmed `prompt_tokens`, `completion_tokens`, and `estimated_cost_usd`.
- `GET http://localhost:8000/health` — returned `{"status": "ok", "db": "ok"}`.
- `ruff check .` and `pytest -v` — all checks passed (32/32 tests green).

---

## Post-Phase 2 Audit & Hardening (Completed)

A full code audit of Phases 1 and 2 was carried out before starting Phase 3. The architecture was confirmed sound; four small defects were found and fixed, each with a regression test (test suite: 32 -> 37).

| # | Problem found | Fix | Location | Test |
|---|---|---|---|---|
| 1 | When an agent step failed after artifact rows had been flushed, the orchestrator committed on a broken transaction, which could persist half-finished artifacts or raise a second error. | The failure path now rolls back first, then re-loads the run and task and marks them `failed` (with the exception type in `result_summary`). | `src/factory/orchestrator/graph.py` | `test_orchestrator_marks_failure_and_rolls_back_partial_artifacts` |
| 2 | `POST /runs/{run_id}/gates` with an unknown `task_id` (or one from another run) caused a database foreign-key error (HTTP 500). | The task is checked first and a clean HTTP 404 is returned. | `src/factory/api/routers/runs.py` | `test_gate_with_unknown_task_returns_404` |
| 3 | `WorkspaceTool` accepted `"."` (the workspace root) or an existing directory as a file path, failing with a raw OS error. | Both now raise `WorkspaceBoundaryError`. | `src/factory/tools/workspace.py` | `test_workspace_rejects_traversal[.]`, `[./]`, `test_workspace_rejects_writing_over_a_directory` |
| 4 | A model name written as `models/gemini-2.5-flash` was not found in the pricing table, so cost was silently logged as `$0`. | The optional `models/` prefix is stripped before the lookup. | `src/factory/llm/pricing.py` | `test_pricing_and_factory` |

### Plan adjustments agreed for Phase 3 (all applied in Phase 3)

- **Git inside the container:** `python:3.12-slim` has no `git`, so it will be added to the `Dockerfile` to allow one Git repository per generated project.
- **Execution model:** a full pipeline makes several LLM calls and can take up to a minute, so `factory run` (CLI) will run synchronously while the HTTP start/resume endpoints will use FastAPI background tasks. Redis stays deferred.
- **Local `.env`:** add a `GEMINI_API_KEY` (the model defaults to `gemini-3.8-flash`) before the first live Gemini run (the offline `LLM_PROVIDER=fake` mode needs neither).

---

## Phase 3: MVP Agent Pipeline — Build From Scratch (Completed)

Phase 3 delivered the first end-to-end vertical slice: four real agents turn one prompt into planning documents and a runnable backend project, with a human approval gate in the middle.

### Pipeline

```
Product Manager -> Architect -> [human gate: design_review] -> Tech Lead -> Backend Engineer
   docs/prd.md     docs/architecture.md                        docs/tasks.md   source files + docs/backend.md
```

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Four domain agents | `src/factory/agents/product_manager.py`, `architect.py`, `tech_lead.py`, `backend.py`, `prompts.py` | Each agent has its own system prompt and Pydantic output schema; structured output is rendered to Markdown deterministically. Later agents receive the earlier documents in their prompt. The Backend agent validates its file set (1-25 files, no duplicates, nothing under `docs/`). |
| Agent robustness | `src/factory/agents/base.py` | One automatic retry when the LLM call fails or returns invalid structured output. |
| Default pipeline | `src/factory/pipelines/build_new.py`, `runner.py` | `BUILD_NEW_STEPS`, the `design_review` gate, the agent registry, and `execute_run`, which starts a new run or continues one that is paused or failed. |
| Failure handling & retry | `src/factory/orchestrator/graph.py` | A failed task is never skipped; resuming a failed run retries from the failed task without redoing earlier work. |
| Git per generated project | `src/factory/tools/git.py`, `Dockerfile` | Each workspace `workspaces/<run_id>/` is its own Git repository with one commit per completed agent step. `git` is installed in the API image. Agents cannot write into `.git`. |
| Execution endpoints | `src/factory/api/routers/runs.py`, `api/deps.py` | `POST /runs/{run_id}/start` and `POST /runs/{run_id}/resume` return `202` and run the pipeline as a background task (poll `GET /runs/{run_id}`). Double starts return `409`, unknown gate names `400`, a missing LLM key `503`. |
| CLI | `src/factory/cli.py`, `pyproject.toml` | `factory run --project <slug> --prompt "<text>" [--provider fake|gemini] [--yes]` runs the whole pipeline, asks for approval at the gate, and prints tasks, artifacts, tokens and cost. |
| Offline demo mode | `src/factory/llm/demo.py`, `fake.py` | `LLM_PROVIDER=fake` (or `--provider fake`) returns canned, schema-valid answers describing a small Todo API, so the pipeline runs with no API key and no cost. |
| Gemini model update | `src/factory/config.py`, `llm/pricing.py`, `llm/gemini.py` | Default model changed from the deprecated `gemini-2.5-flash` to `gemini-3.8-flash`; pricing table refreshed; thinking tokens are counted as output tokens. |
| Automated tests | `tests/test_mvp_agents.py`, `test_pipeline.py`, `test_git.py`, `test_cli.py`, plus additions | Test suite grew from 37 to 59 tests: agent rendering and validation, the full pipeline with gate and retry, HTTP start/resume flows, Git commits, and the CLI. |

### Run the Pipeline

Offline demo (no API key):

```powershell
docker compose exec api factory run --project todo-api --prompt "Build a todo API" --provider fake --yes
```

Live Gemini: put `GEMINI_API_KEY=<your key>` in `.env`, run `docker compose up -d` to reload it, then:

```powershell
docker compose exec api factory run --project todo-api --prompt "Build a REST API for a todo list with due dates"
```

The run pauses at the `design_review` gate so you can read `workspaces\<run_id>\docs\prd.md` and `architecture.md`, then type `a` to approve or `r` to reject. The generated project is in `C:\Personal_Ai_Software_Factory\workspaces\<run_id>\`.

Over HTTP (interactive docs at http://localhost:8000/docs):

1. `POST /runs` with `{"project_name": "todo-api", "prompt": "..."}`
2. `POST /runs/{run_id}/start`, then poll `GET /runs/{run_id}` until `status` is `awaiting_approval`
3. `POST /runs/{run_id}/gates` with `{"gate_name": "design_review", "decision": "approved"}`
4. `POST /runs/{run_id}/resume`, then poll until `status` is `completed`

### Known Limitations (by design, for later phases)

- Live Gemini (`gemini-3.8-flash`) was verified end-to-end on a Todo API prompt (4/4 tasks completed, 15 artifacts, 4 workspace Git commits, 4,781 in / 12,780 out tokens, estimated cost `$0.051511`).
- Generated code is written to disk but not executed or tested by the factory (sandboxed execution is planned for Phase 6).
- A `changes_requested` gate decision keeps the run paused; automatic rework with the reviewer's feedback is not implemented yet.
- Background runs live inside the API process: restarting the container mid-run leaves that run in `running`.

---

## Phase 4: Existing Project Ingestion (Completed)

Phase 4 added the `ingest_existing` workflow so the factory can scan an existing local repository or Git URL, map its code structure, run a forensic gap analysis, pause for human review, and produce an ordered refactoring/improvement plan.

### Pipeline

```
Repository Intake & AST Scan -> Code Analyst -> [human gate: gap_review] -> Tech Lead
   source/ + docs/repo_map.md   docs/gap_analysis.md                        docs/tasks.md
```

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Schema & migration | `src/factory/db/migrations/versions/0003_source_path.py`, `models.py`, `schemas/run.py`, `common.py` | Added `source_path` to `runs` (required when `mode == "ingest_existing"`) and `AgentRole.CODE_ANALYST`. |
| Repository intake | `src/factory/ingestion/intake.py` | Copies a local directory or shallow-clones a Git URL into `workspaces/<run_id>/source`, skipping ignored directories (`.git`, `node_modules`, `.venv`, `__pycache__`, build outputs) and removing nested `.git`. |
| Scanner & AST mapper | `src/factory/ingestion/scanner.py` | Walks the repository with file/size/binary guards, detects languages, extracts Python imports/classes/methods/functions via stdlib `ast` (plus lightweight class/function outlines for TS/JS/PHP), captures key project manifests, and renders `docs/repo_map.md`. |
| Code Analyst agent | `src/factory/agents/code_analyst.py` | `CodeAnalystAgent` compares `docs/repo_map.md` against the user's goal and emits structured `GapAnalysisOutput` rendered to `docs/gap_analysis.md`. |
| Ingestion pipeline | `src/factory/pipelines/ingest_existing.py`, `runner.py`, `agents/tech_lead.py` | Runs intake + scan to emit `docs/repo_map.md`, then executes `CodeAnalystAgent -> [gap_review] -> TechLeadAgent`. `TechLeadAgent` now reads `repo_map` and `gap_analysis` when present. |
| CLI & offline demo | `src/factory/cli.py`, `src/factory/llm/demo.py` | Added `factory ingest --project <slug> --source <path-or-url> --prompt "<goal>" [--provider fake|gemini] [--yes]` and canned `GapAnalysisOutput` for zero-cost offline testing. |
| Automated tests | `tests/test_ingestion.py`, plus migration/API/LLM updates | Test suite grew from 59 to 65 tests covering AST/TS scanning, ignore rules, local intake, `CodeAnalystAgent`, full `ingest_existing` pipeline over LangGraph/HTTP/CLI, and migration `0003`. |

### Run Existing Project Ingestion

Offline demo (analyzing an existing folder inside the container, e.g. the factory's own `/app` or a generated workspace):

```powershell
docker compose exec api factory ingest --project self-audit --source /app --prompt "Identify missing error handling and test gaps" --provider fake --yes
```

Live Gemini:

```powershell
docker compose exec api factory ingest --project my-app --source /app/workspaces/<run_id> --prompt "Fix validation error serialization and harden tests"
```

---

## Phase 5: Web UI — Next.js Dashboard (Completed)

Phase 5 added a Next.js + TypeScript dashboard (`web/`) running alongside the FastAPI and MySQL containers so you can create runs, monitor agent progress, inspect generated Markdown/code artifacts, and approve or reject human gates directly in the browser.

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| CORS, artifacts, zip & delete API | `src/factory/config.py`, `api/main.py`, `api/deps.py`, `api/routers/runs.py`, `schemas/artifact.py` | Enabled `CORSMiddleware` for `http://localhost:3000`, added `GET /runs/{run_id}/artifacts/{artifact_id}/content`, `GET /runs/{run_id}/download` (workspace `.zip` excluding `.git`), `DELETE /runs/{run_id}`, and optional `?provider=gemini|fake` override on `/start` and `/resume`. |
| Next.js 15 + TypeScript app | `web/app/page.tsx`, `components/MarkdownView.tsx`, `layout.tsx`, `globals.css`, `lib/api.ts` | Interactive dashboard with live API/DB health pill & `/docs` link, per-run LLM provider selector (`.env` / Live Gemini / Offline Demo), runs filter chips (`All`, `Build`, `Ingest`, `Gate`, `Failed`), one-click **Download .zip** and **Delete**, Gate History card, auto-opened artifacts with **Preview / Raw** Markdown toggle, and **Approve & Resume** / **Reject & Cancel** controls. |
| Docker Compose integration | `web/Dockerfile`, `docker-compose.yml`, `.env.example`, `.gitignore` | Added the `web` container (`node:22-alpine`) on port `3000` with `WATCHPACK_POLLING=true` and named volumes (`web_node_modules`, `web_next`) so Windows bind mounts stay clean. |
| Automated verification | `tests/test_runs_api.py`, `npm run build`, `tsc --noEmit` | Backend suite expanded to 67 tests (including artifact content, CORS, workspace zip download, run deletion, and per-run provider override); Next.js production build and TypeScript strict check passed with zero errors. |

---

## Phase 6A: Automated Test Execution & Self-Healing Loop (Completed)

Phase 6A upgraded the `build_new` pipeline from a code generator into a verified build-test-fix loop: generated Python projects can run tests in a subprocess inside the API container, and failures are fed back to the Backend agent for up to 2 automatic repair cycles.

### Updated `build_new` Pipeline

```
Product Manager -> Architect -> [design_review] -> Tech Lead -> Backend -> QA Verify & Self-Heal
   docs/prd.md     docs/architecture.md            docs/tasks.md  code     docs/test_report.md (+ v2 patches)
```

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Subprocess pytest runner (not a sandbox) | `src/factory/tools/test_runner.py` | Runs `pytest -q --tb=short -p no:cacheprovider` inside the run workspace with a 60s timeout and a reduced environment that omits configured credentials but does not prevent filesystem or network access. Renders `docs/test_report.md`. |
| Backend repair mode | `src/factory/agents/backend.py` | Added `BackendAgent.repair(...)` which receives the current workspace files and failing pytest tracebacks and returns complete patched files. |
| QA Verifier agent | `src/factory/agents/qa.py`, `schemas/common.py` | Added `AgentRole.QA` and `QAVerifierAgent`: runs tests, triggers up to 2 self-healing repair cycles on failure, persists patched files as new artifact versions (`v2`/`v3`), tracks repair tokens/cost, and emits `docs/test_report.md`. |
| Pipeline integration | `src/factory/pipelines/build_new.py`, `orchestrator/graph.py`, `agents/base.py` | Wired `QAVerifierAgent` as step 5 of `BUILD_NEW_STEPS` and passed `workspace_root` in `AgentContext`. |
| Automated tests | `tests/test_qa_self_heal.py`, `test_pipeline.py`, `test_runs_api.py` | Expanded suite from 67 to 71 tests covering secret-stripped subprocess env, timeout enforcement, empty-suite skipping, and end-to-end self-healing repair. |

---

## Phase 6B: Reviewer Feedback Loop — `changes_requested` Rework (Completed)

Phase 6B completed the true human-in-the-loop workflow: when a reviewer requests changes at a human gate (`design_review` or `gap_review`), the factory injects their feedback directly into the gated agent's prompt, re-runs only that step to produce `v2` (or `v3`) of the artifact, and pauses again for approval.

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Reviewer feedback injection | `src/factory/agents/base.py`, `agents/prompts.py` | Added `reviewer_feedback` to `AgentContext` and a `## Reviewer feedback (must be addressed in this revision)` prompt section automatically included by every agent when present. |
| Orchestrator rework handling | `src/factory/orchestrator/state.py`, `orchestrator/graph.py` | On `changes_requested`, `gate_check_node` resets the gated task to `pending` once per decision (tracked via `handled_feedback_ids` so it works identically on MySQL 1-second timestamps and never loops), re-runs that agent with the reviewer's comment, saves `v2` via `ArtifactStore`, and re-pauses at `awaiting_approval`. |
| CLI interactive rework | `src/factory/cli.py` | Updated the gate prompt to `[a/c/r]` (approve, request changes, or reject). |
| Dashboard rework button | `web/app/page.tsx`, `web/app/globals.css` | Added **Request Changes & Rework** to the Human Gate banner (requiring a reviewer comment before submitting `changes_requested` and resuming). |
| Automated tests | `tests/test_rework_loop.py` | Expanded suite from 71 to 73 tests verifying LangGraph and HTTP rework flows, reviewer comment injection, `v1 -> v2` artifact versioning, and clean re-pause before final approval. |

---

## Phase 6C: Startup Recovery & Security Reviewer Agent (Completed)

Phase 6C closed the orphaned-run recovery gap and added an automated Application Security Reviewer to both `build_new` and `ingest_existing` pipelines.

### Updated Pipelines

- **`build_new` (6 steps):** `PM -> Architect -> [design_review] -> Tech Lead -> Backend -> QA Verify & Self-Heal -> Security Review`
- **`ingest_existing` (3 steps):** `Intake & AST Scan -> Code Analyst -> [gap_review] -> Tech Lead -> Security Review`

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Startup recovery | `src/factory/orchestrator/recovery.py`, `api/main.py` | `recover_interrupted_runs` runs automatically on API startup, marking any orphaned `running` runs and tasks as `failed` with an explanation so they can be retried with **Retry Failed Step** instead of hanging forever. |
| Security Reviewer agent | `src/factory/agents/security.py`, `schemas/common.py`, `llm/demo.py` | Added `AgentRole.SECURITY` and `SecurityReviewerAgent`, which inspects actual workspace source files for injection, hardcoded secrets, validation gaps, unsafe CORS, and error leakage, emitting `docs/security_review.md`. |
| Pipeline wiring | `src/factory/pipelines/build_new.py`, `ingest_existing.py` | Wired `SecurityReviewerAgent` as the final audit step of both `build_new` and `ingest_existing`. |
| Automated tests | `tests/test_phase6c.py`, plus pipeline/API/ingestion updates | Expanded suite from 73 to 75 tests covering orphaned-run startup recovery, `SecurityReviewerAgent` workspace scanning, and Gemini schema compatibility. |

---

## Phase 7A: Full-Stack & Multi-Language Support (Completed)

Phase 7A upgraded the factory from a Python-backend generator into a three-tier, multi-language web application builder and verifier supporting Next.js / React / HTML / CSS / JavaScript / TypeScript / Python / PHP / MySQL / Java.

### Updated `build_new` Pipeline (7 Steps)

```
PM -> Architect -> [design_review] -> Tech Lead -> Backend -> Frontend -> QA Multi-Lang Verify -> Security Review
```

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Frontend Engineer agent | `src/factory/agents/frontend.py`, `schemas/common.py`, `llm/demo.py` | Added `AgentRole.FRONTEND` and `FrontendAgent`: reads `prd`, `architecture`, `tasks`, and `backend_notes`, writes complete UI files under `frontend/` plus `docs/frontend.md`, and includes a canned HTML/CSS/JS demo frontend. |
| Three-tier stack-aware prompts | `src/factory/agents/architect.py`, `agents/backend.py` | Updated Architect and Backend prompts to design and build three-tier web applications across Python/FastAPI, PHP/MySQL, Node/TS, Java, and Next.js/React/HTML/CSS/JS. |
| Multi-language test & syntax runner | `src/factory/tools/test_runner.py`, `Dockerfile` | Auto-detects and runs `pytest` (Python), `node --check` (JavaScript), `tsc --noEmit` & `npm test` (TypeScript/Node projects), and `php -l` (PHP) in an API-container subprocess with a reduced environment (not sandboxed). Added `nodejs`, `npm`, and `php-cli` to the API image. |
| Java & polyglot scanner | `src/factory/ingestion/scanner.py` | Added Java (`.java`, `pom.xml`, `build.gradle`) language detection and class/interface/record symbol extraction alongside Python AST, TS, JS, and PHP. |
| Automated tests | `tests/test_fullstack.py`, plus pipeline/API/rework/LLM updates | Expanded suite from 75 to 79 tests covering `FrontendAgent`, Python + JS multi-language verification (including catching JS syntax errors), Java/PHP scanning, and the 7-step full-stack pipeline. |

---

## Phase 7B: Ingest-to-Refactor, Isolated Runner & Git Diff Viewer (Completed)

Phase 7B implemented both mandatory deliverables: an isolated disposable test runner and an explicit, human-approved **Ingest-to-Refactor** workflow with bounded self-healing repair and a **Git Diff** review tab in the Next.js dashboard.

### What Was Accomplished

| Component | Location | Details |
|---|---|---|
| Isolated disposable test runner | `src/factory/runner_service.py`, `docker-compose.yml`, `src/factory/tools/test_runner.py` | Added a dedicated `runner` container (`http://runner:8090`) on an internal-only Docker network (`runner_net: internal: true`) with `read_only: true`, bounded `/tmp` tmpfs (`128m`), `mem_limit: 512m`, `pids_limit: 128`, `cpus: 1.0`, `no-new-privileges`, POSIX `RLIMIT_*` caps, no `.env`, no factory checkout mount, no DB access, and no Docker socket. Accepts only a validated project file snapshot, parses pytest counts (`passed`/`failed`/`errors`/`skipped`), distinguishes `passed` / `failed` / `not_run`, and fails closed (`not_run`) when unavailable without falling back to in-API execution. |
| Ingest-to-refactor & bounded repair | `src/factory/pipelines/refactor.py`, `src/factory/agents/backend.py`, `src/factory/tools/workspace.py` | Existing-project ingestion remains audit-only by default. `POST /runs/{run_id}/apply` (and `factory ingest --apply`) requires an approved `gap_review` gate and `docs/tasks.md`, creates a disposable working copy `workspaces/<run_id>/work/` with a recorded Git baseline commit, runs the baseline suite, applies scoped edits while rejecting out-of-scope paths, test tampering/skipping, symlinks, `.git`, and `.env*` files, reruns the unchanged test suite, and allows up to 2 narrowly scoped repair attempts. Preserves the working-copy patch even when verification fails or is `not_run`. |
| Run-scoped diff & verification API | `src/factory/api/routers/runs.py`, `src/factory/tools/git.py`, `src/factory/schemas/run.py` | Added `POST /runs/{run_id}/apply` and `GET /runs/{run_id}/diff`, returning baseline/working commit SHAs, original-source tree-digest verification (`original_unchanged`), baseline vs. final test counts, repair count, structured changed-file hunks with old/new line numbers, `is_test` flags, and bounded unified patch text. |
| Dashboard Git Diff tab | `web/app/page.tsx`, `web/lib/api.ts`, `web/app/globals.css` | Added **Apply Approved Fix Plan** on approved `ingest_existing` runs and a **Git Diff** tab beside **Artifacts** showing baseline → working copy status, original-repository-unchanged indicator, baseline vs. after-fix verification counts, **View test report** shortcut, changed-file list with test-file flags (stacking above the diff on narrow screens), text-rendered unified diff with line numbers and `+`/`−` markers, **Copy patch** / **Download patch** actions, and clear states for `AUDIT ONLY` (no patch yet), loading, no changes, failed verification, `NOT RUN`, and API errors. |
| Automated tests & acceptance | `tests/test_phase7b.py`, `tests/test_qa_self_heal.py`, `tests/test_fullstack.py` | Expanded suite from 79 to 86 tests covering the isolated runner endpoints, fail-closed `not_run` behavior, out-of-scope & test-tampering rejection, exhausted repair limits, HTTP `/apply` and `/diff` guards, and the Todo API validation-error acceptance test (`11 passed, 3 failed` baseline → `14 passed, 0 failed` after fix, original fixture verified untouched). |

### How to Run Ingest-to-Refactor

1. Start the 4-service stack (`mysql`, `runner`, `api`, `web`):
   ```powershell
   docker compose up -d --build
   ```
2. Open **http://localhost:3000**, select **Ingest existing repository**, enter a source path (for example `/app/workspaces/cf9cad33-72ef-4f8f-8609-9ffacde89056`), and start the run.
3. Review `docs/repo_map.md` and `docs/gap_analysis.md`, then click **Approve & Resume** at `gap_review`.
4. Once the audit completes, click **Apply Approved Fix Plan** and inspect the **Git Diff** tab.
5. Over CLI (offline demo):
   ```powershell
   docker compose exec api factory ingest --project todo-fix --source /app/workspaces/cf9cad33-72ef-4f8f-8609-9ffacde89056 --prompt "Fix RequestValidationError JSON serialization in app/main.py" --provider fake --yes --apply
   ```

### Verification Results (Phase 7B)

- `docker compose up -d --build` — `mysql`, `runner`, `api` healthy; `web` running.
- `docker compose exec -T api ruff check .` — All checks passed.
- `docker compose exec -T api pytest -v` — **86 passed** (including `test_remote_isolated_runner_executes_todo_fixture` against `http://runner:8090`, `test_phase7b_todo_api_acceptance_end_to_end`, `test_phase7b_http_flow_and_diff_api`, and `test_phase7b_failure_paths_unavailable_runner_exhausted_repair_and_scope_guard`).
- `docker compose exec -T web npm run typecheck` (`tsc --noEmit`) — passed with zero errors.
- `docker compose exec -T web npm run build` (`next build`) — production build succeeded.
- Live browser flow on `http://localhost:3000` — verified `API OK · DB OK`, audit-only `No patch yet` state, `gap_review` approval, **Apply Approved Fix Plan**, and **Git Diff** rendering `Baseline: 11 passed · 3 failed` → `After fix: 14 passed · 0 failed` with `Original repository unchanged`.

### Current Limitations

- **Dependency installation in offline runner:** `runner` has no network access (`internal: true`) and uses preinstalled Python packages in `/opt/venv`. TypeScript/Node (`tsc --noEmit`, `npm test`) only execute when `node_modules` is already present in the snapshot; otherwise they report `NOT RUN`.
- **PHP / Java verification:** PHP currently runs `php -l` syntax checks only, and Java has scanner detection (`pom.xml`, `build.gradle`, `.java` symbols) without Maven/Gradle build or integration test execution yet.
- **No automatic push/merge:** Patches remain in `workspaces/<run_id>/work/` for review, copy, or download.




## Multi-Provider LLM Support (Completed)

Added **OpenAI**, **Anthropic Claude**, and **Ollama (local)** alongside Google Gemini and Offline Demo (`fake`):

| Component | Location | Details |
|---|---|---|
| Provider adapters | `src/factory/llm/openai_client.py`, `anthropic_client.py`, `ollama_client.py` | Async `httpx` clients implementing `LLMClient.generate(...)` with structured Pydantic JSON output (OpenAI `response_format` `json_schema`, Anthropic `tool_use` schema enforcement, Ollama `format` JSON schema) and token usage tracking. |
| Config, factory & pricing | `src/factory/config.py`, `llm/__init__.py`, `llm/pricing.py`, `.env.example` | Added `OPENAI_API_KEY`/`OPENAI_MODEL`/`OPENAI_BASE_URL`, `ANTHROPIC_API_KEY`/`ANTHROPIC_MODEL`/`ANTHROPIC_BASE_URL`, `OLLAMA_BASE_URL`/`OLLAMA_MODEL`, and OpenAI/Anthropic cost estimates. |
| API, CLI & Dashboard | `src/factory/api/deps.py`, `src/factory/cli.py`, `web/lib/api.ts`, `web/app/page.tsx` | Exposed `gemini`, `openai`, `anthropic`, `ollama`, and `fake` across `?provider=` query overrides, CLI `--provider`, and the dashboard's **LLM provider** dropdown. Added optional in-UI API key (`X-LLM-API-Key`), model (`X-LLM-Model`), and Ollama URL (`X-LLM-Base-URL`) overrides kept strictly in memory/session with `.env` as fallback. |

## Pre-Flight Analysis Gate, Blueprints & Folder Pickers (Completed)

- **Gated Prompt Analysis (`src/factory/agents/prompt_analyst.py`, `POST /runs/analyze`):** Evaluates requirement sufficiency (`0–100` rubric, `is_sufficient` requires `>= 85`) before any full pipeline run starts. For `ingest_existing`, runs `scan_repository` first at zero LLM cost. **2. Create & Start Run** stays locked until requirements are ready or clarified via interactive Q&A.
- **Comprehensive Engineering Blueprints (`src/factory/agents/blueprint.py`):** Stack-specific modern blueprints for Static Sites, Interactive/Animated Sites, Next.js/React SPAs, Python/FastAPI, Node.js/TypeScript, PHP 8.3+/MySQL, Java 21+/Spring Boot, Databases, Local/Azure/AWS hosting, and Android Kotlin/Compose, dynamically selected via `select_blueprint(...)` and wired into `PromptAnalystAgent`, `ArchitectAgent`, `TechLeadAgent`, `BackendAgent`, and `FrontendAgent`.
- **Folder Pickers & Export (`POST /runs/upload-source`, `GET /runs/browse-sources`, `GET /runs/{run_id}/files`):** **Choose Windows Folder...** (`webkitdirectory` upload) and **Browse Workspaces** for `ingest_existing`, plus **Workspace** path display and **Save to Folder...** (`showDirectoryPicker`) on completed runs.

## Multi-Language Isolated Test Runner Profiles (Completed)

The isolated disposable test runner (`src/factory/runner_service.py`) executes project snapshots inside a dedicated, hardened Linux container without network access or host privileges:

```
+-----------------------------------------------------------------------------------------+
|                              Hardened Test Runner Container                              |
|  - Network: runner_net (internal: true, ZERO external internet access)                  |
|  - Filesystem: read_only: true with ephemeral /tmp tmpfs (size=128m, nosuid, nodev)     |
|  - Limits: mem_limit: 1g, cpus: 1.0, pids_limit: 128, no-new-privileges: true          |
|  - Isolation: No Docker socket, no MySQL access, no host source mount, no API secrets    |
+-----------------------------------------------------------------------------------------+
```

### Supported Language Test Profiles:

1. **Python (`pytest` & `unittest`)**:
   - Executes `pytest -q --tb=short -p no:cacheprovider` or `python -m unittest`.
   - Parses detailed counts: `passed`, `failed`, `errors`, and `skipped`.
   - Enforces execution timeouts (60 seconds) and memory bounds via POSIX `setrlimit`.

2. **TypeScript & JavaScript (`tsc` & `npm test`)**:
   - Automatically detects `tsconfig.json` or `package.json`.
   - Runs `tsc --noEmit` to verify type safety and compile readiness.
   - **Intelligent Error Classifier (`classify_tsc_output`)**: Distinguishes missing third-party packages (`TS2307`/`TS2688`, reported safely as `not_run` without penalizing the agent) from genuine code syntax and typing bugs (`failed`).
   - Runs `npm test` when `node_modules` is present in the snapshot; flags missing `node_modules` cleanly as `not_run`.

3. **PHP (`php -l`)**:
   - Traverses the project and executes `php -l` lint checks on all `.php` files.
   - Catches syntax errors, unmatched braces, and deprecations before deployment.

4. **Java (`JUnit 5` & `Maven` with Offline Cache)**:
   - Includes a pre-warmed offline Maven local repository (`/opt/m2-cache`) containing `junit-jupiter:5.10.2` and `maven-surefire-plugin:3.2.5`.
   - Executes offline Maven test runs: `mvn -o -B -q -Dmaven.repo.local=/opt/m2-cache test`.
   - Reports `not_run` cleanly when external dependencies fall outside the offline cache or when Gradle is used; falls back to `javac` compile checks for standalone Java classes.

---

## Upgrade 1: GitHub Remote Push & Sync (Completed)

Allows one-click linking and pushing of generated or refactored workspace commits directly to any remote Git repository (GitHub, GitLab, internal Gitea):

- **Git Engine (`src/factory/tools/git.py`)**:
  - `push_to_remote(...)`: Pushes the current workspace HEAD commit to the designated remote repository and branch.
  - **Zero Disk Leakage**: Injects Personal Access Tokens (PAT) into the Git transport URL in-memory only (`https://x-access-token:<pat>@github.com/...`). Credentials are never written to disk or `.git/config`.
  - **Token Sanitization (`sanitize_git_output`)**: Automatically intercepts and strips PATs from all stdout and stderr streams via regex masking (`https://***@...`), guaranteeing that tokens never appear in logs or API error responses.
- **REST API (`POST /runs/{run_id}/push-github`)**:
  - Accepts `repo_url`, `branch` (default `main`), optional `token` (falls back to `GITHUB_TOKEN` from `.env`), and `force` flag.
  - Returns `200` with the confirmed commit hash and status message upon success.
- **Dashboard Modal (`web/app/page.tsx`, `web/lib/api.ts`)**:
  - Click **"Push to GitHub..."** in the run inspector to open a clean modal.
  - Pre-fills branch and token from session/env. Provides an explicit **Force Push** warning toggle and real-time push status alerts.

---

## Upgrade 4: In-Dashboard Live Web Preview (Completed)

Interactive live rendering of generated web applications directly inside the Next.js dashboard without opening external ports:

- **API Endpoints (`src/factory/api/routers/runs.py`)**:
  - `GET /runs/{run_id}/preview-status`: Probes the workspace for standard entry points (`frontend/index.html`, `index.html`, or any generated HTML document).
  - `GET /runs/{run_id}/preview` & `GET /runs/{run_id}/preview/{subpath:path}`: Streams entry HTML and all linked static assets (CSS, JS, images, SVG, fonts) with strict path traversal guards.
  - **Security Headers**: Injects `Content-Security-Policy: frame-ancestors 'self' http://localhost:3000` to allow dashboard iframe embedding while blocking unauthorized clickjacking.
- **Interactive UI (`web/components/LivePreview.tsx`, `web/app/page.tsx`)**:
  - Automatically activates the **"Live Preview 👁️"** tab whenever HTML artifacts exist.
  - **Responsive Viewport Toggles**:
    - **Desktop**: Full-width fluid responsive view (100%).
    - **Tablet**: Fixed 768px frame for iPad/tablet layout testing.
    - **Mobile**: Fixed 375px frame for modern smartphone layout testing.
  - Quick actions include **Reload Live Preview**, **Open in Standalone Tab**, and active entry point indicator.

---

## Upgrade 5: One-Click Step Rollback & Undo (Completed)

Instant rewind of physical workspace files and task progression to any previous agent checkpoint:

- **Git Checkpoint Engine (`src/factory/tools/git.py`)**:
  - `rollback_to(commit_hash)`: Executes `git reset --hard` to the target commit and `git clean -fd` to remove all subsequent files. Automatically archives a safe `backup-before-rollback` branch reference so no work is permanently lost.
  - `find_commit_for_task(sequence)` & `log_entries()`: Maps each task sequence to its exact Git commit hash.
- **REST API (`POST /runs/{run_id}/rollback` & `GET /runs/{run_id}/checkpoints`)**:
  - `GET /runs/{run_id}/checkpoints`: Returns the full chronological list of Git commits and task steps with hashes and timestamps.
  - `POST /runs/{run_id}/rollback`: Reverts the physical workspace files, removes DB artifacts generated by subsequent tasks, resets subsequent tasks back to `pending`, and updates run status so execution can be retried or resumed from that exact checkpoint.
- **Dashboard Timeline Action (`web/app/page.tsx`, `web/lib/api.ts`)**:
  - An inline **"↺ Revert to this step"** button appears next to every completed task in the timeline.
  - Displays a confirmation prompt explaining the rewind, resets the UI state, and allows you to adjust requirements or retry steps from that point forward.

---

## Requirements File Upload & Drag-and-Drop (.md, .txt) (Completed)

Eliminates manual prompt typing for comprehensive specifications, product briefs, and user stories:

- **Direct UI Ingestion (`web/app/page.tsx`)**:
  - **File Upload Button**: `📄 Upload File (.md, .txt)` button opens your native file dialog and accepts `.md`, `.markdown`, `.txt`, `.text`, `.rst`, and `.json`.
  - **Direct Drag & Drop**: Dragging a markdown or text file directly over the prompt textarea activates a visual drop zone with active border highlighting; dropping the file loads it immediately.
  - **File Metadata Badge**: Displays `📋 Loaded from <filename> (<size> KB · <count> chars) [✕]` with a one-click dismiss button.
  - **Live Character Counter**: Displays active character counts up to 500,000 characters (e.g. `24,180 / 500,000 characters`).
  - **In-Place Editing**: You can review, edit, or append to the loaded requirements directly in the textarea before clicking **1. Analyze Requirements**.
- **Backend & Database Capacity Expansion**:
  - `RunCreate.prompt` and `PromptAnalyzeRequest.prompt` limits expanded from 20,000 to **500,000 characters** (~75,000–100,000 words), easily accommodating enterprise multi-module specifications and PRDs.
  - Upgraded MySQL's `runs.prompt` column to `MEDIUMTEXT` (16 MB capacity) via Alembic migration `0004` with cross-engine batch alteration for SQLite and MySQL.

---

## Completed Upgrades

### Upgrade 2: Dedicated Auth & Identity Agent (OWASP-Compliant AuthN/AuthZ)
Autonomous generation of OWASP Top 10-compliant Authentication & Authorization tailored to the selected architecture tier and stack:
- **Five Standardized Modes**: `none` (static/interactive sites with edge-level guidance), `admin_only` (stateless web apps with in-memory sessions & env hash), `builtin` (database-backed session cookies, Argon2id, RBAC, CSRF Double Submit), `api_key` (constant-time hashed API keys via `X-API-Key`), and `managed` (OAuth 2.0 / OIDC / PKCE guidance).
- **Code Generation & Vault**: Pre-audited, battle-tested templates (`app/auth/**`, `tests/test_auth_*.py`, `docs/auth_spec.md`) rendered directly for Python/FastAPI; deterministic OWASP specifications for other stacks.
- **Strict File Ownership Contract**: Enforced at the orchestrator boundary (`_assert_no_foreign_overwrite`). Auth owns `app/auth/**`, `tests/test_auth_*.py`, and `docs/auth_spec.md`. Backend integrates via database session and router inclusion without tampering.
- **Defense in Depth**: Argon2id password hashing with constant-time dummy verification against timing attacks, Double Submit Cookie CSRF protection, sliding window rate limiting on authentication routes, and secure HTTP-only cookies.

### Phase B: Polyglot Scanner, Surgical Patch Editing & Iterative Follow-Up
- **Polyglot Repository Intelligence** (`src/factory/ingestion/scanner.py`): Detects and extracts imports, types, functions/components, and routes across Python (FastAPI/Flask), JS/TS/React/Next.js/Express, PHP/Laravel, Kotlin/Android (`@Composable`, `build.gradle.kts`, `AndroidManifest.xml`), Dart/Flutter (`Widget`, `pubspec.yaml`), Swift/iOS, and HTML/CSS.
- **Surgical Patch Editing** (`src/factory/agents/backend.py`): Supports exact `SearchReplaceEdit` / `FilePatch` edits alongside full-file creation, raising per-file limits to 24 KB (48 KB for scoped files) so large real-world files can be patched safely without truncation.
- **Iterative Follow-Up (`POST /runs/{id}/iterate`)**: Adds an **"Add Feature / Modify"** panel on completed/failed runs to apply follow-up changes, re-verify in the isolated runner, and create a new Git checkpoint without restarting from scratch.

### Phase C: Frontend/Config Runner Validation & Cross-Platform Mobile Blueprints
- **Zero-Network Web & Config Checks** (`src/factory/runner_service.py`): Validates HTML5 structure, catches broken local `<link href>` / `<script src>` references, checks CSS brace balance, and reports line-accurate JSON/YAML syntax errors.
- **Cross-Platform Mobile & Cloud Edge** (`src/factory/agents/blueprint.py`): Adds dedicated blueprints for **React Native / Expo (TypeScript)**, **Flutter / Dart**, and **Cloud Edge / Serverless** (Cloudflare Pages/Workers, Vercel, Netlify, Supabase, Firebase) alongside Android Kotlin/Compose, Azure, and AWS.

### Code Inspector & Improver Tab (`POST /inspect`)
- **Dedicated Dashboard View**: Top-level **`Factory Pipelines` | `Code Inspector`** switch for instant single-file or partial-snippet checks without creating a full pipeline run.
- **Hybrid Verification**: Combines zero-token deterministic checks (Python AST, `node --check`, `php -l`, HTML/a11y, CSS braces, JSON/YAML, SQL `WHERE` guard, mixed tabs/spaces alignment, hardcoded secrets, merge markers) with a focused `CodeInspectorAgent` audit returning a 0–100 health score, categorized findings, upgrade suggestions, rewritten code, unified diff, and one-click **Copy / Download Fixed File**.

### Dynamic Specialist Expert System (Option A)
- **10 Cohesive Domain Specialist Packs** (`src/factory/agents/specialists/`):
  1. **Python Backend Specialist (`python_backend`)**: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0, timezone-aware UTC, Decimal currency math, mutable default argument guards.
  2. **PHP Backend Specialist (`php_backend`)**: PHP 8.2+, `declare(strict_types=1);`, Constructor Property Promotion, PDO prepared statements, `hash_equals()`, `password_hash()`, `FOR UPDATE` locking, ACID transactions.
  3. **Node.js / TypeScript Backend Specialist (`node_ts_backend`)**: Node 22 LTS, strict TypeScript, Zod boundary validation, prototype pollution guards, `crypto.timingSafeEqual` with buffer length guards.
  4. **Java / JVM Enterprise Specialist (`java_backend`)**: Java 21+ records, `BigDecimal` currency, `Objects.equals()`, `ConcurrentHashMap`, lexicographical lock ordering for deadlock-free concurrency.
  5. **Web UI Specialist (`web_ui`)**: Semantic HTML5, CSS custom properties, mobile-first responsive Grid/Flexbox, WCAG AA contrast, synchronized IDs/classes across HTML/CSS/JS without split-brain bugs.
  6. **React / Next.js / TypeScript Specialist (`react_nextjs`)**: Next.js App Router, strict TS, Server vs Client Component boundaries, Zod validation, `dangerouslySetInnerHTML` prevention.
  7. **Mobile App Specialist (`mobile`)**: Android Jetpack Compose, Flutter/Dart, React Native/Expo, Swift/SwiftUI, safe-area insets, platform secure storage, lifecycle handling.
  8. **Database & SQL Specialist (`database_sql`)**: Normalized schemas, composite indexes, foreign key integrity, `DECIMAL` currency, transaction atomicity, `DELETE`/`UPDATE` `WHERE` guards.
  9. **DevOps, Container & Cloud Specialist (`devops_cloud`)**: Multi-stage Docker builds, pinned image tags, non-root users, strict shell hygiene (`set -euo pipefail`), `.env.example` externalization.
  10. **Principal Software Engineer (`general`)**: General SOLID clean architecture, OWASP Top 10 defenses, cross-cutting maintainability fallback.
- **Context-Aware Dynamic Routing**: `BaseAgent.get_system_prompt()` dynamically activates the top domain specialists for any build, refactor, repair, or inspect request based on detected stack, imports, and file extensions.
- **API & UI Integration**: `GET /inspect/specialists` exposes the active expert catalog; the Code Inspector report header displays an active **`Expert: <Specialist Name>`** badge for full transparency.

---

## Recent Production Upgrades (Vault, 3-Tier Media, Adversarial Review & Smart Gates)

- **Universal Code & Asset Vault (`src/factory/tools/vault.py`, `vault_builtins.py`)**: Zero-token injection of battle-tested assets into workspaces before agents run (`master-universal-design-system`, `glowing-hamburger-navbar`, `universal-svg-media-pack`, `vanilla-api-toast-suite`, `fastapi-async-base-repository`), managed via `/vault` API and the Next.js Vault tab.
- **3-Tier Visual Media & Asset System (`src/factory/tools/media.py`, `agents/frontend.py`)**:
  1. **Tier 1 (Zero-Token Vault SVGs):** 24-icon SVG sprite (`icons.svg`), `hero-mesh.svg`, `placeholder-card.svg`, and `media-helpers.js`.
  2. **Tier 2 (Curated High-Res Photography):** Enforced lazy-loaded, aspect-ratio-locked themed photography with graceful local SVG fallbacks in `FrontendAgent`.
  3. **Tier 3 (On-Demand AI Image Generation):** Triggered *only* when a prompt explicitly requests generated logos/heroes/banners (`MEDIA_GENERATION_ENABLED=true`, `MEDIA_IMAGE_MODEL=imagen-3.0-generate-002`), with automatic themed SVG fallback when offline and `docs/media_manifest.md` handoff.
- **Adversarial Code & Security Review with Auto-Fix (`src/factory/agents/security.py`, `agents/frontend.py`)**:
  - Configurable depth via `REVIEW_DEPTH=quick|standard|deep` and `REVIEW_AUTOFIX_ENABLED=true`.
  - Audits Security/OWASP, Frontend↔Backend API contracts, and logic edge cases with adversarial verification (`verified=true/false`).
  - Enforces strict separation of duties: verified `CRITICAL`/`HIGH` findings are routed to `BackendAgent.repair` (backend files) and `FrontendAgent.repair` (`frontend/` files), followed by post-fix test verification.
- **Policy-as-Code Smart Approval Gates (`src/factory/tools/approvals.py`, `orchestrator/graph.py`)**:
  - Pure deterministic Python evaluation (0 LLM tokens) driven by `.factory/approvals.yml` (`SMART_APPROVALS_ENABLED=true`, `SMART_APPROVALS_REQUIRE_POLICY_FILE=true`).
  - Auto-approves low-risk runs with an auditable `GateDecision(decided_by="policy:.factory/approvals.yml")`, while pausing for mandatory human approval whenever auth, migrations, billing, Dockerfiles, sensitive keywords, excess file counts, or verified CRITICAL/HIGH review findings are detected.

---

## Dynamic, Domain-Aware Project Studio (Studio S1–S3)

The **Project Studio** transforms requirement gathering and project creation into a 5-step interactive visual wizard backed by deterministic contracts and the Universal Code & Asset Vault:

### 1. 5-Step Guided Configuration Wizard
- **Step 1: Identity & Purpose**: Project name, slug auto-generation, high-level intent, and comprehensive requirements prompt (supporting direct drag-and-drop file ingestion up to 500,000 characters).
- **Step 2: Archetypes & Pages**: Selection from 10 production-ready domain archetypes in a balanced 5×2 responsive grid, with dynamic multi-page selection (Home, About, Services/Menu/Classes, Pricing, Contact Hub, Legal Docs).
- **Step 3: Visual Design & Tone**: WCAG 2.1 AA theme preset selection (8 curated swatches), typography pairing, corner profiles (`sharp`, `subtle_rounded`, `pill`), surface styling (`flat`, `subtle_glass`, `elevated_card`), and color accents.
- **Step 4: Technical Stack & Capabilities**: Architecture tier (`static_frontend`, `spa_frontend`, `fullstack`), backend engine, database provider, authentication tier (`none`, `admin_only`, `builtin`, `api_key`), and testing preferences.
- **Step 5: Blueprint Review & Live Compilation Rail**: Live pre-flight compilation rail displaying exactly which Vault blueprints match each page and slot, token estimation, and manual Auto/Locked overrides.

### 2. 10 Full-Stack-Ready Archetypes
Organized in a balanced 5×2 grid with domain-tailored default pages, Vault blueprint recommendations, and `fullstack_upgrade` metadata:
1. **Restaurant & Dining**: Menu showcasers, table reservation flow, hours & location cards, dietary tags.
2. **Travel & Hospitality**: Destination guides, room/booking previews, itinerary lists, interactive map triggers.
3. **Fitness & Wellness**: Class schedules, trainer bios, membership tiers, booking modal triggers.
4. **SaaS & Digital Products**: Feature matrix, tiered pricing switcher, interactive FAQ accordion, waitlist/signup.
5. **Portfolio & Creative Studio**: Filterable project gallery, case study layouts, client testimonials, direct contact hub.
6. **Local Business & Services**: Service catalog, quotation calculator, customer trust badges, Google Maps location card.
7. **E-Commerce & Retail**: Product catalogs, variant pickers, customer reviews, promotional announcement bars.
8. **Event & Conference**: Speaker line-up, agenda timeline, ticket tiers, sponsor showcase.
9. **Education & Courses**: Curriculum breakdown, instructor credentials, enrollment CTAs, student testimonials.
10. **Custom / General Purpose**: Flexible modular layout adaptable to bespoke or unconstrained software briefs.

### 3. Deterministic Blueprint Resolver & Vault Integration
- **Zero-Token Scored Mapping (`resolve_studio_blueprints`)**: Automatically maps pages and components to high-fidelity Vault blueprints (`page-contact-hub`, `page-legal-docs`, `ui-pricing-table`, `ui-faq-accordion`, `ui-location-hours`, `ui-static-header-footer`, etc.).
- **Auto vs. Locked Controls**: Blueprint selections default to deterministic `auto` mapping based on archetype and requirements, while allowing users to lock specific custom blueprints for fine-grained control.
- **Form State Autosave (`factory_studio_draft_v2`)**: Automatically serializes form inputs to `localStorage`, preventing data loss on accidental navigation or refresh.

---

## Dedicated Database Studio (Phases DB-1, DB-2, DB-3)

A standalone, dedicated engineering studio for database architecture, schema normalization, and production SQL generation—completely independent of website creation.

```
+-------------------------------------------------------------------------------------------------+
|                                     Dedicated Database Studio                                    |
|                                                                                                 |
|   +------------------------------------+          +-----------------------------------------+   |
|   |         DatabaseAnalystAgent       |          |         DatabaseArchitectAgent          |   |
|   |  - Pre-flight prompt analysis      |  ----->  |  - Production DDL generation            |   |
|   |  - 0-100 sufficiency rubric        |          |  - Realistic seed fixtures              |   |
|   |  - 3NF strategy & DBA questions    |          |  - Standardized db_contract.json        |   |
|   +------------------------------------+          +--------------------+--------------------+   |
|                                                                        |                        |
|                                                                        v                        |
|   +-----------------------------------------------------------------------------------------+   |
|   |                      Real-Execution DatabaseVerifier Engine                             |   |
|   |  - Live MySQL 8.4 verification (_test_verification_* disposable temp DB in Docker)      |   |
|   |  - SQLite in-memory execution & syntax verification                                     |   |
|   |  - Multi-dialect syntax linter (Postgres, MariaDB, SQL Server) & Mongo JSON validator   |   |
|   |  - Up to 2 self-healing auto-repair cycles on syntax or foreign key errors               |   |
|   +-----------------------------------------------------------------------------------------+   |
+-------------------------------------------------------------------------------------------------+
```

### 1. 6 Supported Database Engines
1. **MySQL 8.4**: InnoDB, strict SQL mode, `utf8mb4_0900_ai_ci`, foreign key cascades, generated columns.
2. **PostgreSQL 16**: Strict types, `TIMESTAMPTZ`, JSONB indexes, UUID v4 primary keys, check constraints.
3. **SQLite 3**: WAL mode, foreign key PRAGMA, in-memory validation, strict typing.
4. **MariaDB 11**: Aria / InnoDB engines, JSON functions, temporal tables, UUID data types.
5. **Microsoft SQL Server**: T-SQL syntax, `DATETIMEOFFSET`, clustered/non-clustered indexes, schemas.
6. **MongoDB 7.0**: Mongoose / JSON schema models, compound indexes, BSON validations, embed/reference strategy.

### 2. 8 Production Domain Presets
- **E-Commerce & Retail**: Products, Variants, SKUs, Inventory, Orders, Line Items, Customers, Addresses, Payments.
- **SaaS & Multi-Tenancy**: Tenants, Users, Roles, Permissions, Subscriptions, Invoices, Usage Metering, Audit Logs.
- **Healthcare & Medical**: Patients, Providers, Appointments, Medical Records, Prescriptions, HIPAA Compliance Logs.
- **Logistics & Supply Chain**: Warehouses, Carriers, Shipments, Packages, Tracking Events, Route Waypoints.
- **Social & Community**: User Profiles, Friendships/Follows, Posts, Comments, Reactions, Messages, Notifications.
- **FinTech & Banking**: Accounts, Double-Entry Ledgers, Transactions, KYC Verification, Audit Trail, Balance Holds.
- **Real Estate & Booking**: Properties, Units, Amenities, Bookings, Guests, Reviews, Host Payouts.
- **Education & LMS**: Courses, Modules, Lessons, Enrollments, Submissions, Grades, Certificates.

### 3. 7 Enterprise DBA Feature Flags
- **Ready for Logs / Audit Trail**: Dedicated `audit_logs` table tracking user ID, IP address, action, old/new payload JSON, and timestamp.
- **Normalized to 3NF**: Strict Third Normal Form schema design eliminating data redundancy and transitive dependencies.
- **Ready for Auth**: Core user entity with hashed passwords (Argon2id/bcrypt), user roles, and granular RBAC permissions.
- **Soft Deletes**: `deleted_at` timestamp column and filtered indexes across all major mutable entities.
- **Automatic Timestamps**: Standardized `created_at` and `updated_at` timestamps on all tables.
- **Strict Foreign Keys**: Cascading deletes/updates and `ON DELETE RESTRICT` integrity rules.
- **Performance Indexes**: Strategic composite indexes on foreign keys, search predicates, and status columns.

### 4. Real-Execution Verification & Self-Healing Loop
- **Live MySQL 8.4 Execution**: Validates generated DDL and seed files against the real Docker MySQL instance by spinning up a disposable `_test_verification_<uuid>` database, verifying table creation and row insertion, and automatically dropping the temporary database in a safe `finally` block.
- **In-Memory SQLite Verification**: Executes DDL and seed SQL inside an in-memory SQLite database to confirm syntax, foreign keys, and constraint validity.
- **Automated Self-Repair**: If verification fails due to SQL syntax or constraint violations, the error traceback is captured and passed back to `DatabaseArchitectAgent.repair()`, which generates a corrected patch (up to 2 repair attempts).

### 5. `db_contract.json` & Full-Stack Web App Integration
Every database generated by Database Studio produces a standardized `db_contract.json` manifest specifying:
- Database engine, version, and dialect configuration.
- Complete entity definitions, column data types, nullable rules, and default values.
- Primary keys, foreign key relationships (1:1, 1:N, N:M), and composite indexes.
- Enabled DBA features and sample seed fixtures.

This contract provides the seamless architectural bridge for the upcoming **Full-Stack Dynamic Web App Mode** (PHP / FastAPI / Node / Java + MySQL / PostgreSQL + Auth) in Project Studio.

### 6. REST API Endpoints (`/databases`)
- `POST /databases/analyze`: Evaluates prompt sufficiency, asks clarifying questions, and suggests entities and engine.
- `POST /databases/generate`: Runs architect, executes verification, applies self-repair, and outputs full artifacts.
- `GET /databases/{db_id}`: Retrieves database schema, seed data, contract, and verification status.
- `GET /databases/{db_id}/download`: Downloads a clean `.zip` containing `schema.sql`, `seed.sql`, `db_contract.json`, and `docs/db_design.md`.
- `GET /databases/presets`: Returns available domain presets and supported engine matrices.

---

## Blueprint & UI Design System Overhauls

Recent updates include major visual polish and component architecture refactorings:

1. **Dashboard Zero-Overflow Layout**:
   - Replaced fixed horizontal constraints with responsive CSS grid and flex layouts, eliminating horizontal scrollbars across all screen widths.
   - Added **"+ New Project / Clear View"** button to toggle between project creation and active run inspection without state loss.
   - Expanded prompt analysis readiness and clarification cards to full container width with high contrast badges.

2. **Centered Equal-Width Contact Hub (`page-contact-hub`)**:
   - Redesigned from an asymmetrical grid into an elegant, centered, equal-width stacked card hierarchy.
   - Cleanly groups Contact Info, Direct Inquiry Form, and Department Directory with responsive spacing.

3. **Auto-Fallback Google Maps Embed (`ui-location-hours`)**:
   - Upgraded the "Load Interactive Map" action to instantly render a secure Google Maps iframe embed based on the displayed address or coordinates, with no API key requirement.

4. **Streamlined Non-Redundant Footer (`ui-static-header-footer`)**:
   - Removed bloated duplicate navigation links from the footer while maintaining legal links, copyright, and social icons.

5. **Full-Width Legal Reader (`page-legal-docs`)**:
   - Eliminated narrow prose constraints (`68ch`), allowing Privacy Policy, Terms of Service, and Disclaimer cards to expand to the standard 1200px max-width container matching header metadata.

---

## Multi-Workspace Architecture & Admin Control Plane

The Next.js 15 frontend is organized into a clean multi-workspace App Router architecture with shared `SessionProvider` and `LlmSettingsProvider` contexts:

| Route | Workspace | Purpose |
|---|---|---|
| `/` | **Launcher Hub** | Live project stats, 4 Build Studio cards, 3 Engineering Tool cards, Recent Projects, and Admin quick links. |
| `/create/static-web` | **Static Website Studio** | 5-step `ProjectStudio` configurator with live preview & themes (`workspace_profile="static-web"`). |
| `/create/dynamic-web` | **Full-Stack Studio** | 6-step `FullStackStudio` with Backend stack, DB Studio attachment, Auth/RBAC, Admin CRUD & Docker. |
| `/create/backend-api` | **Backend API Studio** | `FullStackStudio` in `apiOnly` mode (skips UI/Admin step, auto-tagged `workspace_profile="backend-api"`). |
| `/create/mobile-app` | **Mobile App Studio** | `MobileAppComposer` targeting Flutter, React Native/Expo, or Android Kotlin/Compose. |
| `/projects` & `/projects/[id]` | **Projects & Scoped Inspector** | Profile-filterable project list and profile-scoped `RunInspector` (Artifacts, Live Preview, Git Diff, Rollback, Iterate, Adaptive Decisions). |
| `/databases`, `/inspector`, `/refactor` | **Engineering Tools** | Standalone Database Studio, Code Inspector, and Existing Repo Refactoring workspaces. |
| `/admin/master`, `/admin/agents`, `/admin/docker`, `/admin/vault`, `/admin/users`, `/admin/settings` | **Admin Control Plane** | Role-guarded (`<RoleGuard allow={["admin"]}>`) operations suite for the unrestricted Master Dashboard, Agent Workforce, Docker Fleet, Asset Vault, Users & RBAC, and Platform Settings. |

---

## Multi-User Authentication & Backend RBAC (Option A)

Optional server-enforced authentication and role-based access control (Alembic `0007`: `users`, `user_sessions`, `runs.owner_user_id`):

- **Feature-Flagged:** Defaults to `AUTH_ENABLED=false` for zero-friction local solo development. Set `AUTH_ENABLED=true` in `.env` and restart `api` to enforce login cookies and RBAC.
- **Passwords & Sessions:** Salted **Argon2id** (`argon2-cffi`) hashes and 256-bit cryptographically random opaque session tokens (SHA-256 hashed at rest) delivered in `HttpOnly; SameSite=Lax` cookies with instant revocation and sliding-window login rate limiting.
- **Strict Single-Admin + First-Run Wizard (`/setup`):** When `AUTH_ENABLED=true` and `users` is empty, `/setup` creates the sole Platform Admin and permanently locks (`403`) thereafter. The sole admin cannot be suspended or deleted.
- **Option A User Provisioning (`/admin/users`):** Invite-only — only the Admin can create standard `user` accounts (with temporary passwords and `must_change_password=true`), suspend/reactivate (revoking sessions immediately), reset passwords, or delete accounts.
- **Backend RBAC & Ownership:** Standard users only see and manage their own runs (`runs.owner_user_id == me`), while Admin accesses all runs plus `/docker/*`, mutating `/vault/*`, `/auth/users/*`, and `/agents/profiles/*`.

---

## Adaptive Agent Intelligence Engine (AAIE v2.0)

AAIE extends the factory's existing `BaseAgent`, `SpecialistProfile`, and LangGraph `FactoryOrchestrator` with safe, declarative adaptability (Alembic `0008`: `specialist_profiles`, `adaptive_decisions`, `specialist_metrics`):

1. **Zero-Token Capability Catalogue & Gap Detector (Stage 1):** Catalogues all 10 built-in specialist packs and 15 pipeline roles (`GET /agents`, `GET /agents/capabilities`, `POST /agents/match`) with deterministic 0-token matching and explicit gap detection for uncovered domains (Rust, Go, Solidity, C#/.NET, Ruby/Rails, Elixir, Three.js/WebGL, PyTorch/ML, Kubernetes/Terraform, GraphQL Federation).
2. **Declarative Specialist Profile Factory & Policy Validator (Stage 2):** Drafts versioned declarative specialist manifests (`POST /agents/profiles/draft`) — **never arbitrary executable Python** — validates them against 6 deterministic safety/anti-injection/file-scope checks (`POST /agents/profiles/{id}/validate`), and manages Admin-approved lifecycle transitions (`activate`, `promote`, `suspend`, `retire`). Active dynamic specialists are automatically reused by the matcher.
3. **Orchestrator Injection, Failure Classification & Decision Timeline (Stage 3):** Injects active dynamic specialist standards into `BaseAgent.get_system_prompt()`, classifies failures deterministically (`POST /agents/classify-failure` — never creating a specialist for missing API keys, runner outages, or rate limits), and surfaces the auditable decision trail via `GET /runs/{run_id}/adaptive-decisions` and `RunInspector`.
4. **Evidence-Based Performance Metrics & Safe `Backend || Frontend` Parallelism (Stage 4):** Tracks real pass rate, duration, tokens, and cost per specialist (`GET /agents/performance/summary`, requiring `≥ 3` runs before marking a profile `PROVEN`). When `ADAPTIVE_PARALLEL_EXECUTION_ENABLED=true`, `FactoryOrchestrator` runs `Backend` and `Frontend` concurrently via `parallel_spoke` with a strict disjoint file-ownership collision guard.

### Optional `.env` Flags (Auth & AAIE)

```env
# Multi-User Auth & RBAC (Option A, Strict Single-Admin)
AUTH_ENABLED=true
AUTH_SESSION_TTL_HOURS=168
AUTH_COOKIE_SECURE=false

# Adaptive Agent Intelligence Engine (AAIE v2.0)
ADAPTIVE_AGENTS_ENABLED=true
ADAPTIVE_AGENTS_MODE=controlled_auto   # off | recommend_only | controlled_auto
ADAPTIVE_PARALLEL_EXECUTION_ENABLED=true
ADAPTIVE_MAX_NEW_PROFILES_PER_RUN=2
ADAPTIVE_MAX_WORKERS_PER_RUN=2

# Enterprise Factory v3.0 (Stages E1–E5)
AGENT_TOOL_LOOP_ENABLED=false          # Stage E1: bounded multi-turn workspace tool loop
AGENT_TOOL_LOOP_MAX_TURNS=8
PER_TASK_EXECUTION_ENABLED=false       # Stage E2: sub-task fan-out from docs/tasks.md
PER_TASK_MAX_SUBTASKS=12
CONTRACT_SYNC_ENABLED=true             # Stage E4: automatic OpenAPI -> TypeScript sync

# OpenRouter Multi-Model Gateway (DeepSeek / Qwen / Kimi / Free + exact usage.cost)
OPENROUTER_API_KEY=sk-or-v1-...
OPENROUTER_MODEL=deepseek/deepseek-v4.1-flash
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=http://localhost:3000
OPENROUTER_APP_NAME=Personal AI Software Factory
# OPENROUTER_DATA_COLLECTION=deny      # Optional Zero Data Retention privacy routing
```

---

## Enterprise Factory v3.0 (Stages E1–E5 — Completed)

Upgrades the platform from single-run app generation to **multi-stage enterprise software delivery** (e.g., 13-stage AI/BI platforms with RAG, pgvector, analytics, and React/TypeScript dashboards):

| Stage | Capability | Key Modules / Routes |
|---|---|---|
| **Stage E1** | **Bounded Workspace Tool Loop** — Provider-agnostic multi-turn `list_files`, `read_file`, `grep_files`, `patch_file`, `write_file` gateway with OWASP LLM06 secret blocklist, role write prefixes, hard turn budget, and full tool audit log | `src/factory/tools/agent_tools.py`, `BaseAgent.run_with_tools()`, `tests/test_agent_tool_gateway.py` |
| **Stage E2** | **Per-Task Execution Engine** — Parses `docs/tasks.md` into ordered sub-tasks, partitions Backend vs. Frontend (splitting mixed tasks), and runs sequential waves to break the 25-file single-call ceiling with cumulative usage and Stage E1 tool-loop integration | `src/factory/orchestrator/task_executor.py`, `src/factory/orchestrator/graph.py`, `tests/test_per_task_executor.py` |
| **Stage E3** | **Multi-Stage Programme Mode** — Persists multi-stage enterprise programmes sharing one persistent workspace repository (`programmes/<slug>`), zero-token `stages.md` auto-importer, strict sequential stage-gate enforcement (`409 Conflict` until Stage `N-1` is approved), and 5-gate stage approval UI | Alembic `0009_programmes.py` (`programmes`, `programme_stages`), `src/factory/api/routers/programmes.py`, `web/app/programmes/page.tsx`, `tests/test_programmes.py` |
| **Stage E4** | **Contract-First OpenAPI → TypeScript Sync** — Zero-RCE Python AST + OpenAPI JSON extractor generating `docs/openapi_contract.json` and strict `frontend/src/api/generated-types.ts` after Backend completes, injected directly into Frontend prompts and verified in QA | `src/factory/tools/contract_sync.py`, `src/factory/orchestrator/graph.py`, `src/factory/agents/frontend.py`, `src/factory/agents/qa.py`, `tests/test_contract_sync.py` |
| **Stage E5** | **Offline Runner v2 & AI/Data Specialist Packs** — Adds 3 enterprise specialist packs (`rag_pgvector`, `python_analytics_pandas`, `react_vite_bi`) to AAIE (13 built-in specialists total), `GET /capabilities` inventory + offline `tsc --noEmit` contract verification in `runner_service.py`, and pre-warmed offline `numpy`/`pandas` in `Dockerfile` | `src/factory/agents/specialists/profiles.py`, `src/factory/runner_service.py`, `Dockerfile`, `tests/test_enterprise_stage5.py` |

### Enterprise Factory v3.5 & OpenRouter Gateway (Completed)

| Upgrade | Capability | Key Modules / Routes |
|---|---|---|
| **K1** | **Autonomous Programme Execution & Git Stage Tagging** — One-click `auto_start`, live 4s polling, auto-populated 4/5 gate evidence from QA/Security/Contract Sync, automatic `git tag stage-NN` on approval, and one-click Git + DB rollback | `src/factory/tools/git.py`, `src/factory/api/routers/programmes.py`, `web/app/programmes/page.tsx` |
| **K2** | **Live Execution Telemetry Panel** — Persists and renders E1 Tool Audit Log, E2 Sub-Task Waves (`T1..Tn`), and E4 Contract Sync schemas/endpoints inside `RunInspector` | `GET /runs/{id}/telemetry`, `web/components/runs/ExecutionTelemetryCard.tsx` |
| **K3** | **One-Click Stage Smoke-Test Verifier** — Boots a stage's generated `docker-compose.yml` in an isolated `smoke-*` namespace, probes `/health`, captures logs on failure, and always tears down cleanly | `src/factory/tools/smoke_tester.py`, `POST /programmes/{id}/stages/{stage_id}/smoke-test`, `tests/test_smoke_tester.py` |
| **K4** | **Cross-Stage Regression Guard & Executive Delivery Dossier** — Blocks auto-approval if Stage `N` passing tests drop below Stage `N-1`'s baseline; one-click downloadable Markdown Delivery Dossier | `GET /programmes/{id}/dossier`, `web/app/programmes/page.tsx` |
| **OpenRouter** | **First-Class OpenRouter Provider** — Access 300+ models (presets: `deepseek/deepseek-v4.1-flash`, `qwen/qwen3.8-flash-next`, `qwen/qwen3.8-flash`, `moonshotai/kimi-k3.1-pro`, `openrouter/free`) with exact real-time `usage.cost` accounting, `HTTP-Referer`/`X-Title` headers, optional ZDR (`OPENROUTER_DATA_COLLECTION=deny`), and live provider forwarding in Programme Mode | `src/factory/llm/openrouter_client.py`, `src/factory/llm/openai_client.py`, `web/components/layout/LlmSettingsBar.tsx`, `tests/test_openrouter_client.py` |

---

## Later Roadmap

- **Phase 6D: Optional Scale-Up**: Redis job queue and Qdrant semantic codebase search for massive multi-million LOC enterprise repositories.

---

## Quick Start (Windows PowerShell, Docker Desktop Running)

```powershell
cd C:\Personal_Ai_Software_Factory
.\scripts\up.ps1      # builds, starts all 4 containers, runs alembic upgrade head, checks /health
.\scripts\test.ps1    # ruff check + pytest (351+ tests) inside the api container
.\scripts\down.ps1    # stop (add -Volumes to wipe the database)
```

If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Manual Commands

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps                                   # all 4 services healthy
docker compose exec api alembic upgrade head
docker compose exec mysql mysql -ufactory -pchange_me factory -e "SHOW TABLES;"
Invoke-RestMethod http://localhost:8000/health      # status=ok, db=ok
docker compose exec api ruff check .
docker compose exec api pytest -v                   # 351+ passed across all suites
docker compose exec web npm run typecheck           # tsc --noEmit (0 errors)
```

## Running Container Services & Ports

| Service | Container Name | Host Port / URL | Internal Port | Description |
|---|---|---|---|---|
| **Web UI** | `ai-factory-web-1` | http://localhost:3000 | `3000` | Next.js 15 multi-workspace platform (Launcher Hub, Studios, Projects, Programmes, Admin Control Plane, Agent Workforce) |
| **API Gateway** | `ai-factory-api-1` | http://localhost:8000 (docs: `/docs`) | `8000` | FastAPI modular monolith, LangGraph orchestrator, `/auth`, `/agents`, `/programmes`, `/runs`, `/fullstack`, `/databases`, `/vault`, `/docker` |
| **Isolated Runner**| `ai-factory-runner-1`| *Internal network only* | `8090` | Hardened disposable multi-language test runner v2 (`pytest`, `tsc`, `node`, `php`, `mvn`, `numpy`/`pandas`, `/capabilities`) |
| **MySQL DB** | `ai-factory-mysql-1` | `localhost:3307` | `3306` | MySQL 8.4 database (`runs`, `tasks`, `artifacts`, `gate_decisions`, `vault_entries`, `users`, `user_sessions`, `specialist_profiles`, `adaptive_decisions`, `specialist_metrics`, `programmes`, `programme_stages`) |

## Engineering & Security Notes

- **Python 3.12 Virtualenv**: Pinned in containers at `/opt/venv`; host bind mounts never contain container binaries.
- **Hot Reload**: Configured with polling (`WATCHFILES_FORCE_POLLING=true` and `WATCHPACK_POLLING=true`) to cross the Windows-to-Docker bind-mount boundary reliably.
- **LF Line Endings**: Normalized to LF by `.gitattributes` (PowerShell scripts stay CRLF).
- **Sandbox Boundary**: The API process cannot escape `workspaces/<run_id>/`; tests run inside the disposable `runner` container on an isolated internal network without Docker socket access or internet access.
