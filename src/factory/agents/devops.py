"""DevOps & Docker Environment Specialist Agent.

Inspects a generated or ingested project workspace and produces turnkey,
self-contained Docker Desktop files (Dockerfile, docker-compose.yml,
.dockerignore, .env.example, and any DB initialization scripts) so the user
can launch the entire stack on local Docker Desktop with one click.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from factory.agents.backend import (
    GeneratedFile,
    _format_files,
    artifact_type_for,
    normalize_output_path,
)
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.specialists import DEVOPS_CLOUD_SPECIALIST, format_specialist_prompt
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole

MAX_DOCKER_FILES = 12

_DEVOPS_ALLOWED_RE = re.compile(
    r"^(?:"
    r"(?:.+/)?dockerfile(?:\.[a-z0-9_-]+)?|"
    r"docker-compose(?:\.[a-z0-9_-]+)?\.ya?ml|"
    r"compose(?:\.[a-z0-9_-]+)?\.ya?ml|"
    r"\.dockerignore|"
    r"\.env\.example|"
    r"\.env\.sample|"
    r"(?:.+/)?nginx(?:\.[a-z0-9_-]+)?\.conf|"
    r"caddyfile|"
    r"supervisord\.conf|"
    r"docker/.+|"
    r"scripts/.+|"
    r"db/.+\.sql|"
    r"initdb/.+\.sql|"
    r"entrypoint(?:\.[a-z0-9_-]+)?\.sh|"
    r"wait-for(?:-it)?\.sh"
    r")$",
    re.IGNORECASE,
)


def _is_allowed_devops_path(path: str) -> bool:
    return bool(_DEVOPS_ALLOWED_RE.match(path.replace("\\", "/").strip("/")))


class DevOpsOutput(BaseModel):
    """Structured turnkey Docker Desktop packaging output."""

    summary: str
    stack_detected: str = "web"
    primary_service: str = "app"
    internal_port: int = Field(default=8000, ge=1, le=65535)
    needs_database: bool = False
    files: list[GeneratedFile] = Field(default_factory=list)
    run_instructions: str = ""


_ROLE = (
    "You are a Principal DevOps & Containerization Engineer.\n"
    "Your job is to inspect an existing application workspace and generate a 100% turnkey, "
    "self-contained Docker Desktop setup so the application runs immediately with "
    "`docker compose up -d --build` on any Windows/Mac/Linux machine."
)

_RULES = (
    "TURNKEY DOCKER DESKTOP RULES (STRICT):\n"
    "- Return EVERY file in full with no placeholders or TODOs.\n"
    "- ALWAYS produce at minimum: `Dockerfile`, `docker-compose.yml`, `.dockerignore`, and "
    "`.env.example` (preserving any existing app env vars).\n"
    "- CRITICAL (Docker-out-of-Docker compatibility): Do NOT use host bind-mounts like "
    "`./:/app` or `./src:/var/www/html` in `docker-compose.yml`! Instead, COPY all application "
    "source files inside the `Dockerfile` (`COPY . .`) and use named Docker volumes ONLY for "
    "database persistence (e.g. `db_data:/var/lib/mysql`). This guarantees `docker compose up` "
    "works both from inside the Factory container AND directly from the user's terminal.\n"
    "- DYNAMIC PORT BINDING: Expose the primary web/API service using "
    "`\"127.0.0.1:${APP_PORT:-8081}:<internal_port>\"` so the Factory can inject a guaranteed "
    "conflict-free host port automatically. If a database service is included, expose it as "
    "`\"127.0.0.1:${DB_PORT:-3308}:<db_port>\"` (optional/convenient for local inspection).\n"
    "- STACK-SPECIFIC PATTERNS:\n"
    "  * Static HTML/CSS/JS site (e.g. `frontend/index.html` or `index.html`): use "
    "`nginx:1.27-alpine`, copy static files into `/usr/share/nginx/html`, expose port 80.\n"
    "  * Python FastAPI/Flask/Django: use `python:3.12-slim`, install requirements, copy app, "
    "run uvicorn/gunicorn on `0.0.0.0:8000`.\n"
    "  * PHP 8.2+/8.3+: use `php:8.3-apache` (or php-fpm + nginx), enable `pdo_mysql`/`pdo` "
    "and `mod_rewrite`, copy code to `/var/www/html`, configure DocumentRoot to `public/` if "
    "`public/index.php` exists, expose port 80.\n"
    "  * Node.js / Express / Next.js: use `node:22-alpine`, install deps, build if needed, "
    "expose port 3000.\n"
    "  * Full-stack (Backend + `frontend/`): serve both cleanly via separate services or a "
    "single reverse-proxied container so the user gets ONE working primary URL.\n"
    "- Add `healthcheck:` on database services and `depends_on: { db: { condition: "
    "service_healthy } }` on app services that need a DB.\n"
    "- DATABASE AUTO-SEEDING (when `db/schema.sql` or `db/db_contract.json` exists for MySQL, "
    "MariaDB, or PostgreSQL): Do NOT host-bind-mount `./db` into the DB container! Instead, emit "
    "`docker/Dockerfile.db` (`FROM mysql:8.4` / `postgres:16-alpine` / `mariadb:11`) that "
    "`COPY db/schema.sql /docker-entrypoint-initdb.d/01_schema.sql` (and `db/seed.sql` -> "
    "`/docker-entrypoint-initdb.d/02_seed.sql` when present), and reference `build: { context: ., "
    "dockerfile: docker/Dockerfile.db }` in `docker-compose.yml` so first-boot auto-seeding works "
    "100% inside Docker-out-of-Docker!\n"
    "- Never output a real `.env` file (only `.env.example`); the runtime manager generates `.env`."
)

_SYSTEM_PROMPT = "\n\n".join(
    (
        _ROLE,
        _RULES,
        format_specialist_prompt([DEVOPS_CLOUD_SPECIALIST], mode="build"),
    )
)


class DevOpsAgent(BaseAgent[DevOpsOutput]):
    """Generates turnkey Dockerfile, docker-compose.yml, and container startup files."""

    role = AgentRole.DEVOPS
    output_schema = DevOpsOutput
    system_prompt = _SYSTEM_PROMPT

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: DevOpsOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.files:
            raise ValueError("DevOps agent returned no Docker configuration files.")
        if len(parsed.files) > MAX_DOCKER_FILES:
            raise ValueError(
                f"DevOps agent returned {len(parsed.files)} files (max {MAX_DOCKER_FILES})."
            )

        artifacts: list[ArtifactSpec] = []
        seen: set[str] = set()
        for file in parsed.files:
            path = normalize_output_path(file.path)
            key = path.lower()
            if key.startswith("docs/"):
                raise ValueError(f"DevOps agent cannot write under docs/: {path}")
            if not _is_allowed_devops_path(path):
                raise ValueError(
                    f"DevOps agent can only write container/infra files, not application code: {path}"
                )
            if key in seen:
                raise ValueError(f"DevOps agent returned duplicate path: {path}")
            seen.add(key)
            artifacts.append(
                ArtifactSpec(
                    name=path[:200],
                    path=path,
                    artifact_type=artifact_type_for(path),
                    content=file.content,
                )
            )

        return AgentResult(
            summary=parsed.summary,
            artifacts=artifacts,
            raw_output=parsed.model_dump(),
            usage=usage,
        )

    async def prepare_workspace(
        self,
        *,
        run_id: str,
        project_name: str,
        prompt: str,
        existing_files: dict[str, str],
        instruction: str | None = None,
    ) -> tuple[DevOpsOutput, list[ArtifactSpec], LLMUsage]:
        """Inspect workspace files and generate turnkey Docker Desktop configuration."""
        file_list = "\n".join(f"- `{p}`" for p in sorted(existing_files.keys())) or "- (empty)"
        extra = (
            f"\n## Additional User Packaging Request\n{instruction.strip()}\n"
            if instruction
            else ""
        )
        priority_names = {
            "requirements.txt",
            "pyproject.toml",
            "package.json",
            "composer.json",
            "pom.xml",
            "build.gradle",
            "app/main.py",
            "main.py",
            "db_contract.json",
            "schema.sql",
            "seed.sql",
            "docker-compose.yml",
            "dockerfile",
        }
        devops_priority = {
            p
            for p in existing_files
            if p.lower() in priority_names or p.rsplit("/", 1)[-1].lower() in priority_names
        }
        has_db_schema = any(
            p.replace("\\", "/").lower() in ("db/schema.sql", "schema.sql") for p in existing_files
        )
        has_db_seed = any(
            p.replace("\\", "/").lower() in ("db/seed.sql", "seed.sql") for p in existing_files
        )
        db_init_note = ""
        if has_db_schema:
            seed_clause = (
                " and `db/seed.sql` -> `/docker-entrypoint-initdb.d/02_seed.sql`"
                if has_db_seed
                else ""
            )
            db_init_note = (
                "\n## Full-Stack Database Auto-Seeding Required\n"
                "This workspace contains a verified Database Studio bundle (`db/schema.sql`). "
                "Generate `docker/Dockerfile.db` copying `db/schema.sql` -> "
                f"`/docker-entrypoint-initdb.d/01_schema.sql`{seed_clause} and wire it in "
                "`docker-compose.yml` (`needs_database: true`, with `healthcheck` and "
                "`depends_on: service_healthy`).\n"
            )
        user_prompt = (
            f"## Project\n- **Name:** `{project_name}`\n- **Original Goal:** {prompt}\n"
            f"{extra}{db_init_note}\n"
            f"## Existing Workspace File Tree\n{file_list}\n\n"
            f"## Key Workspace Files\n{_format_files(existing_files, priority_paths=devops_priority)}\n\n"
            "Generate a complete, turnkey Docker Desktop configuration (`Dockerfile`, "
            "`docker-compose.yml`, `.dockerignore`, `.env.example`, and any needed startup/DB "
            "init files) so this application builds and runs immediately with "
            "`docker compose up -d --build`."
        )
        ctx = AgentContext(
            run_id=run_id,
            task_id="devops-prepare",
            project_name=project_name,
            prompt=user_prompt,
            task_title="Prepare Turnkey Docker Desktop Environment",
        )
        res = await self.run(ctx)
        parsed = DevOpsOutput.model_validate(res.raw_output)
        return parsed, res.artifacts, res.usage
