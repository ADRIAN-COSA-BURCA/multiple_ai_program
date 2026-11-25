"""Universal Code & Asset Vault tool for zero-token file injection and asset curation.

Provides:
- Querying and filtering vault entries from DB.
- Direct filesystem injection into target workspaces before agents execute.
- Extracting concise interface contracts for prompt augmentation.
- Auto-seeding factory builtin packs on initial startup.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Sequence
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import VaultEntry
from factory.schemas.vault import VaultInjectionSummary
from factory.tools.vault_builtins import BUILTIN_VAULT_PACKS

logger = logging.getLogger(__name__)


async def seed_builtin_vault_packs(session: AsyncSession) -> int:
    """Ensure standard builtin vault packs exist in the database."""
    seeded = 0
    for pack in BUILTIN_VAULT_PACKS:
        stmt = select(VaultEntry).where(VaultEntry.slug == pack["slug"])
        existing = (await session.execute(stmt)).scalar_one_or_none()
        if existing is None:
            entry = VaultEntry(
                id=str(uuid4()),
                name=pack["name"],
                slug=pack["slug"],
                category=pack["category"],
                language=pack["language"],
                tags=pack.get("tags") or [],
                description=pack["description"],
                interface_contract=pack["interface_contract"],
                files=pack["files"],
                is_builtin=True,
                is_active=True,
            )
            session.add(entry)
            seeded += 1
        else:
            # Update builtin definitions if content changed
            existing.name = pack["name"]
            existing.description = pack["description"]
            existing.interface_contract = pack["interface_contract"]
            existing.files = pack["files"]
            existing.tags = pack.get("tags") or []
            session.add(existing)
    await session.commit()
    if seeded > 0:
        logger.info("Seeded %d new builtin vault packs into factory database.", seeded)
    return seeded


class VaultTool:
    """Engine for inspecting and injecting vault code assets into workspaces."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_active_entries(
        self,
        *,
        category: str | None = None,
        language: str | None = None,
    ) -> Sequence[VaultEntry]:
        stmt = select(VaultEntry).where(VaultEntry.is_active == True)  # noqa: E712
        if category:
            stmt = stmt.where(VaultEntry.category == category)
        if language:
            stmt = stmt.where(VaultEntry.language == language)
        stmt = stmt.order_by(VaultEntry.name)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def select_relevant_entries(
        self,
        prompt: str,
        mode: str = "build_new",
    ) -> Sequence[VaultEntry]:
        """Match active vault packs relevant to the project prompt and tech stack."""
        all_active = await self.list_active_entries()
        p_lower = prompt.lower()
        matched: list[VaultEntry] = []

        for entry in all_active:
            # Full stack or web applications almost always benefit from responsive CSS + API utilities
            if entry.slug in ("master-universal-design-system", "modern-css-design-system"):
                if any(k in p_lower for k in ("web", "app", "ui", "front", "html", "css", "page", "dashboard", "note", "task", "site", "portal")):
                    matched.append(entry)
                    continue
            elif entry.slug == "vanilla-api-toast-suite":
                if any(k in p_lower for k in ("vanilla", "javascript", "frontend", "ui", "api", "html5")):
                    matched.append(entry)
                    continue
            elif entry.slug == "fastapi-async-base-repository":
                if any(k in p_lower for k in ("fastapi", "python", "sqlalchemy", "sqlite", "sqlite3")):
                    matched.append(entry)
                    continue
            elif entry.slug == "glowing-hamburger-navbar":
                if any(k in p_lower for k in ("hamburger", "navbar", "nav", "menu", "drawer", "sidebar", "navigation")):
                    matched.append(entry)
                    continue
            elif entry.slug == "universal-svg-media-pack":
                if any(
                    k in p_lower
                    for k in (
                        "web",
                        "site",
                        "app",
                        "ui",
                        "front",
                        "html",
                        "page",
                        "landing",
                        "portfolio",
                        "shop",
                        "store",
                        "dashboard",
                        "portal",
                        "media",
                        "photo",
                        "gallery",
                    )
                ):
                    matched.append(entry)
                    continue

            # Tag or keyword matching
            if entry.tags:
                if any(t.lower() in p_lower for t in entry.tags):
                    matched.append(entry)

        return matched

    def inject_entries_into_workspace(
        self,
        workspace_root: Path,
        entries: Sequence[VaultEntry],
    ) -> VaultInjectionSummary:
        """Copy vault files directly into workspace with zero LLM generation."""
        injected_files: list[str] = []
        injected_entries: list[str] = []
        prompt_contracts: list[str] = []
        total_injected_chars = 0

        for entry in entries:
            injected_entries.append(entry.name)
            if entry.interface_contract:
                prompt_contracts.append(f"### [Pre-built Asset: {entry.name}]\n{entry.interface_contract}")

            files = entry.files or {}
            for rel_path, content in files.items():
                dest = workspace_root / rel_path.replace("\\", "/").strip("/")
                dest.parent.mkdir(parents=True, exist_ok=True)
                # Only write if destination does not already exist
                if not dest.is_file():
                    dest.write_text(content, encoding="utf-8")
                    injected_files.append(rel_path)
                    total_injected_chars += len(content)

        # Estimate tokens saved (approx 3.8 chars per code token)
        tokens_saved = int(total_injected_chars / 3.8)

        return VaultInjectionSummary(
            injected_count=len(injected_files),
            injected_files=injected_files,
            injected_entries=injected_entries,
            tokens_saved_estimate=tokens_saved,
            prompt_contracts=prompt_contracts,
        )
