# NEXUS AI — 12-Stage Factory Execution Plan

## Stage 1: Repository, FastAPI Backend, React/Vite Frontend & Docker Foundation
Build the reproducible three-tier monorepo foundation so frontend, FastAPI backend, PostgreSQL+pgvector, and Redis boot cleanly and pass automated checks.
- `docker-compose.yml` (postgres pgvector/pgvector:pg16, redis:7-alpine, backend, frontend) and `.env.example`
- `backend/pyproject.toml`, `backend/alembic.ini`, `backend/app/main.py` with CORS, structured logging, and `GET /health` returning `{"status": "ok", "db": "ok"}`
- `backend/app/core/config.py`, `backend/app/db/base.py`, `backend/app/db/session.py`, and initial Alembic setup
- `frontend/package.json`, `frontend/tsconfig.json` (strict mode), `frontend/vite.config.ts`, `frontend/src/app/App.tsx`, and health check indicator calling `GET /health`
- `backend/tests/conftest.py` and `backend/tests/test_health.py` (at least 4 offline pytest tests using SQLite/AsyncClient)

## Stage 2: Identity, Workspaces, RBAC & Audit Foundation
Implement secure authentication, multi-workspace ownership, role-based access control (`owner`, `admin`, `analyst`, `viewer`), and security audit logging before storing any business data.
- `backend/app/db/models.py` (tables: `users`, `workspaces`, `workspace_members`, `audit_events`) + Alembic migration
- `backend/app/core/security.py` (Argon2id password hashing, signed HttpOnly session/JWT tokens, `get_current_user` & `require_workspace_role` dependencies)
- `backend/app/modules/auth/router.py` (`POST /api/v1/auth/register`, `/login`, `/logout`, `GET /me`) and `backend/app/modules/workspaces/router.py` (`GET/POST /api/v1/workspaces`, member role management)
- `frontend/src/features/authentication/LoginPage.tsx` and `frontend/src/features/workspaces/WorkspaceSelector.tsx`
- `backend/tests/test_auth.py` (at least 8 tests verifying unauthenticated 401, cross-workspace IDOR 403/404, role checks, and audit events; cumulative >= 12 tests)

## Stage 3: Core BI UI Shell, Design Tokens & Navigation
Build the executive Business Intelligence application shell, reusable UI primitives, protected routing, and consistent loading/empty/error states (no fake hardcoded metrics).
- `frontend/src/styles/tokens.css` (restrained BI colour tokens, dark/light theme support, responsive layout)
- `frontend/src/app/layouts/AppShell.tsx` (SidebarNavigation, PageHeader, WorkspaceSelector, mobile drawer)
- `frontend/src/components/ui/` (`StatusBadge.tsx`, `LoadingState.tsx`, `EmptyState.tsx`, `ErrorState.tsx`, `KpiCard.tsx`)
- `frontend/src/app/router.tsx` (protected routes for Overview, Assistant, Documents, Datasets, Analysis Runs, Assessments, Reports, Admin)
- `backend/tests/test_health.py` and `frontend/src/test/AppShell.test.tsx` (keep all >= 12 backend tests passing)

## Stage 4: Document Upload, Object Storage & Asynchronous Extraction Slice
Deliver Vertical Slice 1: upload a PDF/DOCX/TXT/Markdown business document, validate MIME/size/checksum, store original via `ObjectStorage` adapter, extract text preserving page/section metadata, and display live processing status.
- `backend/app/db/models.py` (`documents` table with states `uploaded|queued|extracting|chunking|embedding|indexed|failed`) + Alembic migration
- `backend/app/infrastructure/storage.py` (`ObjectStorage` interface + local filesystem adapter)
- `backend/app/modules/documents/extractor.py` (PDF, DOCX, TXT, Markdown extraction preserving page/section metadata; safe failure on corrupt files)
- `backend/app/modules/documents/router.py` (`POST/GET/DELETE /api/v1/documents`, `GET /api/v1/documents/{id}`) and `worker/worker.py` ingestion job handler
- `frontend/src/features/documents/DocumentsPage.tsx` (drag-and-drop upload, status badges, error retry, delete)
- `backend/tests/test_documents.py` (at least 6 tests covering upload, extraction, corrupt-file rejection, and cross-workspace isolation; cumulative >= 18 tests)

## Stage 5: Knowledge Indexing, pgvector Hybrid Search & Permission-Filtered RAG Retrieval
Make extracted documents searchable via deterministic overlapping chunking, replaceable `EmbeddingProvider`, PostgreSQL `pgvector` + `tsvector` hybrid Reciprocal Rank Fusion (RRF), and strict SQL-level workspace ACL filtering.
- `backend/app/db/models.py` (`document_chunks` table with `page_number`, `section_title`, `tsv`, `embedding VECTOR(1536)`) + Alembic migration
- `backend/app/ai/embeddings.py` (`EmbeddingProvider` interface + deterministic offline hash-vector fake adapter + provider adapter)
- `backend/app/ai/rag.py` (chunker, hybrid vector + keyword RRF retrieval with SQL `WHERE workspace_id = :wid` BEFORE top-k ranking, relevance threshold, `insufficient_evidence` guard, citation ID validator)
- `backend/app/modules/knowledge/router.py` (`POST /api/v1/documents/search` returning ranked snippets with document/page references)
- `frontend/src/features/documents/DocumentSearchPanel.tsx` (indexing status + search results with page/section links)
- `backend/tests/test_rag.py` (at least 6 tests proving workspace isolation, citation validation, RRF ranking, and insufficient-evidence handling; cumulative >= 24 tests)

## Stage 6: Provider-Neutral LLM Gateway & Grounded AI Assistant
Add the provider-neutral `ModelGateway` and conversational AI Assistant that returns cited, schema-validated answers (`document_grounded`, `data_derived`, `insufficient_evidence`) with persisted threads and prompt-injection defense.
- `backend/app/db/models.py` (`conversations`, `messages` tables) + Alembic migration
- `backend/app/ai/gateway.py` (`LLMProvider` interface, timeout/retry/token-usage accounting, deterministic offline fake provider for tests)
- `backend/app/modules/assistant/service.py` and `router.py` (`POST /api/v1/assistant/messages`, `GET /api/v1/assistant/conversations`, citation verification against retrieved chunk IDs, delimiter-fenced untrusted context)
- `frontend/src/features/assistant/AssistantPage.tsx` (conversation sidebar, composer, answer-type badge, clickable inline citations opening source passage drawer)
- `backend/tests/test_assistant.py` (at least 6 tests covering cited answers, unsupported-question abstention, prompt-injection resistance, and thread persistence; cumulative >= 30 tests)

## Stage 7: Dataset Ingestion (CSV/XLSX), Data Quality Profiling & Immutable Versioning
Deliver Vertical Slice 2 (Part 1): safely import CSV/XLSX spreadsheets via pandas, profile columns/types/missing/duplicates/date ranges, record quality warnings, and store immutable `dataset_versions`.
- `backend/app/db/models.py` (`datasets`, `dataset_versions` tables) + Alembic migration
- `backend/app/modules/datasets/profiler.py` (pandas CSV/XLSX loader with size/row caps, type inference, missing/duplicate/invalid-date detection, JSON-safe NaN/Inf sanitization)
- `backend/app/modules/datasets/router.py` (`POST /api/v1/datasets`, `GET /api/v1/datasets`, `GET /api/v1/datasets/{id}/profile`, bounded row preview)
- `frontend/src/features/datasets/DatasetsPage.tsx` (upload, version history, column type & quality warnings table, bounded preview)
- `backend/tests/test_datasets.py` (at least 6 tests covering CSV/XLSX profiling, NaN sanitization, immutable versioning, and malformed file rejection; cumulative >= 36 tests)

## Stage 8: Deterministic Python Analytics Engine & BI Visualisations
Deliver Vertical Slice 2 (Part 2): build the allow-listed pandas/NumPy KPI & chart calculation engine (zero arbitrary code execution, zero LLM arithmetic) and interactive Recharts dashboards.
- `backend/app/modules/analytics/engine.py` (allow-listed operations: sum/mean/median/grouped/filtered aggregation, period comparison, revenue/cost growth & operating margin KPIs, trend & explainable z-score/IQR outlier screening, correlation with non-causation warning)
- `backend/app/modules/analytics/charts.py` (typed `ChartSpec` builder for line trends, category bar charts, composition bars, and data-quality charts)
- `backend/app/modules/analytics/router.py` (`POST /api/v1/datasets/{id}/analyze` returning typed `KPIResult` with formula, filters, record count, dataset_version, and `ChartSpec`)
- `frontend/src/components/charts/` (`TrendChart.tsx`, `CategoryBarChart.tsx`) and `frontend/src/features/datasets/AnalyticsWorkspace.tsx` (KPI cards, formula inspection drawer, filters)
- `backend/tests/test_analytics.py` (at least 8 independently verified math tests proving exact KPI accuracy, division-by-zero guards, and rejection of unknown operations; cumulative >= 44 tests)

## Stage 9: Canonical Business Intelligence Assessment Contracts & Findings/Risks Assembly
Establish the versioned Pydantic + SQL canonical `Assessment` object (`findings`, `risks`, `recommendations`, `kpis`, `charts`, `methodology`, `limitations`) with strict evidence validation so UI and exports render from one source of truth.
- `backend/app/db/models.py` (`assessments`, `findings`, `risks`, `recommendations` tables) + Alembic migration
- `backend/app/modules/assessments/schemas.py` (versioned Pydantic contracts with `evidence_strength` enum: `strong|moderate|limited|insufficient|conflicting`)
- `backend/app/modules/assessments/validator.py` (`OutputValidationService` verifying every finding links to real workspace evidence or is labelled hypothesis, and every recommendation links to existing finding IDs)
- `backend/app/modules/assessments/router.py` (`GET /api/v1/assessments`, `GET /api/v1/assessments/{id}`, `PATCH` review/comment/status endpoints)
- `frontend/src/features/assessments/AssessmentOverviewPage.tsx` (executive KPI cards, findings register, risk register, recommendations, evidence panel)
- `backend/tests/test_assessments.py` (at least 6 tests verifying valid assembly and rejection of ungrounded findings or dangling recommendation IDs; cumulative >= 50 tests)

## Stage 10: Bounded Multi-Stage Agent Orchestration & Specialist Agents
Add the controlled workflow state machine (`received -> classified -> planned -> executing -> validating -> completed`), `ToolGateway` with independent server-side permission checks, and typed specialist agents (`BusinessAnalyst`, `KnowledgeAgent`, `DataAnalyst`, `RiskAnalyst`, `ReportWriter`).
- `backend/app/db/models.py` (`analysis_runs`, `workflow_steps` tables) + Alembic migration
- `backend/app/ai/tools.py` (`ToolRegistry` & `ToolGateway` enforcing workspace permissions, schema validation, read-only default, and rate/timeout limits)
- `backend/app/ai/agents.py` (`BaseAgent` ABC + typed `BusinessAnalystAgent`, `KnowledgeAgent`, `DataAnalystAgent`, `RiskAnalystAgent`, `ReportWriterAgent`)
- `backend/app/modules/orchestration/engine.py` and `router.py` (`POST /api/v1/analysis-runs`, `GET /{id}`, `GET /{id}/events` SSE stream, `POST /{id}/cancel`, max steps/retries/token/cost budgets)
- `frontend/src/features/analysis-runs/AnalysisRunsPage.tsx` (request form, live execution timeline, agent/tool event cards, cancel control)
- `backend/tests/test_orchestration.py` (at least 8 tests covering full state transitions, unknown tool rejection, budget enforcement, cancellation, and partial failure; cumulative >= 58 tests)

## Stage 11: Complete BI Output Experience, Evidence Explorer & Multi-Format Exports
Deliver the full `output.md` presentation and export layer: interactive Evidence Explorer, Methodology & Limitations panel, Risk Matrix, Assessment Comparison, and canonical PDF/Markdown/JSON/CSV report exporters.
- `backend/app/db/models.py` (`reports` table) + Alembic migration
- `backend/app/modules/reports/exporters.py` (Executive & Detailed report exporters for Markdown, JSON, CSV with formula-injection escaping, and PDF rendered from canonical `Assessment`)
- `backend/app/modules/reports/router.py` (`GET /api/v1/reports`, `GET /api/v1/reports/{id}`, `GET /api/v1/reports/{id}/export?format=pdf|markdown|json|csv` with audit logging)
- `frontend/src/features/evidence/EvidenceExplorer.tsx`, `frontend/src/features/risks/RiskMatrix.tsx`, and `frontend/src/features/reports/ReportsPage.tsx` (preview + export menu)
- `backend/tests/test_reports.py` (at least 6 tests verifying metric parity across API, Markdown, JSON, CSV, and PDF exports plus export ACLs; cumulative >= 64 tests)

## Stage 12: Security Hardening, AI Evaluation Harness, Synthetic Demo Data & Release Polish
Harden security boundaries, add the deterministic AI evaluation test suite, seed fictional demonstration data (6-month revenue/cost CSV + operational report + cost-control policy), and finalize deployment & documentation.
- `sample-data/` (`company_financials_6m.csv`, `monthly_operations_report.md`, `cost_control_policy.md`) and `scripts/seed_demo.py`
- `backend/tests/test_security_eval.py` (IDOR, cross-workspace RAG isolation, indirect prompt injection in documents, malformed tool arguments, CSV formula injection, citation faithfulness evaluation; cumulative >= 72 tests)
- `backend/app/core/middleware.py` (rate limiting, security headers, secret redaction in logs)
- `README.md` (clean-checkout Docker quick start, architecture diagram, and 10-minute interview demonstration script)
