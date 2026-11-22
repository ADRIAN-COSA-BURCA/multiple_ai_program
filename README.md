# Personal AI Software Factory

A multi-agent engineering platform built as a modular monolith (FastAPI, SQLAlchemy 2 async, MySQL 8.4, and LangGraph) designed to build new web applications from scratch as well as analyze, refactor, and improve existing codebases.

## Roadmap & Current Progress

- [x] **Phase 1: Foundation & Infrastructure** — Completed & verified
- [ ] **Phase 2: Core Agent Framework & Orchestrator** — Next
- [ ] **Phase 3: MVP Agent Pipeline (Build From Scratch)** — Planned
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
| Automated tests | `tests/` | 16 tests covering `/health` (healthy and unreachable), Alembic upgrade/downgrade, and Pydantic schema validation rules. |
| Windows PowerShell helpers | `scripts/up.ps1`, `down.ps1`, `test.ps1` | One-command startup, migration, health verification, linting, and testing inside Docker. |

### Verification Results

- `docker compose up -d --build` — both `ai-factory-mysql-1` and `ai-factory-api-1` running and `(healthy)`.
- `alembic upgrade head` — migration `0001` applied cleanly; `SHOW TABLES;` confirmed `alembic_version`, `artifacts`, `gate_decisions`, `runs`, and `tasks`.
- `GET http://localhost:8000/health` — returned `{"status": "ok", "db": "ok"}`.
- `ruff check .` and `pytest -v` — all checks passed (16/16 tests green).
- Local Git repository initialized and pushed to `main`.

---

## Phase 2: Core Agent Framework & Orchestrator (Next)

Phase 2 will build the reusable multi-agent runtime and orchestration backbone on top of the Phase 1 foundation, without yet implementing the full domain-specific agent prompts.

### What We Will Build Next

1. **LLM Client Abstraction (`src/factory/llm/`)**
   - Clean provider-agnostic `LLMClient` interface so additional providers (OpenAI, Anthropic, Ollama) can be added later without changing agent code.
   - **Google Gemini** implementation as the first live provider, supporting structured JSON outputs.
   - **Fake/Deterministic LLM client** for fast, repeatable offline tests without spending API tokens.
   - Per-call and per-run **token usage and cost tracking**.

2. **Safe Workspace & Artifact Tools (`src/factory/tools/`)**
   - Sandboxed file read/write helper strictly confined to each run's workspace directory (blocking path traversal outside `workspaces/<run_id>/`).
   - Versioned artifact writer that saves files to disk, computes SHA-256 hashes and byte sizes, and persists metadata to the `artifacts` table.

3. **Core Agent Framework (`src/factory/agents/`)**
   - `BaseAgent` abstract base class defining a clean `run()` + Pydantic structured output validation contract.
   - Standard agent input/output envelopes and error handling so every agent produces validated, inspectable results.

4. **LangGraph Hub-and-Spoke Orchestrator (`src/factory/orchestrator/`)**
   - Minimal sequential LangGraph state machine coordinating runs, tasks, and human-in-the-loop approval gates.
   - Database persistence wired to `runs`, `tasks`, `artifacts`, and `gate_decisions`.
   - API endpoints (and/or CLI entry point) to create a run, inspect its status/tasks/artifacts, and submit approve/reject gate decisions.

5. **Verification & Tests**
   - Unit and integration tests using the fake LLM client to verify end-to-end orchestration, artifact versioning, gate pausing/resuming, and workspace boundary enforcement.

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
