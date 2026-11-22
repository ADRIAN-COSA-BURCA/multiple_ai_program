# Personal AI Software Factory

A multi-agent engineering platform built as a modular monolith (FastAPI, SQLAlchemy 2 async, MySQL 8.4, and LangGraph) designed to build new web applications from scratch as well as analyze, refactor, and improve existing codebases.

## Roadmap & Current Progress

- [x] **Phase 1: Foundation & Infrastructure** — Completed & verified
- [x] **Phase 2: Core Agent Framework & Orchestrator** — Completed & verified
- [x] **Post-Phase 2 Audit & Hardening** — Completed (4 fixes, 37 tests)
- [ ] **Phase 3: MVP Agent Pipeline (Build From Scratch)** — Next
- [ ] **Phase 4: Existing Project Ingestion** — Planned
- [ ] **Phase 5: Web UI (Next.js)** — Planned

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

### Plan adjustments agreed for Phase 3

- **Git inside the container:** `python:3.12-slim` has no `git`, so it will be added to the `Dockerfile` to allow one Git repository per generated project.
- **Execution model:** a full pipeline makes several LLM calls and can take up to a minute, so `factory run` (CLI) will run synchronously while the HTTP start/resume endpoints will use FastAPI background tasks. Redis stays deferred.
- **Local `.env`:** add `GEMINI_MODEL=gemini-2.5-flash` and a `GEMINI_API_KEY` before the first live Gemini run (the offline `LLM_PROVIDER=fake` mode needs neither).

---

## Phase 3: MVP Agent Pipeline — Build From Scratch (Next)

Phase 3 will implement the first end-to-end vertical slice of real agents working together on a prompt and outputting versioned Markdown and code artifacts.

### What We Will Build Next

1. **Four Core Domain Agents (`src/factory/agents/`)**
   - **Product Manager (`product_manager.py`):** Turns a user prompt into a structured PRD (`docs/prd.md`).
   - **Architect (`architect.py`):** Reads the PRD and produces a system architecture and API/DB specification (`docs/architecture.md`).
   - **Tech Lead (`tech_lead.py`):** Reads the PRD + architecture and creates an ordered engineering task plan (`docs/tasks.md`).
   - **Backend Engineer (`backend.py`):** Reads the specs and generates initial backend source files inside `workspaces/<run_id>/`.

2. **Default Build-From-Scratch Pipeline & Git Workspace Init**
   - Standard sequential pipeline definition (`PM -> Architect -> [Human Gate] -> Tech Lead -> Backend`) wired into `FactoryOrchestrator`.
   - Separate local Git repository initialized per generated project workspace.

3. **Execution Endpoints & CLI Entry Point**
   - API endpoints `POST /runs/{run_id}/start` and `POST /runs/{run_id}/resume` to drive the pipeline over HTTP.
   - CLI entry point (`factory run`) so you can run a full pipeline from the terminal with either `LLM_PROVIDER=fake` (offline) or `LLM_PROVIDER=gemini` (live Gemini API key).

4. **End-to-End Verification & Tests**
   - Automated tests verifying all 4 agents execute in sequence, pause at the human gate, resume after approval, and emit versioned Markdown and code artifacts.

---

## Quick Start (Windows PowerShell, Docker Desktop Running)

```powershell
cd C:\multiple_ai_program
.\scripts\up.ps1      # builds, starts mysql + api, runs alembic upgrade head, calls /health
.\scripts\test.ps1    # ruff check + pytest inside the api container
.\scripts\down.ps1    # stop (add -Volumes to wipe the database)
```

If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Manual Commands

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps                                   # both services (healthy)
docker compose exec api alembic upgrade head
docker compose exec mysql mysql -ufactory -pchange_me factory -e "SHOW TABLES;"
Invoke-RestMethod http://localhost:8000/health      # status=ok, db=ok
docker compose exec api ruff check .
docker compose exec api pytest -v
```

With `uv` installed on the host you can also run `uv run pytest` and `uv run ruff check .` directly.

## Ports

- **API:** http://localhost:8000 (interactive docs at `/docs`)
- **MySQL:** `localhost:3307` (user `factory`, password from `.env`)

## Engineering Notes

- Python 3.12 is pinned in the container; the virtualenv lives at `/opt/venv` inside the image so the bind-mounted source never contains Windows-built packages.
- Hot reload uses polling (`WATCHFILES_FORCE_POLLING=true`) because native file-watch events do not reliably cross the Windows-to-Docker bind-mount boundary.
- Line endings are normalized to LF by `.gitattributes` (PowerShell scripts stay CRLF).
