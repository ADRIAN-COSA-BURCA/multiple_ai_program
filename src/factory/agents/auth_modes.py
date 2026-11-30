"""Shared authentication mode definitions (kept separate to avoid circular imports)."""

from __future__ import annotations

import re
from typing import Literal, get_args

AuthMode = Literal["none", "admin_only", "builtin", "api_key", "managed"]

VALID_AUTH_MODES: frozenset[str] = frozenset(get_args(AuthMode))

ALLOWED_AUTH_MODES: dict[str, set[str]] = {
    "static_website": {"none"},
    "interactive_website": {"none"},
    "full_stack_web_app": {"none", "admin_only", "builtin", "managed"},
    "api_service": {"none", "api_key", "builtin", "managed"},
    "mobile_app": {"none", "managed"},
    "existing_repo_fix": {"none"},
}

_MODE_RE = re.compile(r"(?:\*\*)?Auth\s+mode:(?:\*\*)?\s*`?([a-z_]+)`?", re.IGNORECASE)
_PROVIDER_RE = re.compile(r"(?:\*\*)?Auth\s+provider:(?:\*\*)?\s*`?([^`\n]+)`?", re.IGNORECASE)


def parse_auth_directive(architecture_md: str) -> tuple[str, str | None]:
    """Extract ``(auth_mode, auth_provider)`` from the architecture document."""
    text = architecture_md or ""
    m = _MODE_RE.search(text)
    mode = m.group(1).lower() if m else "none"
    if mode not in VALID_AUTH_MODES:
        mode = "none"
    p = _PROVIDER_RE.search(text)
    provider = p.group(1).strip() if p else None
    return mode, (provider or None)
