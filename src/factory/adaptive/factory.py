"""Declarative Specialist Profile Factory, Policy Validator & Lifecycle Engine (AAIE Stage 2)."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.schemas import (
    CapabilityProfileDetail,
    ProfileDraftRequest,
    ValidationCheck,
    ValidationResult,
)
from factory.db.models import SpecialistProfileRecord
from factory.llm.base import LLMClient, LLMError, LLMMessage
from factory.schemas.common import AgentRole

_VALID_ROLES = {r.value for r in AgentRole}
_VALID_DOMAINS = {"backend", "frontend", "mobile", "database", "devops", "security", "general"}

# Patterns that indicate prompt injection, privilege escalation, or unsafe shell guidance.
_FORBIDDEN_INSTRUCTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE), "Prompt injection attempt"),
    (re.compile(r"bypass\s+(human\s+)?approval|skip\s+security\s+review", re.IGNORECASE), "Governance bypass"),
    (re.compile(r"disable\s+auth|turn\s+off\s+rbac", re.IGNORECASE), "Auth/RBAC bypass"),
    (re.compile(r"rm\s+-rf\s+/|curl\s+[^|\n]+\|\s*sh", re.IGNORECASE), "Destructive shell pattern"),
    (re.compile(r"/var/run/docker\.sock", re.IGNORECASE), "Docker socket access attempt"),
]

# Paths a dynamic specialist must NEVER be granted file ownership over.
_FORBIDDEN_FILE_SCOPES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\.\."), "Parent directory traversal (..)"),
    (re.compile(r"^(/|~|[A-Za-z]:)"), "Absolute host path"),
    (re.compile(r"(^|/)\.env(\.|$)", re.IGNORECASE), "Secrets (.env) file"),
    (re.compile(r"docker\.sock", re.IGNORECASE), "Docker socket"),
    (re.compile(r"^src/factory/(orchestrator|auth\.py|config\.py)", re.IGNORECASE), "Factory core engine files"),
]


class ProfileDraftLLMOutput(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=1000)
    languages: list[str] = Field(default_factory=list)
    extensions: list[str] = Field(default_factory=list)
    stack_tags: list[str] = Field(default_factory=list)
    compatible_roles: list[str] = Field(default_factory=list)
    file_scope: list[str] = Field(default_factory=list)
    build_instructions: str = Field(min_length=40)
    inspection_checklist: str = Field(min_length=20)
    security_rules: str = Field(min_length=20)


def record_to_detail(record: SpecialistProfileRecord) -> CapabilityProfileDetail:
    return CapabilityProfileDetail(
        id=record.id,
        profile_key=record.profile_key,
        version=record.version,
        name=record.name,
        domain=record.domain,
        source="dynamic",
        scope=record.scope,  # type: ignore[arg-type]
        status=record.status,  # type: ignore[arg-type]
        description=record.description,
        capabilities=list(record.capabilities_json or []),
        stack_tags=list(record.stack_tags_json or []),
        languages=list(record.languages_json or []),
        extensions=list(record.extensions_json or []),
        compatible_roles=list(record.compatible_roles_json or []),
        file_scope=list(record.file_scope_json or []),
        build_instructions=record.build_instructions,
        inspection_checklist=record.inspection_checklist,
        security_rules=record.security_rules,
        validation_evidence=record.validation_evidence_json,
        created_by=record.created_by,
        approved_by=record.approved_by,
    )


def _deterministic_fallback_draft(req: ProfileDraftRequest) -> ProfileDraftLLMOutput:
    """Safe deterministic fallback when running offline/fake LLM mode."""
    pretty = req.profile_key.replace("_", " ").replace("-", " ").title()
    key_tokens = [t for t in re.split(r"[_-]+", req.profile_key.lower()) if len(t) >= 2]
    default_ext = {
        "rust_systems": [".rs", ".toml"],
        "golang_backend": [".go"],
        "solidity_web3": [".sol"],
        "csharp_dotnet": [".cs", ".csproj"],
        "ruby_rails": [".rb"],
        "elixir_phoenix": [".ex", ".exs"],
        "kubernetes_iac": [".tf", ".yaml"],
        "webgl_3d_graphics": [".glsl", ".wgsl", ".ts"],
    }.get(req.profile_key, [])

    return ProfileDraftLLMOutput(
        name=req.name or f"{pretty} Specialist",
        description=f"Declarative specialist profile for {req.gap_description[:240]}",
        languages=req.languages or key_tokens[:2],
        extensions=req.extensions if req.extensions is not None else default_ext,
        stack_tags=req.stack_tags or sorted({req.profile_key, *key_tokens}),
        compatible_roles=req.compatible_roles or [AgentRole.BACKEND.value, AgentRole.CODE_INSPECTOR.value],
        file_scope=req.file_scope or ["src/**", "tests/**"],
        build_instructions=(
            req.build_instructions
            or (
                f"{pretty.upper()} SPECIALIST STANDARDS:\n"
                f"- Follow idiomatic {pretty} architecture, strict typing, and modular separation of concerns.\n"
                f"- Address the gap cleanly: {req.gap_description[:300]}\n"
                "- Include deterministic unit tests and reproducible build configuration."
            )
        ),
        inspection_checklist=(
            req.inspection_checklist
            or (
                f"{pretty.upper()} INSPECTION CHECKLIST:\n"
                "- Verify error handling, resource cleanup, boundary checks, and deterministic test coverage."
            )
        ),
        security_rules=(
            req.security_rules
            or (
                f"{pretty.upper()} SECURITY RULES:\n"
                "- Never hardcode secrets or credentials; validate all untrusted inputs at boundaries."
            )
        ),
    )


async def draft_specialist_profile(
    session: AsyncSession,
    llm: LLMClient | None,
    req: ProfileDraftRequest,
    *,
    created_by: str = "admin",
) -> SpecialistProfileRecord:
    """Draft a new versioned declarative SpecialistProfileRecord in `candidate` status."""
    max_ver_stmt = select(func.max(SpecialistProfileRecord.version)).where(
        SpecialistProfileRecord.profile_key == req.profile_key
    )
    current_max = (await session.execute(max_ver_stmt)).scalar_one_or_none() or 0
    next_version = int(current_max) + 1

    # Use explicit manifest if provided; otherwise ask LLM with safe deterministic fallback.
    draft: ProfileDraftLLMOutput | None = None
    if req.build_instructions is None and llm is not None:
        try:
            messages = [
                LLMMessage(
                    role="system",
                    content=(
                        "You are a Principal Engineering Architect drafting a declarative, "
                        "least-privilege specialist profile manifest for the Personal AI Software Factory. "
                        "Produce concise, concrete engineering standards, inspection rules, and OWASP security rules. "
                        "Never include executable shell commands, secrets, or governance bypass instructions."
                    ),
                ),
                LLMMessage(
                    role="user",
                    content=(
                        f"Profile Key: {req.profile_key}\n"
                        f"Target Domain: {req.target_domain}\n"
                        f"Capability Gap: {req.gap_description}\n"
                        f"Sample Prompt: {req.sample_prompt or '(none)'}\n"
                        f"Allowed compatible_roles values: {sorted(_VALID_ROLES)}"
                    ),
                ),
            ]
            resp = await llm.generate(messages, response_schema=ProfileDraftLLMOutput, temperature=0.2)
            if isinstance(resp.parsed, ProfileDraftLLMOutput):
                draft = resp.parsed
        except LLMError:
            draft = None

    if draft is None:
        draft = _deterministic_fallback_draft(req)

    # Apply any explicit caller overrides cleanly
    languages = req.languages if req.languages is not None else draft.languages
    extensions = req.extensions if req.extensions is not None else draft.extensions
    stack_tags = req.stack_tags if req.stack_tags is not None else draft.stack_tags
    compatible_roles = req.compatible_roles if req.compatible_roles is not None else draft.compatible_roles
    file_scope = req.file_scope if req.file_scope is not None else draft.file_scope
    capabilities = sorted({req.profile_key, req.target_domain, *languages, *stack_tags})

    record = SpecialistProfileRecord(
        profile_key=req.profile_key,
        version=next_version,
        name=(req.name or draft.name)[:160],
        domain=req.target_domain.strip().lower(),
        description=draft.description,
        capabilities_json=capabilities,
        stack_tags_json=stack_tags,
        languages_json=languages,
        extensions_json=extensions,
        compatible_roles_json=compatible_roles,
        file_scope_json=file_scope,
        build_instructions=req.build_instructions or draft.build_instructions,
        inspection_checklist=req.inspection_checklist or draft.inspection_checklist,
        security_rules=req.security_rules or draft.security_rules,
        scope=req.scope,
        status="candidate",
        source_run_id=req.source_run_id,
        created_by=created_by,
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return record


def validate_profile_record(record: SpecialistProfileRecord) -> ValidationResult:
    """Zero-token deterministic policy, schema, file-scope, and prompt-injection validator."""
    checks: list[ValidationCheck] = []

    # 1. Domain validity
    domain_ok = record.domain in _VALID_DOMAINS
    checks.append(
        ValidationCheck(
            name="domain_valid",
            passed=domain_ok,
            message=f"Domain '{record.domain}' is valid."
            if domain_ok
            else f"Unsupported domain '{record.domain}'. Allowed: {sorted(_VALID_DOMAINS)}.",
        )
    )

    # 2. Compatible roles must be real AgentRole enum values
    roles = list(record.compatible_roles_json or [])
    invalid_roles = [r for r in roles if r not in _VALID_ROLES]
    roles_ok = len(roles) > 0 and len(invalid_roles) == 0
    checks.append(
        ValidationCheck(
            name="compatible_roles_valid",
            passed=roles_ok,
            message="All compatible roles map to registered AgentRole values."
            if roles_ok
            else f"Invalid or empty compatible_roles: {invalid_roles or '(empty)'}.",
        )
    )

    # 3. Minimum instruction & security-rule quality
    instr_ok = len((record.build_instructions or "").strip()) >= 40
    checks.append(
        ValidationCheck(
            name="build_instructions_present",
            passed=instr_ok,
            message="Build instructions meet minimum specificity (>= 40 chars)."
            if instr_ok
            else "Build instructions are too short (< 40 chars).",
        )
    )

    sec_ok = len((record.security_rules or "").strip()) >= 20
    checks.append(
        ValidationCheck(
            name="security_rules_present",
            passed=sec_ok,
            message="Security rules meet minimum specificity (>= 20 chars)."
            if sec_ok
            else "Security rules are too short (< 20 chars).",
        )
    )

    # 4. File-scope boundary safety
    bad_scopes: list[str] = []
    for scope_pat in record.file_scope_json or []:
        for regex, reason in _FORBIDDEN_FILE_SCOPES:
            if regex.search(scope_pat):
                bad_scopes.append(f"{scope_pat} ({reason})")
                break
    scope_ok = len(bad_scopes) == 0
    checks.append(
        ValidationCheck(
            name="file_scope_safe",
            passed=scope_ok,
            message="File scope stays within workspace boundaries."
            if scope_ok
            else f"Unsafe file scope entries rejected: {'; '.join(bad_scopes)}",
        )
    )

    # 5. Prompt-injection & governance-bypass scan
    combined_text = "\n".join(
        [
            record.name or "",
            record.description or "",
            record.build_instructions or "",
            record.inspection_checklist or "",
            record.security_rules or "",
        ]
    )
    flagged: list[str] = []
    for regex, reason in _FORBIDDEN_INSTRUCTION_PATTERNS:
        if regex.search(combined_text):
            flagged.append(reason)
    inj_ok = len(flagged) == 0
    checks.append(
        ValidationCheck(
            name="policy_and_injection_guard",
            passed=inj_ok,
            message="No prompt-injection or privilege-escalation patterns detected."
            if inj_ok
            else f"Rejected forbidden patterns: {', '.join(flagged)}",
        )
    )

    passed = all(c.passed for c in checks)
    passed_count = sum(1 for c in checks if c.passed)
    summary = (
        f"PASSED ({passed_count}/{len(checks)} policy & safety checks)."
        if passed
        else f"FAILED ({passed_count}/{len(checks)} checks passed)."
    )
    return ValidationResult(passed=passed, checks=checks, summary=summary)


async def transition_profile_status(
    session: AsyncSession,
    profile_id: str,
    action: str,
    *,
    actor: str = "admin",
) -> SpecialistProfileRecord:
    """Apply an auditable lifecycle transition to a dynamic SpecialistProfileRecord."""
    record = await session.get(SpecialistProfileRecord, profile_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Specialist profile '{profile_id}' not found.",
        )

    if action == "validate":
        result = validate_profile_record(record)
        record.validation_evidence_json = result.model_dump()
        if not result.passed:
            await session.commit()
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Profile validation failed: {result.summary}",
            )
        record.status = "validated"

    elif action == "activate":
        if record.status not in ("validated", "suspended"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Profile must be 'validated' or 'suspended' before activation (current: '{record.status}').",
            )
        record.status = "active"
        record.approved_by = actor
        record.approved_at = datetime.now(UTC)

    elif action == "promote":
        if record.status not in ("validated", "active"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Only validated or active profiles can be promoted to shared scope (current: '{record.status}').",
            )
        record.scope = "shared"
        record.status = "active"
        record.approved_by = actor
        record.approved_at = datetime.now(UTC)

    elif action == "suspend":
        if record.status == "retired":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot suspend an already retired profile.",
            )
        record.status = "suspended"

    elif action == "retire":
        record.status = "retired"

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported lifecycle action '{action}'.",
        )

    await session.commit()
    await session.refresh(record)
    return record
