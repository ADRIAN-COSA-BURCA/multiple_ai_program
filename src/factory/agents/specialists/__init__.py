"""Dynamic Specialist Profile registry and routing helpers."""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import PurePosixPath
from typing import Literal

from factory.agents.specialists.profiles import (
    ALL_SPECIALISTS,
    DATABASE_SQL_SPECIALIST,
    DEVOPS_CLOUD_SPECIALIST,
    GENERAL_SPECIALIST,
    JAVA_BACKEND_SPECIALIST,
    MOBILE_SPECIALIST,
    NODE_TS_BACKEND_SPECIALIST,
    PHP_BACKEND_SPECIALIST,
    PYTHON_BACKEND_SPECIALIST,
    REACT_NEXTJS_SPECIALIST,
    WEB_UI_SPECIALIST,
    SpecialistDomain,
    SpecialistProfile,
)

__all__ = [
    "ALL_SPECIALISTS",
    "DATABASE_SQL_SPECIALIST",
    "DEVOPS_CLOUD_SPECIALIST",
    "GENERAL_SPECIALIST",
    "JAVA_BACKEND_SPECIALIST",
    "MOBILE_SPECIALIST",
    "NODE_TS_BACKEND_SPECIALIST",
    "PHP_BACKEND_SPECIALIST",
    "PYTHON_BACKEND_SPECIALIST",
    "REACT_NEXTJS_SPECIALIST",
    "WEB_UI_SPECIALIST",
    "SpecialistDomain",
    "SpecialistProfile",
    "format_specialist_prompt",
    "get_specialist_by_id",
    "get_specialist_for_language",
    "list_specialists",
    "select_specialists_for_context",
]

_BY_ID: dict[str, SpecialistProfile] = {p.id: p for p in ALL_SPECIALISTS}

_LANGUAGE_MAP: dict[str, SpecialistProfile] = {
    "python": PYTHON_BACKEND_SPECIALIST,
    "php": PHP_BACKEND_SPECIALIST,
    "java": JAVA_BACKEND_SPECIALIST,
    "html": WEB_UI_SPECIALIST,
    "css": WEB_UI_SPECIALIST,
    "scss": WEB_UI_SPECIALIST,
    "javascript": WEB_UI_SPECIALIST,
    "jsx": REACT_NEXTJS_SPECIALIST,
    "tsx": REACT_NEXTJS_SPECIALIST,
    "vue": REACT_NEXTJS_SPECIALIST,
    "svelte": REACT_NEXTJS_SPECIALIST,
    "typescript": NODE_TS_BACKEND_SPECIALIST,
    "kotlin": MOBILE_SPECIALIST,
    "dart": MOBILE_SPECIALIST,
    "swift": MOBILE_SPECIALIST,
    "sql": DATABASE_SQL_SPECIALIST,
    "dockerfile": DEVOPS_CLOUD_SPECIALIST,
    "shell": DEVOPS_CLOUD_SPECIALIST,
    "powershell": DEVOPS_CLOUD_SPECIALIST,
    "yaml": DEVOPS_CLOUD_SPECIALIST,
    "toml": DEVOPS_CLOUD_SPECIALIST,
    "json": DEVOPS_CLOUD_SPECIALIST,
}

_EXT_MAP: dict[str, SpecialistProfile] = {}
for _profile in ALL_SPECIALISTS:
    for _ext in _profile.extensions:
        _EXT_MAP.setdefault(_ext.lower(), _profile)

_REACT_HINTS_RE = re.compile(
    r"\b(react|next\.?js|useState|useEffect|jsx|tsx|vite|vue|svelte)\b",
    re.IGNORECASE,
)


def list_specialists() -> list[SpecialistProfile]:
    """Return all registered domain specialists."""
    return list(ALL_SPECIALISTS)


def get_specialist_by_id(specialist_id: str) -> SpecialistProfile:
    """Look up a specialist by ID, falling back to the generalist profile."""
    return _BY_ID.get(specialist_id.strip().lower(), GENERAL_SPECIALIST)


def get_specialist_for_language(
    language: str,
    *,
    code_hint: str = "",
    filename: str | None = None,
) -> SpecialistProfile:
    """Resolve the sharpest domain specialist for a single file or code snippet."""
    lang = (language or "").strip().lower()
    fname = (filename or "").strip().lower()

    # Disambiguate TypeScript/JavaScript between React/Frontend vs Node.js Backend
    if lang in {"typescript", "javascript"}:
        if fname.endswith((".tsx", ".jsx")) or _REACT_HINTS_RE.search(code_hint[:2000]):
            return REACT_NEXTJS_SPECIALIST
        if lang == "typescript":
            return NODE_TS_BACKEND_SPECIALIST
        if re.search(
            r"\b(express|fastify|require\(['\"]http|process\.env|module\.exports)\b",
            code_hint[:2000],
        ):
            return NODE_TS_BACKEND_SPECIALIST
        return WEB_UI_SPECIALIST

    if lang in _LANGUAGE_MAP:
        return _LANGUAGE_MAP[lang]

    if fname:
        p = PurePosixPath(fname.replace("\\", "/"))
        if p.name == "dockerfile" or p.name.startswith("dockerfile."):
            return DEVOPS_CLOUD_SPECIALIST
        if p.suffix in _EXT_MAP:
            return _EXT_MAP[p.suffix]

    return GENERAL_SPECIALIST


def _keyword_score(text_lower: str, profile: SpecialistProfile) -> int:
    score = 0
    for kw in profile.keywords:
        if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", text_lower):
            score += 2
    return score


def select_specialists_for_context(
    text: str,
    *,
    role_scope: Literal["backend", "frontend", "any"] = "any",
    file_paths: Iterable[str] | None = None,
    max_specialists: int = 2,
) -> list[SpecialistProfile]:
    """Select the top 1-N cohesive domain specialists for a project context and file list.

    * ``role_scope="backend"`` prioritizes backend, mobile, database, and devops experts.
    * ``role_scope="frontend"`` prioritizes React/Next.js, Web UI (HTML/CSS/JS), and mobile experts.
    """
    allowed_domains: set[SpecialistDomain]
    if role_scope == "backend":
        allowed_domains = {"backend", "mobile", "database", "devops"}
    elif role_scope == "frontend":
        allowed_domains = {"frontend", "mobile"}
    else:
        allowed_domains = {"backend", "frontend", "mobile", "database", "devops"}

    text_lower = (text or "").lower()
    scores: dict[str, int] = {}

    for profile in ALL_SPECIALISTS:
        if profile.domain not in allowed_domains:
            continue
        sc = _keyword_score(text_lower, profile)
        if sc > 0:
            scores[profile.id] = sc

    if file_paths:
        for raw in file_paths:
            p = PurePosixPath(raw.replace("\\", "/").lower())
            if p.name == "dockerfile" or p.name.startswith("dockerfile."):
                prof = DEVOPS_CLOUD_SPECIALIST
            else:
                prof = _EXT_MAP.get(p.suffix)
            if prof and prof.domain in allowed_domains:
                scores[prof.id] = scores.get(prof.id, 0) + 3

    ranked = sorted(
        scores.items(),
        key=lambda item: (-item[1], item[0]),
    )
    selected = [_BY_ID[pid] for pid, _ in ranked[:max_specialists]]
    if selected:
        return selected

    if role_scope == "frontend":
        return [WEB_UI_SPECIALIST]
    if role_scope == "backend":
        return [PYTHON_BACKEND_SPECIALIST]
    return [GENERAL_SPECIALIST]


def format_specialist_prompt(
    profiles: list[SpecialistProfile],
    *,
    mode: Literal["build", "inspect"] = "build",
) -> str:
    """Render activated specialist profile(s) into a concise, high-signal prompt section."""
    if not profiles:
        return ""
    blocks: list[str] = []
    for prof in profiles:
        if mode == "inspect":
            blocks.append(
                f"### Active Specialist: {prof.name}\n"
                f"{prof.inspection_checklist}\n\n"
                f"{prof.security_rules}"
            )
        else:
            blocks.append(
                f"### Active Specialist: {prof.name}\n"
                f"{prof.build_instructions}\n\n"
                f"{prof.security_rules}"
            )
    return "\n\n".join(blocks)
