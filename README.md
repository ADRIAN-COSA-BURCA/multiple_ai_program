# Personal AI Software Factory

A multi-agent engineering platform (modular monolith): FastAPI + SQLAlchemy 2 async + MySQL 8.4,
with LangGraph agents arriving in Phase 2.

## Status: Phase 1 — Foundation & Infrastructure

| Piece | Location |
|---|---|
| Typed settings (`pydantic-settings`) | `src/factory/config.py` |
| Shared Pydantic v2 schemas | `src/factory/schemas/` (`common`, `run`, `task`, `artifact`) |
| ORM models + async engine | `src/factory/db/` |
| Alembic migration `0001` (`runs`, `tasks`, `artifacts`, `gate_decisions`) | `src/factory/db/migrations/` |
| FastAPI app + `GET /health` (runs `SELECT 1` on MySQL) | `src/factory/api/` |
| Tests (SQLite, no MySQL needed) | `tests/` |
| PowerShell helpers | `scripts/up.ps1`, `down.ps1`, `test.ps1` |

## Quick start (Windows PowerShell, Docker Desktop running)

```powershell
cd C:\multiple_ai_program
.\scripts\up.ps1      # builds, starts mysql + api, runs alembic upgrade head, calls /health
.\scripts\test.ps1    # ruff check + pytest inside the api container
.\scripts\down.ps1    # stop (add -Volumes to wipe the database)
```

If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Manual commands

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

With `uv` installed on the host you can also run `uv run pytest` and `uv run ruff check .`
directly.

## Ports

- API: http://localhost:8000 (docs at `/docs`)
- MySQL: `localhost:3307` (user `factory`, password from `.env`)

## Notes

- Python 3.12 is pinned in the container; the virtualenv lives at `/opt/venv` inside the image,
  so the bind-mounted source never contains Windows-built packages.
- Hot reload uses polling (`WATCHFILES_FORCE_POLLING=true`) because file events don't cross the
  Windows → Docker boundary reliably.
- Line endings are normalised to LF by `.gitattributes` (PowerShell scripts stay CRLF).
