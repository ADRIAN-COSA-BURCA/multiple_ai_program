# NEXUS AI — Master Architecture & Schema Contract (Factory v3.5 Ready)

## 1. Product Identity & Hard Engineering Invariants
- **Product:** NEXUS AI — Intelligent Business Analysis & Decision Support Platform (three-tier modular monolith: React+TS+Vite frontend, FastAPI+Python backend + background worker, PostgreSQL 16+pgvector + Redis + local/S3 object storage).
- **Deterministic Computation Law:** Python (`pandas`, `numpy`) performs ALL KPIs, totals, percentages, trends, and outlier checks. The LLM NEVER computes authoritative numbers from raw rows; it only interprets validated results.
- **Permission-First Retrieval Law:** Every query and pgvector search MUST filter by `workspace_id` INSIDE SQL `WHERE` BEFORE top-k ranking. Never rely on LLM prompts for tenant isolation.
- **Grounded Evidence Law:** Every document claim must cite real `chunk_id` + `document_id` + `page_number`. Return explicit `insufficient_evidence` when retrieval scores fall below threshold. Never fabricate citations or confidence %.
- **Offline Testability Law (Runner v2):** All LLM, embedding, and object-storage adapters sit behind clean interfaces (`LLMProvider`, `EmbeddingProvider`, `ObjectStorage`) with deterministic offline fakes so `pytest` passes 100% offline with zero network calls.

## 2. Target Monorepo Layout
- `backend/app/main.py` (FastAPI app, CORS, `/health`, `/api/v1` router)
- `backend/app/core/` (`config.py`, `security.py` Argon2id + HttpOnly/JWT sessions, `logging.py`, `exceptions.py`)
- `backend/app/db/` (`base.py`, `session.py`, `models.py`, `migrations/` Alembic)
- `backend/app/modules/` (`auth`, `workspaces`, `documents`, `knowledge`, `assistant`, `datasets`, `analytics`, `assessments`, `orchestration`, `reports`, `audit`)
- `backend/app/ai/` (`gateway.py`, `embeddings.py`, `rag.py`, `agents.py`, `tools.py`, `validators.py`)
- `backend/tests/` (`conftest.py`, `test_health.py`, `test_auth.py`, `test_documents.py`, `test_rag.py`, `test_datasets.py`, `test_analytics.py`, `test_assessments.py`, `test_orchestration.py`, `test_reports.py`)
- `worker/worker.py` (async job consumer sharing `backend/app` packages)
- `frontend/src/` (`app/`, `components/ui/`, `components/charts/`, `features/`, `api/generated-types.ts` auto-synced by E4)
- `docker-compose.yml` (`postgres` pgvector/pgvector:pg16, `redis:7-alpine`, `backend`, `worker`, `frontend`)

## 3. Locked PostgreSQL 16 + pgvector Schema (ALL 12 Stages MUST Match 1:1)
All PKs are `UUID`. All workspace-owned tables include `workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE` + index.
1. `users`: `id`, `email` (UNIQUE), `password_hash`, `full_name`, `is_active`, `created_at`, `updated_at`
2. `workspaces`: `id`, `name`, `slug` (UNIQUE), `created_by UUID FK->users`, `created_at`, `updated_at`
3. `workspace_members`: `id`, `workspace_id`, `user_id`, `role` (`owner|admin|analyst|viewer`), UNIQUE(`workspace_id`, `user_id`)
4. `documents`: `id`, `workspace_id`, `uploaded_by`, `filename`, `mime_type`, `size_bytes`, `sha256`, `storage_key`, `status` (`uploaded|queued|extracting|chunking|embedding|indexed|failed`), `page_count`, `error_message`, `created_at`
5. `document_chunks`: `id`, `workspace_id`, `document_id FK->documents`, `chunk_index`, `page_number`, `section_title`, `content TEXT`, `tsv TSVECTOR`, `embedding VECTOR(1536)` (HNSW cosine index), `created_at`
6. `datasets`: `id`, `workspace_id`, `uploaded_by`, `name`, `filename`, `file_format` (`csv|xlsx`), `created_at`
7. `dataset_versions`: `id`, `workspace_id`, `dataset_id FK->datasets`, `version_number`, `storage_key`, `row_count`, `column_count`, `profile_json JSONB`, `quality_warnings_json JSONB`, `created_at` (immutable)
8. `conversations`: `id`, `workspace_id`, `user_id`, `title`, `created_at`, `updated_at`
9. `messages`: `id`, `workspace_id`, `conversation_id FK->conversations`, `role` (`user|assistant`), `content TEXT`, `answer_type` (`document_grounded|data_derived|insufficient_evidence|general`), `citations_json JSONB`, `model_version`, `created_at`
10. `analysis_runs`: `id`, `workspace_id`, `created_by`, `question TEXT`, `request_type`, `status` (`received|classified|planned|executing|validating|completed|partial|failed|cancelled`), `plan_json JSONB`, `prompt_tokens INT`, `completion_tokens INT`, `estimated_cost_usd NUMERIC(12,6)`, `started_at`, `finished_at`
11. `workflow_steps`: `id`, `workspace_id`, `run_id FK->analysis_runs`, `step_order`, `component_name`, `agent_name`, `status`, `input_summary`, `output_summary`, `tool_calls_json JSONB`, `duration_ms`, `error_message`, `created_at`
12. `assessments`: `id`, `workspace_id`, `run_id FK->analysis_runs`, `title`, `question`, `period_start`, `period_end`, `status`, `executive_summary TEXT`, `kpis_json JSONB`, `charts_json JSONB`, `methodology_json JSONB`, `limitations_json JSONB`, `created_at`
13. `findings`: `id`, `workspace_id`, `assessment_id FK->assessments`, `title`, `category`, `statement TEXT`, `evidence_strength` (`strong|moderate|limited|insufficient|conflicting`), `business_impact`, `priority`, `limitations`, `evidence_refs_json JSONB`, `review_status` (`pending|reviewed`)
14. `risks`: `id`, `workspace_id`, `assessment_id FK->assessments`, `title`, `category`, `description`, `source_type` (`documented|inferred`), `likelihood`, `impact`, `risk_level`, `mitigation`, `owner_name`, `review_status`, `evidence_refs_json JSONB`
15. `recommendations`: `id`, `workspace_id`, `assessment_id FK->assessments`, `title`, `description`, `rationale`, `finding_ids_json JSONB`, `priority`, `expected_benefit`, `success_measure`, `review_status` (`proposed|accepted|rejected|completed`)
16. `reports` & `audit_events`: `reports(id, workspace_id, assessment_id, run_id, title, version, format, storage_key, created_at)` and `audit_events(id, workspace_id, actor_user_id, action, resource_type, resource_id, metadata_json JSONB, created_at)`

## 4. Canonical REST API & Output Contracts
- `GET /health` -> `{"status": "ok", "db": "ok"}`
- `/api/v1/auth`: `POST /register`, `POST /login`, `POST /logout`, `GET /me`
- `/api/v1/workspaces`: `GET /`, `POST /`, `GET /{id}/members`, `POST /{id}/members`
- `/api/v1/documents`: `POST /` (multipart), `GET /`, `GET /{id}`, `DELETE /{id}`, `POST /search`
- `/api/v1/assistant`: `POST /messages`, `GET /conversations`, `GET /conversations/{id}/messages`
- `/api/v1/datasets`: `POST /` (CSV/XLSX), `GET /`, `GET /{id}/profile`, `POST /{id}/analyze`
- `/api/v1/analysis-runs`: `POST /`, `GET /`, `GET /{id}`, `GET /{id}/events` (SSE), `POST /{id}/cancel`
- `/api/v1/assessments`: `GET /`, `GET /{id}`, `PATCH /{id}/findings/{fid}`, `PATCH /{id}/recommendations/{rid}`
- `/api/v1/reports`: `GET /`, `GET /{id}`, `GET /{id}/export?format=pdf|markdown|json|csv`
- **Frontend Contract Rule:** Import all API DTOs from `frontend/src/api/generated-types.ts`. Never duplicate backend DTOs manually or perform authoritative KPI math in React.
