"""Policy-as-Code Smart Approval Gates (.factory/approvals.yml).

Pure deterministic Python risk evaluation (0 LLM tokens, <1 ms):
- Auto-approves low-risk runs/iterations when an active policy permits it and
  zero risk triggers fire.
- Enforces mandatory human approval whenever sensitive paths (auth, migrations,
  security, billing, Dockerfiles), sensitive keywords, excessive file counts,
  or verified CRITICAL/HIGH review findings are detected.
"""

from __future__ import annotations

import fnmatch
import logging
import re
from pathlib import Path
from typing import Iterable

import yaml
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

POLICY_REL_PATH = ".factory/approvals.yml"

DEFAULT_REQUIRE_HUMAN_PATHS: list[str] = [
    "**/auth/**",
    "auth/**",
    "**/security/**",
    "security/**",
    "**/migrations/**",
    "migrations/**",
    "**/alembic/**",
    "alembic/**",
    "**/billing/**",
    "**/payment/**",
    "**/payments/**",
    "Dockerfile",
    "**/Dockerfile",
    "docker-compose*.yml",
    ".env",
    ".env.*",
]

DEFAULT_REQUIRE_HUMAN_KEYWORDS: list[str] = [
    "authentication",
    "oauth",
    "jwt",
    "rbac",
    "password",
    "billing",
    "stripe",
    "payment",
    "migration",
    "alembic",
    "drop table",
    "production deploy",
]

DEFAULT_APPROVALS_YAML = """# Factory Policy-as-Code Smart Approval Gates (0 LLM tokens)
version: 1
auto_approve_low_risk: true
allowed_gates:
  - design_review
  - gap_review
  - release_review
max_auto_approve_files: 25
block_on_critical_or_high_findings: true
require_human_paths:
  - "**/auth/**"
  - "auth/**"
  - "**/security/**"
  - "security/**"
  - "**/migrations/**"
  - "migrations/**"
  - "**/alembic/**"
  - "alembic/**"
  - "**/billing/**"
  - "**/payments/**"
  - "**/payment/**"
  - ".env"
  - ".env.*"
  - "Dockerfile"
  - "**/Dockerfile"
  - "docker-compose*.yml"
require_human_keywords:
  - authentication
  - oauth
  - jwt
  - rbac
  - password
  - billing
  - stripe
  - payment
  - migration
  - alembic
  - drop table
  - production deploy
"""

_VERIFIED_BLOCKER_RE = re.compile(
    r"\[\s*(?:CRITICAL|HIGH)\s*\|\s*[A-Z_]+\s*\|\s*VERIFIED\s*\]",
    re.IGNORECASE,
)


class ApprovalPolicy(BaseModel):
    """Declarative approval policy parsed from `.factory/approvals.yml`."""

    version: int = 1
    auto_approve_low_risk: bool = True
    allowed_gates: list[str] = Field(
        default_factory=lambda: ["design_review", "gap_review", "release_review"]
    )
    max_auto_approve_files: int = 25
    require_human_paths: list[str] = Field(
        default_factory=lambda: list(DEFAULT_REQUIRE_HUMAN_PATHS)
    )
    require_human_keywords: list[str] = Field(
        default_factory=lambda: list(DEFAULT_REQUIRE_HUMAN_KEYWORDS)
    )
    block_on_critical_or_high_findings: bool = True


class ApprovalEvaluation(BaseModel):
    """Deterministic decision produced by evaluating a gate against an ApprovalPolicy."""

    policy_source: str
    gate_name: str
    auto_approved: bool
    reasons: list[str] = Field(default_factory=list)
    matched_sensitive_paths: list[str] = Field(default_factory=list)
    matched_sensitive_keywords: list[str] = Field(default_factory=list)


def write_default_approvals_policy(workspace_root: Path, *, overwrite: bool = False) -> Path:
    """Write a starter `.factory/approvals.yml` into ``workspace_root``."""
    dest = workspace_root / POLICY_REL_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    if overwrite or not dest.is_file():
        dest.write_text(DEFAULT_APPROVALS_YAML, encoding="utf-8")
    return dest


def load_approval_policy(
    workspace_root: Path,
    *,
    allow_default_fallback: bool = False,
) -> tuple[ApprovalPolicy | None, str]:
    """Load `.factory/approvals.yml` from workspace (or `source/` for ingested repos).

    Returns ``(policy, source_label)``. If no file exists and ``allow_default_fallback``
    is False, returns ``(None, "none")`` so standard human-in-the-loop pausing is preserved.
    """
    candidates = [
        (workspace_root / POLICY_REL_PATH, POLICY_REL_PATH),
        (workspace_root / "source" / POLICY_REL_PATH, f"source/{POLICY_REL_PATH}"),
    ]
    for path, label in candidates:
        if path.is_file():
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                if raw is None:
                    return ApprovalPolicy(), label
                if not isinstance(raw, dict):
                    logger.warning("Invalid %s (expected mapping); falling back to human review.", path)
                    return None, "invalid"
                return ApprovalPolicy.model_validate(raw), label
            except Exception as exc:
                logger.warning("Failed to parse %s (%s); falling back to human review.", path, exc)
                return None, "invalid"

    if allow_default_fallback:
        return ApprovalPolicy(), "default"
    return None, "none"


def _normalize_rel(path: str) -> str:
    p = path.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p


def _matches_glob(rel_path: str, pattern: str) -> bool:
    norm = _normalize_rel(rel_path)
    pat = _normalize_rel(pattern)
    if fnmatch.fnmatch(norm, pat) or fnmatch.fnmatch(norm.lower(), pat.lower()):
        return True
    # Also support "**/segment/**" matching top-level "segment/..."
    if pat.startswith("**/"):
        stripped = pat[3:]
        if fnmatch.fnmatch(norm, stripped) or fnmatch.fnmatch(norm.lower(), stripped.lower()):
            return True
    return False


_NEGATION_PREFIX_RE = re.compile(
    r"(?:\bno\b|\bwithout\b|\bnon-|\bnone\b|\bnot\s+require[sd]?\b|\bskip(?:ped)?\b|\bout\s+of\s+scope\b)[:\-\s]{0,6}$",
    re.IGNORECASE,
)
_NEGATION_SUFFIX_RE = re.compile(
    r"^(?:\s+specification)?\s*[:\-]?\s*(?:\bnone\b|\bdisabled\b|\bdeferred\b|\bnot\s+required\b|\boff\b|\bn/a\b|\*\*auth\s+mode:\*\*\s*`?none`?)",
    re.IGNORECASE,
)


def _has_affirmative_keyword(text: str, keyword: str) -> bool:
    """Return True if ``keyword`` appears affirmatively (not negated like 'no authentication' or 'Authentication: None')."""
    for match in re.finditer(rf"\b{re.escape(keyword)}\b", text, re.IGNORECASE):
        prefix = text[max(0, match.start() - 32) : match.start()]
        suffix = text[match.end() : min(len(text), match.end() + 40)]
        if _NEGATION_PREFIX_RE.search(prefix) or _NEGATION_SUFFIX_RE.search(suffix):
            continue
        return True
    return False


def evaluate_gate_policy(
    policy: ApprovalPolicy,
    *,
    policy_source: str,
    gate_name: str,
    prompt: str = "",
    changed_paths: Iterable[str] = (),
    design_text: str = "",
    security_review_text: str = "",
    verified_blocker_count: int = 0,
) -> ApprovalEvaluation:
    """Deterministically evaluate whether ``gate_name`` can be auto-approved (0 tokens)."""
    reasons: list[str] = []
    matched_paths: list[str] = []
    matched_keywords: list[str] = []

    if not policy.auto_approve_low_risk:
        reasons.append("Policy disables auto_approve_low_risk (manual approval required).")
        return ApprovalEvaluation(
            policy_source=policy_source,
            gate_name=gate_name,
            auto_approved=False,
            reasons=reasons,
        )

    if policy.allowed_gates and gate_name not in policy.allowed_gates:
        reasons.append(f"Gate '{gate_name}' is not in allowed_gates ({', '.join(policy.allowed_gates)}).")
        return ApprovalEvaluation(
            policy_source=policy_source,
            gate_name=gate_name,
            auto_approved=False,
            reasons=reasons,
        )

    # Filter out internal docs/policy metadata when counting source files
    source_paths = [
        _normalize_rel(p)
        for p in changed_paths
        if not _normalize_rel(p).startswith(("docs/", ".factory/", ".git/"))
    ]

    if len(source_paths) > policy.max_auto_approve_files:
        reasons.append(
            f"Workspace has {len(source_paths)} source files, exceeding max_auto_approve_files "
            f"({policy.max_auto_approve_files})."
        )

    for rel in source_paths:
        if any(_matches_glob(rel, pat) for pat in policy.require_human_paths):
            matched_paths.append(rel)
    if matched_paths:
        sample = ", ".join(matched_paths[:5])
        reasons.append(f"Sensitive paths touched: {sample}.")

    combined_text = f"{prompt}\n{design_text}"
    for kw in policy.require_human_keywords:
        kw_clean = kw.strip()
        if not kw_clean:
            continue
        if _has_affirmative_keyword(combined_text, kw_clean):
            matched_keywords.append(kw_clean)
    if matched_keywords:
        reasons.append(f"Sensitive keywords detected: {', '.join(matched_keywords[:6])}.")

    if policy.block_on_critical_or_high_findings:
        if verified_blocker_count > 0 or bool(_VERIFIED_BLOCKER_RE.search(security_review_text)):
            reasons.append("Verified CRITICAL/HIGH findings present in security review.")

    if reasons:
        return ApprovalEvaluation(
            policy_source=policy_source,
            gate_name=gate_name,
            auto_approved=False,
            reasons=reasons,
            matched_sensitive_paths=matched_paths,
            matched_sensitive_keywords=matched_keywords,
        )

    return ApprovalEvaluation(
        policy_source=policy_source,
        gate_name=gate_name,
        auto_approved=True,
        reasons=[
            f"Auto-approved by policy ({policy_source}): low-risk change "
            f"({len(source_paths)} source file(s), 0 sensitive triggers)."
        ],
    )
