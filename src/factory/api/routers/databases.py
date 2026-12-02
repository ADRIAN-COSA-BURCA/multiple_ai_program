"""Database Studio REST endpoints (Phase DB-2).

Standalone endpoints for analyzing, generating, verifying (with automatic SQL self-repair),
auditing/upgrading, listing, inspecting, and downloading Database Studio projects.
All projects persist under `workspaces/_databases/<slug>/` with a canonical
`db_contract.json` ready for future Full-Stack Dynamic Web App Mode import.
"""

from __future__ import annotations

import asyncio
import io
import json
import re
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from factory.agents.base import AgentContext
from factory.agents.db_analyst import (
    DatabaseAnalystAgent,
    detect_db_domain_from_prompt,
    format_db_config_brief,
    load_db_registry,
)
from factory.agents.db_architect import DatabaseArchitectAgent, build_db_contract
from factory.api.deps import get_current_user, get_llm_client
from factory.config import Settings, get_settings
from factory.llm.base import LLMClient
from factory.schemas.database_studio import (
    DatabaseStudioConfig,
    DbAnalysisOutput,
    DbArchitectOutput,
    DbGeneratedFile,
    DbProjectDetail,
    DbProjectSummary,
)
from factory.tools.db_verifier import verify_database_bundle

router = APIRouter(
    prefix="/databases", tags=["databases"], dependencies=[Depends(get_current_user)]
)

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,80}$")
_MAX_REPAIR_ATTEMPTS = 2


class DbAnalyzeRequest(BaseModel):
    project_slug: str = Field(default="my-database", min_length=2, max_length=80)
    prompt: str = Field(min_length=3, max_length=200_000)
    config: DatabaseStudioConfig = Field(default_factory=DatabaseStudioConfig)
    answers: dict[str, str] = Field(default_factory=dict)
    existing_schema: str | None = Field(default=None, max_length=200_000)


class DbAnalyzeResponse(DbAnalysisOutput):
    detected_preset: str
    detected_confidence: float


class DbGenerateRequest(BaseModel):
    project_slug: str = Field(min_length=2, max_length=80)
    prompt: str = Field(min_length=3, max_length=200_000)
    config: DatabaseStudioConfig = Field(default_factory=DatabaseStudioConfig)
    answers: dict[str, str] = Field(default_factory=dict)
    existing_schema: str | None = Field(default=None, max_length=200_000)
    skip_live_mysql: bool = False


def _db_root(settings: Settings) -> Path:
    root = (Path(settings.workspaces_dir) / "_databases").resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _validate_slug(slug: str) -> str:
    clean = slug.strip().lower()
    if not _SLUG_RE.match(clean):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Invalid database slug. Use 2-81 lowercase letters, digits, hyphens, or underscores "
                "(e.g. 'car-dealership-db')."
            ),
        )
    return clean


def _project_dir(settings: Settings, slug: str) -> Path:
    clean = _validate_slug(slug)
    root = _db_root(settings)
    target = (root / clean).resolve()
    if target.parent != root:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid slug path.")
    return target


def _build_full_prompt(
    prompt: str,
    config: DatabaseStudioConfig,
    answers: dict[str, str],
) -> str:
    parts = [prompt.strip(), "", format_db_config_brief(config)]
    if answers:
        ans_lines = [f"- {k}: {v}" for k, v in answers.items() if v and v.strip()]
        if ans_lines:
            parts.extend(["", "## Clarified Answers", *ans_lines])
    return "\n".join(parts)


@router.get("/registry")
async def get_db_registry() -> dict[str, Any]:
    """Return the canonical Database Studio engines & 8-preset registry."""
    return load_db_registry()


@router.post("/analyze", response_model=DbAnalyzeResponse)
async def analyze_database_request(
    payload: DbAnalyzeRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> DbAnalyzeResponse:
    """Pre-flight DBA requirement analysis & clarifying questions."""
    detected_preset, detected_conf = detect_db_domain_from_prompt(payload.prompt)
    cfg = payload.config
    if cfg.domain_preset == "custom" and "domain_preset" not in cfg.locked_fields and detected_preset != "custom":
        cfg = cfg.model_copy(update={"domain_preset": detected_preset})

    full_prompt = _build_full_prompt(payload.prompt, cfg, payload.answers)
    prior: dict[str, str] = {}
    if payload.existing_schema and payload.existing_schema.strip():
        prior["existing_schema"] = payload.existing_schema

    ctx = AgentContext(
        run_id="db-preflight",
        task_id="db-analyze",
        project_name=payload.project_slug,
        prompt=full_prompt,
        task_title="Analyze database specification and propose entities",
        prior_artifacts=prior,
    )
    res = await DatabaseAnalystAgent(llm).run(ctx)
    data = dict(res.raw_output)
    data["detected_preset"] = detected_preset
    data["detected_confidence"] = detected_conf
    return DbAnalyzeResponse.model_validate(data)


@router.post("/generate", response_model=DbProjectDetail, status_code=status.HTTP_201_CREATED)
async def generate_database_project(
    payload: DbGenerateRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DbProjectDetail:
    """Generate a database bundle, verify on real MySQL/SQLite with auto-repair, and persist."""
    slug = _validate_slug(payload.project_slug)
    cfg = payload.config
    if cfg.mode == "audit_upgrade" and not (payload.existing_schema and payload.existing_schema.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="existing_schema is required when mode is 'audit_upgrade'.",
        )

    full_prompt = _build_full_prompt(payload.prompt, cfg, payload.answers)
    prior: dict[str, str] = {}
    if payload.existing_schema and payload.existing_schema.strip():
        prior["existing_schema"] = payload.existing_schema

    architect = DatabaseArchitectAgent(llm)
    parsed: DbArchitectOutput | None = None
    verification = None
    repair_attempts = 0

    for attempt in range(_MAX_REPAIR_ATTEMPTS + 1):
        ctx = AgentContext(
            run_id=f"db-{slug}",
            task_id=f"architect-{attempt}",
            project_name=slug,
            prompt=full_prompt,
            task_title=(
                "Audit and upgrade existing database schema"
                if cfg.mode == "audit_upgrade"
                else "Design and generate production database bundle"
            ),
            prior_artifacts=dict(prior),
        )
        res = await architect.run(ctx)
        parsed = DbArchitectOutput.model_validate(res.raw_output)

        # Ensure erd.mmd is included in files list
        files = list(parsed.files)
        if parsed.erd_mermaid.strip() and not any(
            f.path.replace("\\", "/").lstrip("/") == "erd.mmd" for f in files
        ):
            files.append(DbGeneratedFile(path="erd.mmd", content=parsed.erd_mermaid))
        parsed = parsed.model_copy(update={"files": files})

        # Verify SQL execution (only for 'new' mode; audit_upgrade emits ALTER migrations)
        if cfg.mode == "new":
            verification = await asyncio.to_thread(
                verify_database_bundle,
                cfg.engine,
                parsed.files,
                settings=settings,
                allow_live_mysql=not payload.skip_live_mysql,
            )
            verification.repair_attempts = repair_attempts
            if verification.passed or attempt == _MAX_REPAIR_ATTEMPTS:
                break
            repair_attempts += 1
            prior["verification_error"] = "\n".join(verification.errors + verification.warnings)
            # Pass failing SQL/JS files back so the architect can inspect and fix exact lines
            failed_blocks = []
            for f in parsed.files:
                norm_p = f.path.replace("\\", "/").lstrip("/")
                if norm_p.endswith((".sql", ".js")):
                    failed_blocks.append(f"### `{norm_p}`\n```\n{f.content[:20_000]}\n```")
            if failed_blocks:
                prior["previous_failed_sql"] = "\n\n".join(failed_blocks)
        else:
            break

    assert parsed is not None
    contract = build_db_contract(slug, cfg, parsed, verification=verification)
    now = datetime.now(UTC)

    detail = DbProjectDetail(
        slug=slug,
        engine=cfg.engine,
        mode=cfg.mode,
        domain_preset=cfg.domain_preset,
        table_count=len(contract.tables),
        verified=bool(verification.passed) if verification is not None else False,
        created_at=now,
        summary=parsed.summary,
        prompt=payload.prompt,
        config=cfg,
        contract=contract,
        verification=verification,
        audit_issues=parsed.audit_issues,
        files=parsed.files,
    )

    # Persist all files + db_contract.json + _meta.json
    proj_dir = _project_dir(settings, slug)
    if proj_dir.exists():
        shutil.rmtree(proj_dir)
    proj_dir.mkdir(parents=True, exist_ok=True)

    proj_dir_resolved = proj_dir.resolve()
    for f in parsed.files:
        rel = f.path.replace("\\", "/").lstrip("/")
        if ".." in Path(rel).parts:
            continue
        dest = (proj_dir_resolved / rel).resolve()
        if not dest.is_relative_to(proj_dir_resolved):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f.content, encoding="utf-8")

    (proj_dir / "db_contract.json").write_text(
        contract.model_dump_json(indent=2), encoding="utf-8"
    )
    (proj_dir / "_meta.json").write_text(
        detail.model_dump_json(indent=2), encoding="utf-8"
    )

    return detail


@router.get("", response_model=list[DbProjectSummary])
async def list_database_projects(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[DbProjectSummary]:
    """List all saved Database Studio projects (newest first)."""
    root = _db_root(settings)
    items: list[DbProjectSummary] = []
    for child in root.iterdir():
        if not child.is_dir():
            continue
        meta_path = child / "_meta.json"
        if not meta_path.is_file():
            continue
        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
            items.append(DbProjectSummary.model_validate(data))
        except Exception:
            continue
    items.sort(key=lambda x: x.created_at, reverse=True)
    return items


@router.get("/{slug}", response_model=DbProjectDetail)
async def get_database_project(
    slug: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> DbProjectDetail:
    """Return full details, contract, verification report, and files for one DB project."""
    proj_dir = _project_dir(settings, slug)
    meta_path = proj_dir / "_meta.json"
    if not meta_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database project not found.")
    return DbProjectDetail.model_validate_json(meta_path.read_text(encoding="utf-8"))


@router.get("/{slug}/download")
async def download_database_project(
    slug: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Download all files in the Database Studio project as a .zip archive."""
    proj_dir = _project_dir(settings, slug)
    if not proj_dir.is_dir():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database project not found.")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(proj_dir.rglob("*")):
            if fp.is_file() and fp.name != "_meta.json":
                zf.write(fp, arcname=fp.relative_to(proj_dir).as_posix())
    buf.seek(0)
    return Response(
        content=buf.read(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{slug}.zip"'},
    )


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_database_project(
    slug: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Delete a saved Database Studio project."""
    proj_dir = _project_dir(settings, slug)
    if not proj_dir.is_dir():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Database project not found.")
    shutil.rmtree(proj_dir)
