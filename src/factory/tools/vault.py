"""Universal Code & Asset Vault v2: structured metadata index, stack-aware scoring, and zero-token injection.

Provides:
- Querying and filtering vault entries from DB using lightweight metadata ONLY (never raw code).
- Stack-aware scored selection preventing cross-stack pollution (e.g. PHP packs never enter Python apps).
- Direct filesystem injection into target workspaces before agents execute (0 LLM tokens).
- Generating a concise ``docs/vault_manifest.md`` with ``tokens_used`` and ``adaptable_slots`` for Builder Agents.
- Auto-seeding factory builtin packs on initial startup.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Sequence
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import VaultEntry
from factory.schemas.vault import VaultInjectionSummary, VaultMetadata
from factory.tools.vault_builtins import BUILTIN_VAULT_PACKS

logger = logging.getLogger(__name__)

_STACK_PATTERNS: dict[str, re.Pattern[str]] = {
    "php": re.compile(r"\b(php|laravel|symfony|wordpress|composer)\b", re.IGNORECASE),
    "python": re.compile(r"\b(python|fastapi|django|flask|sqlalchemy|pytest|pydantic|sqlite)\b", re.IGNORECASE),
    "node": re.compile(r"\b(node\.?js|express|nestjs|fastify|typescript|npm|pnpm)\b", re.IGNORECASE),
    "react": re.compile(r"\b(react|next\.?js|nextjs|vite|vue|svelte|tailwind)\b", re.IGNORECASE),
    "java": re.compile(r"\b(java|spring\s*boot|maven|gradle|kotlin)\b", re.IGNORECASE),
    "mobile": re.compile(r"\b(android|jetpack\s*compose|react\s*native|expo|flutter|swiftui|ios)\b", re.IGNORECASE),
    "web": re.compile(
        r"\b(web|website|site|app|ui|frontend|html|html5|css|css3|page|landing|portfolio|"
        r"dashboard|portal|shop|store|note|notes|task|todo|gallery|blog|menu|navbar)\b",
        re.IGNORECASE,
    ),
}

_BACKEND_ONLY_STACKS = {"php", "python", "node", "java"}
_WEB_UI_STACKS = {"html5", "css3", "css", "vanilla-js", "javascript", "svg"}
_GENERIC_TAGS = {"accessibility", "accessible", "responsive", "static-page", "static", "ui", "frontend", "web"}

_STATIC_WEBSITE_POSITIVE_RE = re.compile(
    r"\b(static\s+(?:web)?site|landing\s+page|brochure\s+site|portfolio\s+(?:web)?site|"
    r"marketing\s+(?:web)?site|company\s+website|business\s+website|personal\s+website|"
    r"simple\s+(?:web)?site|restaurant\s+website|clinic\s+website|salon\s+website|"
    r"agency\s+website|html5?\s*(?:/|and|\+)?\s*css3?|vanilla\s+js|website)\b",
    re.IGNORECASE,
)

_HARD_BACKEND_FRAMEWORK_RE = re.compile(
    r"\b(fastapi|django|flask|express|nestjs|node\.?js|php|laravel|symfony|wordpress|"
    r"ruby|rails|golang|rust|spring\s*boot|postgres(?:ql)?|mysql|mariadb|mongodb|sqlite|"
    r"redis|supabase|firebase|sql\b|orm\b|rest\s*api|graphql|microservice|"
    r"authentication|login|sign\s*up|signup|register|jwt|oauth|rbac|user\s+accounts?|"
    r"admin\s+panel|crud\b|e-?commerce|checkout|stripe|shopping\s+cart|saas|"
    r"full-?stack|next\.?js|nextjs|react|vue|svelte|angular|"
    r"android|ios|flutter|react\s+native|mobile\s+app|kubernetes)\b",
    re.IGNORECASE,
)

_DYNAMIC_APP_NEGATIVE_RE = re.compile(
    r"\b(web\s*app(?:lication)?)\b",
    re.IGNORECASE,
)

_NEGATED_DYNAMIC_RE = re.compile(
    r"\b(?:no|none|zero|without)\s+(?:(?:login|auth(?:entication)?|backend|server|database|db|sql|user\s+accounts?)(?:\s*(?:,\s*(?:and|or)|,|/|and|or)\s*)?)+"
    r"|\b(?:backend|database|auth(?:\s+mode)?)\s*:\s*(?:none|no\s+login)\b",
    re.IGNORECASE,
)

_EXPLICIT_STATIC_OVERRIDE_RE = re.compile(
    r"\b(static\s+(?:web)?site|static\s+client-?side|no\s+backend|no\s+server\s+database|zero\s+backend|backend:\s*none)\b",
    re.IGNORECASE,
)


def is_static_website_prompt(prompt: str) -> bool:
    """Conservatively detect pure static HTML/CSS/JS websites (0 LLM tokens).

    Returns True when the prompt targets a static/brochure/marketing/portfolio
    website AND contains zero non-negated backend, database, auth, SPA, or mobile signals.
    Explicit static declarations ('Backend: none', 'Static Website') take precedence over
    incidental mentions like 'Azure Static Web Apps' or 'static web application'.
    """
    text = (prompt or "").strip()
    if not text:
        return False
    cleaned = _NEGATED_DYNAMIC_RE.sub(" ", text)
    if _HARD_BACKEND_FRAMEWORK_RE.search(cleaned):
        return False
    if _EXPLICIT_STATIC_OVERRIDE_RE.search(text):
        return True
    if _DYNAMIC_APP_NEGATIVE_RE.search(cleaned):
        return False
    return bool(_STATIC_WEBSITE_POSITIVE_RE.search(cleaned))


def parse_entry_metadata(entry: VaultEntry) -> VaultMetadata:
    """Safely parse ``entry.metadata_json`` into a typed ``VaultMetadata`` object."""
    raw = getattr(entry, "metadata_json", None)
    if isinstance(raw, dict):
        try:
            return VaultMetadata.model_validate(raw)
        except Exception:
            pass
    return VaultMetadata()


def infer_prompt_stacks(prompt: str) -> set[str]:
    """Deterministically infer target stacks from the user prompt (0 LLM tokens)."""
    detected: set[str] = set()
    for stack_name, pattern in _STACK_PATTERNS.items():
        if pattern.search(prompt):
            detected.add(stack_name)
    return detected


def _is_stack_compatible(
    entry: VaultEntry,
    meta: VaultMetadata,
    prompt_stacks: set[str],
) -> bool:
    """Hard compatibility filter preventing wrong-stack code from polluting a workspace."""
    # 1. Explicit exclusions
    if meta.exclude_stacks:
        excluded = {s.lower() for s in meta.exclude_stacks}
        if excluded & prompt_stacks:
            return False

    entry_lang = (entry.language or "").lower()
    entry_stacks = {s.lower() for s in meta.stack}

    # 2. PHP packs: ONLY inject when PHP is explicitly requested
    if entry_lang == "php" or "php" in entry_stacks:
        return "php" in prompt_stacks

    # 3. Python/FastAPI packs: skip if prompt targets a different backend stack without Python
    if entry_lang == "python" or ({"python", "fastapi"} & entry_stacks):
        other_backends = (prompt_stacks & _BACKEND_ONLY_STACKS) - {"python"}
        if other_backends and "python" not in prompt_stacks:
            return False

    # 4. Pure mobile app with no web portal: skip web-only CSS/SVG packs
    if "mobile" in prompt_stacks and "web" not in prompt_stacks:
        if meta.tier in ("static", "frontend") or (entry_stacks and entry_stacks <= _WEB_UI_STACKS):
            return False

    return True


def _score_entry(
    entry: VaultEntry,
    meta: VaultMetadata,
    p_lower: str,
    prompt_stacks: set[str],
) -> int:
    """Score relevance using ONLY lightweight metadata (slug, tags, stack, tier, slots, description)."""
    score = 0

    # Builtin universal web assets get baseline relevance on web prompts
    is_static_site = is_static_website_prompt(p_lower)
    if meta.tier == "fullstack" and (
        is_static_site
        or (
            "static" in p_lower
            and not any(
                k in p_lower
                for k in ("full-stack", "fullstack", "fastapi", "php", "mysql", "postgres", "sqlite", "backend", "api", "crud")
            )
        )
    ):
        return 0
    if "web" in prompt_stacks:
        if entry.slug == "master-universal-design-system":
            score += 50
        elif entry.slug == "modern-css-design-system":
            # Legacy fallback only; superseded by master-universal-design-system
            score += 5
        elif entry.slug == "universal-svg-media-pack":
            score += 35
        elif entry.slug == "ui-static-header-footer" and is_static_site:
            score += 42
        elif entry.slug == "ui-theme-switcher" and is_static_site:
            score += 36
        elif entry.slug == "vanilla-api-toast-suite" and (
            any(k in p_lower for k in ("vanilla", "javascript", "frontend", "ui", "api", "html5", "dashboard", "toast"))
            and "react" not in prompt_stacks
            and not is_static_site
        ):
            score += 35
        elif entry.slug == "js-api-client" and not is_static_site and any(
            k in p_lower
            for k in (
                "full-stack",
                "fullstack",
                "api",
                "backend",
                "database",
                "mysql",
                "postgres",
                "sqlite",
                "fastapi",
                "php",
                "crud",
                "admin",
                "auth",
            )
        ):
            score += 46
        elif entry.slug == "ui-auth-portal" and not is_static_site and any(
            k in p_lower for k in ("auth", "login", "register", "rbac", "account", "session", "full-stack", "fullstack")
        ):
            score += 44
        elif entry.slug == "ui-admin-dashboard" and not is_static_site and any(
            k in p_lower for k in ("admin", "dashboard", "crud", "manage", "portal", "backoffice", "erp", "full-stack")
        ):
            score += 44

    # Intent-aware static page & component blueprint scoring so requested pages
    # always get their dedicated Vault pack instead of unrelated restaurant/SaaS packs.
    if is_static_site:
        if entry.slug == "page-about-team" and any(
            k in p_lower for k in ("about.html", "about ", "about &", "team", "story", "culture", "heritage", "chefs", "leadership")
        ):
            score += 34
        elif entry.slug == "page-contact-hub" and any(
            k in p_lower for k in ("contact.html", "contact", "inquir", "reservation", "booking", "reach us", "get in touch")
        ):
            score += 36
        elif entry.slug == "page-legal-docs" and any(
            k in p_lower for k in ("legal.html", "legal", "privacy", "terms", "disclaimer", "gdpr")
        ):
            score += 32
        elif entry.slug == "page-status-fallback" and any(
            k in p_lower for k in ("404.html", "404", "not found", "error page", "fallback")
        ):
            score += 30
        elif entry.slug == "ui-bento-hero-pack" and any(
            k in p_lower for k in ("hero", "bento", "index.html", "landing", "home", "showcase", "highlight")
        ):
            score += 30
        elif entry.slug == "ui-filterable-grid" and any(
            k in p_lower for k in ("filter", "filterable", "destination", "showcase", "portfolio", "catalog", "directory", "experiences")
        ):
            score += 32
        elif entry.slug == "ui-lightbox-carousel" and any(
            k in p_lower for k in ("gallery", "lightbox", "carousel", "photo", "photos", "imagery")
        ):
            score += 30
        elif entry.slug == "ui-faq-accordion" and any(
            k in p_lower for k in ("faq", "accordion", "questions")
        ):
            score += 28
        elif entry.slug == "ui-cookie-consent" and any(
            k in p_lower for k in ("cookie", "gdpr", "consent", "privacy")
        ):
            score += 28
        elif entry.slug == "ui-validated-contact-form" and any(
            k in p_lower for k in ("contact", "inquir", "form", "reservation", "message")
        ):
            score += 28
        elif entry.slug == "ui-location-hours" and any(
            k in p_lower for k in ("hours", "opening", "location", "map", "directions", "find us", "visit us")
        ):
            score += 34
        elif entry.slug == "ui-service-menu-list":
            # Only boost for actual restaurant/cafe/salon/spa/food menu domains,
            # NOT generic "navigation menu" or "travel" sites.
            if any(
                k in p_lower
                for k in ("restaurant", "bistro", "cafe", "bakery", "izakaya", "bar ", "salon", "spa", "dishes", "starters", "cocktails", "food menu", "service menu")
            ):
                score += 30
            else:
                score -= 25
        elif entry.slug == "ui-comparison-table":
            # Only boost for SaaS/pricing/plan comparison requests
            if any(
                k in p_lower
                for k in ("comparison", "compare", "pricing", "plans", "tiers", "subscription", "matrix")
            ):
                score += 28
            else:
                score -= 20

    if entry.slug == "fastapi-async-base-repository":
        if any(k in p_lower for k in ("fastapi", "python", "sqlalchemy", "sqlite", "sqlite3")):
            score += 45

    if entry.slug == "glowing-hamburger-navbar":
        if "php" in prompt_stacks and any(
            k in p_lower for k in ("hamburger", "navbar", "nav", "menu", "drawer", "sidebar", "navigation")
        ):
            score += 50

    # Stack matches
    for s in meta.stack:
        s_low = s.lower()
        if s_low in prompt_stacks or (len(s_low) >= 3 and re.search(rf"\b{re.escape(s_low)}\b", p_lower)):
            score += 12

    # Tag matches (word-boundary for short tags to avoid false substrings; skip generic tags)
    for tag in entry.tags or []:
        t_low = tag.strip().lower()
        if not t_low or t_low in _GENERIC_TAGS:
            continue
        if len(t_low) <= 3:
            if re.search(rf"\b{re.escape(t_low)}\b", p_lower):
                score += 10
        elif t_low in p_lower:
            score += 10

    # Adaptable slot keyword matches
    for slot in meta.adaptable_slots:
        words = [w for w in re.split(r"[_\-\s]+", slot.lower()) if len(w) >= 4]
        if any(w in p_lower for w in words):
            score += 6

    return score


_SVG_BLOCK_RE = re.compile(r"<svg\b[^>]*>.*?</svg>", re.DOTALL | re.IGNORECASE)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_WHITESPACE_RUN_RE = re.compile(r"[ \t]+")
_LONG_TEXT_RE = re.compile(r">([^<]{55,})<")
_MULTILINE_TAG_RE = re.compile(r"<([a-zA-Z0-9-]+)([^>]*\n[^>]*)>")


def _extract_html_skeleton(files: dict[str, str], *, max_chars: int = 3800) -> str:
    """Build a compact, COMPLETE structural HTML skeleton from Vault partials/pages.

    Preserves all wrapper tags, prefixed CSS classes, and ``data-*`` attributes
    from top to bottom (e.g. ``shf-header-inner``, ``data-bh-span="2x2"``,
    ``data-cc-accept-all``, ``data-sm-item``, ``data-lh-day``, ``.pch-channel-body``)
    while stripping bulky SVG paths, collapsing multiline tags, and shortening prose
    so Builder Agents never guess wrong class names or button attributes.
    """
    snippets: list[str] = []
    for path, content in sorted(files.items()):
        if not path.lower().endswith(".html"):
            continue
        compact = _HTML_COMMENT_RE.sub("", content)
        # Keep real compact inline SVG icons (Sun, Moon, Printer, Bento icons) intact so
        # builders never emit blank icon boxes or file://-blocked external <use> sprites.
        compact = _SVG_BLOCK_RE.sub(
            lambda m: (
                m.group(0)
                if len(m.group(0)) <= 650
                else '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 '
                '5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
            ),
            compact,
        )
        # Collapse multi-line opening tags into single compact lines
        compact = _MULTILINE_TAG_RE.sub(
            lambda m: f"<{m.group(1)}{re.sub(r'\s+', ' ', m.group(2)).rstrip()}>",
            compact,
        )
        # Shorten long prose text inside tags while keeping all tag attributes intact
        compact = _LONG_TEXT_RE.sub(
            lambda m: f">{_WHITESPACE_RUN_RE.sub(' ', m.group(1)).strip()[:40]}...<",
            compact,
        )
        lines = [
            _WHITESPACE_RUN_RE.sub(" ", ln).strip()
            for ln in compact.splitlines()
            if ln.strip()
        ]
        joined = "\n".join(lines)
        if len(joined) > max_chars:
            # Keep both the top structure (75%) AND the bottom action/button section (25%)
            head_len = int(max_chars * 0.75)
            tail_len = max_chars - head_len
            head = joined[:head_len].rsplit("\n", 1)[0]
            tail = joined[-tail_len:].split("\n", 1)[-1]
            joined = f"{head}\n<!-- ... -->\n{tail}"
        snippets.append(f"<!-- {path} -->\n{joined}")
    return "\n".join(snippets)


def render_vault_manifest(
    entries: Sequence[VaultEntry],
    injected_files: Sequence[str],
) -> str:
    """Render a compact, slot-guided ``docs/vault_manifest.md`` for Builder Agents."""
    if not entries:
        return ""

    lines = [
        "# Pre-Built Vault Assets & Adaptable Slots",
        "",
        "The following battle-tested files were **already injected** into your workspace at 0 LLM tokens.",
        "**Rules for Builder Agents:**",
        "- **Reuse** these files directly (import/link them with classic `<script src='...' defer></script>` — NEVER `type='module'` on static sites); do NOT rewrite or duplicate them from scratch.",
        "- **Match** the exact CSS classes and `data-*` attributes from the injected partials/pages so pre-built CSS & JS controllers bind automatically.",
        "- **Relative Links Only:** Convert any leading-slash links from Vault partials (e.g. `href=\"/about.html\"`, `href=\"/\"`, `src=\"/assets/...\"`) into relative paths (`href=\"about.html\"`, `href=\"index.html\"`, `src=\"assets/...\"`) so every page works via both `file://` and Live Preview.",
        "- **Preserve** the listed `tokens_used` CSS variables so the active Theme Preset stays consistent.",
        "- **Adapt** ONLY the listed `adaptable_slots` to match this specific project's domain, brand, and routes.",
        "",
    ]

    injected_set = set(injected_files)
    for entry in entries:
        meta = parse_entry_metadata(entry)
        entry_files = sorted((entry.files or {}).keys())
        present_files = [f for f in entry_files if f in injected_set] or entry_files
        html_skeleton = _extract_html_skeleton(entry.files or {})

        lines.append(f"## [{entry.slug}] {entry.name}")
        lines.append(f"- **Tier / Stack:** `{meta.tier}` | `{', '.join(meta.stack) or entry.language}`")
        lines.append(f"- **Injected Files:** {', '.join(f'`{f}`' for f in present_files)}")
        if meta.dependencies:
            lines.append(f"- **Dependencies:** {', '.join(f'`{d}`' for d in meta.dependencies)}")
        if meta.tokens_used:
            lines.append(f"- **Tokens Used:** {', '.join(f'`{t}`' for t in meta.tokens_used)}")
        if meta.adaptable_slots:
            lines.append(f"- **Adaptable Slots:** {', '.join(f'`{s}`' for s in meta.adaptable_slots)}")
        if html_skeleton:
            lines.append("- **Required HTML Structure (copy exact classes & `data-*` attributes):**")
            lines.append("```html")
            lines.append(html_skeleton)
            lines.append("```")
        elif entry.interface_contract:
            lines.append("")
            lines.append("```text")
            lines.append(entry.interface_contract.strip())
            lines.append("```")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


async def seed_builtin_vault_packs(session: AsyncSession) -> int:
    """Ensure standard builtin vault packs exist in the database with v2 metadata."""
    seeded = 0
    for pack in BUILTIN_VAULT_PACKS:
        stmt = select(VaultEntry).where(VaultEntry.slug == pack["slug"])
        existing = (await session.execute(stmt)).scalar_one_or_none()
        meta_dict = pack.get("metadata") or {}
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
                metadata_json=meta_dict,
                is_builtin=True,
                is_active=True,
            )
            session.add(entry)
            seeded += 1
        else:
            existing.name = pack["name"]
            existing.description = pack["description"]
            existing.interface_contract = pack["interface_contract"]
            existing.files = pack["files"]
            existing.tags = pack.get("tags") or []
            existing.metadata_json = meta_dict
            session.add(existing)
    await session.commit()
    if seeded > 0:
        logger.info("Seeded %d new builtin vault packs into factory database.", seeded)
    return seeded


class VaultTool:
    """Engine for inspecting, scoring, and injecting vault code assets into workspaces."""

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
        *,
        max_packs: int | None = None,
        pinned_slugs: Sequence[str] | None = None,
    ) -> Sequence[VaultEntry]:
        """Match active vault packs using stack-aware scored metadata filtering (0 LLM tokens).

        When ``pinned_slugs`` is provided (e.g. from Project Studio), returns the matching
        active entries in the exact pinned order without heuristic scoring.
        """
        all_active = await self.list_active_entries()
        if pinned_slugs:
            by_slug = {entry.slug: entry for entry in all_active}
            pinned = [by_slug[slug] for slug in pinned_slugs if slug in by_slug]
            if pinned:
                return pinned
        p_lower = prompt.lower()
        prompt_stacks = infer_prompt_stacks(prompt)
        effective_max = max_packs if max_packs is not None else (
            14 if is_static_website_prompt(prompt) else 10
        )

        scored: list[tuple[int, int, VaultEntry]] = []
        for entry in all_active:
            meta = parse_entry_metadata(entry)
            if not _is_stack_compatible(entry, meta, prompt_stacks):
                continue
            score = _score_entry(entry, meta, p_lower, prompt_stacks)
            if score > 0:
                scored.append((score, meta.priority, entry))

        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)

        # Deduplicate legacy modern-css-design-system when master-universal-design-system is present
        has_master = any(e.slug == "master-universal-design-system" for _, _, e in scored)
        selected: list[VaultEntry] = []
        for _, _, entry in scored:
            if has_master and entry.slug == "modern-css-design-system":
                continue
            selected.append(entry)
            if len(selected) >= effective_max:
                break
        return selected

    def inject_entries_into_workspace(
        self,
        workspace_root: Path,
        entries: Sequence[VaultEntry],
    ) -> VaultInjectionSummary:
        """Copy vault files directly into workspace with zero LLM generation and render manifest."""
        injected_files: list[str] = []
        injected_entries: list[str] = []
        prompt_contracts: list[str] = []
        total_injected_chars = 0

        from factory.tools.workspace import WorkspaceTool

        ws = WorkspaceTool(workspace_root)
        for entry in entries:
            injected_entries.append(entry.name)
            if entry.interface_contract:
                prompt_contracts.append(
                    f"### [Pre-built Asset: {entry.name}]\n{entry.interface_contract}"
                )

            files = entry.files or {}
            for rel_path, content in files.items():
                clean_rel = rel_path.replace("\\", "/").lstrip("/")
                if not ws.exists(clean_rel):
                    ws.write_text(clean_rel, content)
                    injected_files.append(clean_rel)
                    total_injected_chars += len(content)

        tokens_saved = int(total_injected_chars / 3.8)
        manifest_md = render_vault_manifest(entries, injected_files)

        return VaultInjectionSummary(
            injected_count=len(injected_files),
            injected_files=injected_files,
            injected_entries=injected_entries,
            tokens_saved_estimate=tokens_saved,
            prompt_contracts=prompt_contracts,
            manifest_markdown=manifest_md,
        )
