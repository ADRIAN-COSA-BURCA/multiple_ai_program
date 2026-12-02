"""FastAPI router for the Universal Code & Asset Vault."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.api.deps import get_current_user, require_admin
from factory.config import Settings, get_settings
from factory.db.models import Run, VaultEntry
from factory.db.session import get_session
from factory.schemas.vault import (
    VaultBlueprintIngestRequest,
    VaultEntryCreate,
    VaultEntryRead,
    VaultEntrySummary,
    VaultEntryUpdate,
    VaultIngestFromRunRequest,
)
from factory.tools.themes import ThemePresetInfo, list_theme_presets
from factory.tools.vault import parse_entry_metadata, seed_builtin_vault_packs
from factory.tools.vault_parser import parse_blueprint_markdown
from factory.tools.workspace import resolve_run_workspace_path

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/vault", tags=["vault"], dependencies=[Depends(get_current_user)])

_CODE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".php", ".html", ".css", ".sql", ".sh",
    ".json", ".yaml", ".yml", ".md", ".env.example", ".dockerignore", "dockerfile",
}


def _calc_stats(files: dict[str, str]) -> tuple[int, int]:
    count = len(files)
    total_bytes = sum(len(c.encode("utf-8")) for c in files.values())
    return count, total_bytes


def _entry_to_read(entry: VaultEntry) -> VaultEntryRead:
    files = entry.files or {}
    count, total_bytes = _calc_stats(files)
    return VaultEntryRead(
        id=entry.id,
        name=entry.name,
        slug=entry.slug,
        category=entry.category,
        language=entry.language,
        tags=entry.tags or [],
        description=entry.description,
        interface_contract=entry.interface_contract,
        files=files,
        metadata=parse_entry_metadata(entry),
        is_builtin=entry.is_builtin,
        is_active=entry.is_active,
        file_count=count,
        total_bytes=total_bytes,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


@router.get("", response_model=list[VaultEntrySummary])
async def list_vault_entries(
    session: Annotated[AsyncSession, Depends(get_session)],
    category: str | None = Query(default=None),
    language: str | None = Query(default=None),
    active_only: bool = Query(default=False),
) -> list[VaultEntrySummary]:
    """List all assets stored in the Vault with summary metrics."""
    # Ensure builtin packs exist
    await seed_builtin_vault_packs(session)

    stmt = select(VaultEntry)
    if active_only:
        stmt = stmt.where(VaultEntry.is_active == True)  # noqa: E712
    if category:
        stmt = stmt.where(VaultEntry.category == category)
    if language:
        stmt = stmt.where(VaultEntry.language == language)
    stmt = stmt.order_by(VaultEntry.is_builtin.desc(), VaultEntry.name.asc())

    result = await session.execute(stmt)
    entries = result.scalars().all()

    summaries: list[VaultEntrySummary] = []
    for e in entries:
        files = e.files or {}
        count, total_bytes = _calc_stats(files)
        summaries.append(
            VaultEntrySummary(
                id=e.id,
                name=e.name,
                slug=e.slug,
                category=e.category,
                language=e.language,
                tags=e.tags or [],
                description=e.description,
                metadata=parse_entry_metadata(e),
                is_builtin=e.is_builtin,
                is_active=e.is_active,
                file_count=count,
                total_bytes=total_bytes,
                created_at=e.created_at,
                updated_at=e.updated_at,
            )
        )
    return summaries


@router.post(
    "",
    response_model=VaultEntryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_vault_entry(
    payload: VaultEntryCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VaultEntryRead:
    """Add a new reusable code module or component to the Vault."""
    stmt = select(VaultEntry).where(VaultEntry.slug == payload.slug)
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A vault item with slug '{payload.slug}' already exists.",
        )

    entry = VaultEntry(
        id=str(uuid4()),
        name=payload.name,
        slug=payload.slug,
        category=payload.category,
        language=payload.language,
        tags=payload.tags,
        description=payload.description,
        interface_contract=payload.interface_contract,
        files=payload.files,
        metadata_json=payload.metadata.model_dump(),
        is_builtin=False,
        is_active=payload.is_active,
    )
    session.add(entry)
    await session.commit()
    await session.refresh(entry)
    return _entry_to_read(entry)


@router.get("/themes", response_model=list[ThemePresetInfo])
async def get_theme_presets() -> list[ThemePresetInfo]:
    """Return all curated WCAG 2.1 AA theme presets with color swatches for the UI picker."""
    return list_theme_presets()


@router.get("/{entry_id}", response_model=VaultEntryRead)
async def get_vault_entry(
    entry_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VaultEntryRead:
    """Retrieve full details and source code files for a vault item."""
    entry = await session.get(VaultEntry, entry_id)
    if entry is None:
        stmt = select(VaultEntry).where(VaultEntry.slug == entry_id)
        entry = (await session.execute(stmt)).scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault item not found")
    return _entry_to_read(entry)


@router.patch(
    "/{entry_id}",
    response_model=VaultEntryRead,
    dependencies=[Depends(require_admin)],
)
async def update_vault_entry(
    entry_id: str,
    payload: VaultEntryUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VaultEntryRead:
    """Update metadata, files, or toggle active status for a vault item."""
    entry = await session.get(VaultEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault item not found")

    if payload.name is not None:
        entry.name = payload.name
    if payload.description is not None:
        entry.description = payload.description
    if payload.interface_contract is not None:
        entry.interface_contract = payload.interface_contract
    if payload.files is not None:
        entry.files = payload.files
    if payload.tags is not None:
        entry.tags = payload.tags
    if payload.metadata is not None:
        entry.metadata_json = payload.metadata.model_dump()
    if payload.is_active is not None:
        entry.is_active = payload.is_active

    await session.commit()
    await session.refresh(entry)
    return _entry_to_read(entry)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_vault_entry(
    entry_id: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Delete a custom vault item (builtins are preserved or deactivated instead)."""
    entry = await session.get(VaultEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault item not found")
    if entry.is_builtin:
        # Prevent deleting builtin packs; deactivate instead
        entry.is_active = False
        await session.commit()
        return

    await session.delete(entry)
    await session.commit()


@router.post(
    "/ingest-from-run",
    response_model=VaultEntryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def ingest_from_run(
    payload: VaultIngestFromRunRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> VaultEntryRead:
    """Extract files from a completed run and package them into a reusable Vault asset."""
    run = await session.get(Run, payload.run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    ws_root = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run.id, target_dir=run.target_dir
    )
    if not ws_root.is_dir():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace directory not found")

    collected_files: dict[str, str] = {}
    for p in sorted(ws_root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ws_root).as_posix()
        if any(part in {".git", ".pytest_cache", "__pycache__", "node_modules", ".venv"} for part in rel.split("/")):
            continue
        if payload.include_paths and rel not in payload.include_paths:
            continue
        # Filter code/markup files
        suffix = p.suffix.lower()
        if suffix in _CODE_EXTS or p.name.lower() in _CODE_EXTS:
            try:
                collected_files[rel] = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

    if not collected_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No matching source files found to ingest into the Vault.",
        )

    create_payload = VaultEntryCreate(
        name=payload.name,
        slug=payload.slug,
        category=payload.category,
        language=payload.language,
        tags=payload.tags,
        description=payload.description,
        interface_contract=payload.interface_contract,
        files=collected_files,
        metadata=payload.metadata,
        is_active=True,
    )
    return await create_vault_entry(create_payload, session)


@router.post(
    "/ingest-blueprint",
    response_model=VaultEntryRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def ingest_blueprint_markdown(
    payload: VaultBlueprintIngestRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> VaultEntryRead:
    """Parse a Markdown blueprint with YAML frontmatter + fenced code blocks and store it in the Vault."""
    try:
        create_payload = parse_blueprint_markdown(payload.markdown)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    stmt = select(VaultEntry).where(VaultEntry.slug == create_payload.slug)
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        if not payload.overwrite:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A vault item with slug '{create_payload.slug}' already exists. Pass overwrite=true to replace it.",
            )
        existing.name = create_payload.name
        existing.category = create_payload.category
        existing.language = create_payload.language
        existing.tags = create_payload.tags
        existing.description = create_payload.description
        existing.interface_contract = create_payload.interface_contract
        existing.files = create_payload.files
        existing.metadata_json = create_payload.metadata.model_dump()
        existing.is_active = True
        await session.commit()
        await session.refresh(existing)
        return _entry_to_read(existing)

    return await create_vault_entry(create_payload, session)
