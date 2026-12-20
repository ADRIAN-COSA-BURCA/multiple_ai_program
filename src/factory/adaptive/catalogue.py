"""Canonical capability catalogue derived from built-in SpecialistProfiles and AgentRoles."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.factory import record_to_detail
from factory.adaptive.schemas import CapabilityProfileDetail, CapabilityProfileSummary
from factory.agents.specialists.profiles import ALL_SPECIALISTS, SpecialistProfile
from factory.db.models import SpecialistProfileRecord
from factory.schemas.common import AgentRole

# Canonical role compatibility mapping for the 10 built-in specialist packs.
_DOMAIN_COMPATIBLE_ROLES: dict[str, list[str]] = {
    "backend": [AgentRole.BACKEND.value, AgentRole.CODE_INSPECTOR.value],
    "frontend": [AgentRole.FRONTEND.value, AgentRole.VISUAL_REWORK.value, AgentRole.CODE_INSPECTOR.value],
    "mobile": [AgentRole.FRONTEND.value, AgentRole.CODE_INSPECTOR.value],
    "database": [
        AgentRole.DATABASE_ARCHITECT.value,
        AgentRole.DATABASE_ANALYST.value,
        AgentRole.BACKEND.value,
        AgentRole.CODE_INSPECTOR.value,
    ],
    "devops": [AgentRole.DEVOPS.value, AgentRole.CODE_INSPECTOR.value],
    "general": [
        AgentRole.BACKEND.value,
        AgentRole.FRONTEND.value,
        AgentRole.CODE_ANALYST.value,
        AgentRole.CODE_INSPECTOR.value,
    ],
}

# Canonical metadata for the built-in pipeline AgentRoles.
_BUILTIN_ROLE_META: list[tuple[AgentRole, str, str, str, list[str]]] = [
    (
        AgentRole.PROMPT_ANALYST,
        "Prompt Analyst Agent",
        "planning",
        "Pre-flight requirement analysis, ambiguity detection, and readiness scoring.",
        ["requirements_analysis", "clarifying_questions", "stack_detection"],
    ),
    (
        AgentRole.PRODUCT_MANAGER,
        "Product Manager Agent",
        "planning",
        "Generates structured Product Requirements Documents (docs/prd.md).",
        ["prd_authoring", "user_stories", "scope_definition"],
    ),
    (
        AgentRole.ARCHITECT,
        "Software Architect Agent",
        "planning",
        "Designs system architecture, API boundaries, and component topology.",
        ["system_architecture", "api_contract_design", "blueprint_mapping"],
    ),
    (
        AgentRole.TECH_LEAD,
        "Tech Lead Agent",
        "planning",
        "Breaks approved architecture into ordered engineering tasks and file ownership.",
        ["task_decomposition", "file_ownership", "acceptance_criteria"],
    ),
    (
        AgentRole.AUTH,
        "Authentication & Security Architect",
        "security",
        "Designs OWASP-compliant authentication, RBAC, session handling, and auth modules.",
        ["authentication", "rbac", "owasp_auth", "session_security"],
    ),
    (
        AgentRole.BACKEND,
        "Backend Engineer Agent",
        "backend",
        "Implements server-side APIs, data models, services, and backend unit tests.",
        ["api_implementation", "business_logic", "orm_models", "backend_testing"],
    ),
    (
        AgentRole.FRONTEND,
        "Frontend Engineer Agent",
        "frontend",
        "Implements responsive web UI, interactive components, and client API wiring.",
        ["ui_implementation", "responsive_design", "client_integration", "accessibility"],
    ),
    (
        AgentRole.QA,
        "QA Verifier Agent",
        "verification",
        "Runs isolated tests/linters and executes bounded self-healing repair loops.",
        ["automated_testing", "self_healing_repair", "static_verification"],
    ),
    (
        AgentRole.SECURITY,
        "Adversarial Security Reviewer",
        "security",
        "Audits OWASP vulnerabilities, frontend/backend contract alignment, and logic bugs.",
        ["security_audit", "owasp_review", "contract_verification", "auto_remediation"],
    ),
    (
        AgentRole.CODE_ANALYST,
        "Code Analyst Agent",
        "analysis",
        "Maps existing repositories and generates prioritized gap/refactor reports.",
        ["repo_ingestion", "gap_analysis", "legacy_code_audit"],
    ),
    (
        AgentRole.VISUAL_REWORK,
        "Visual Rework & UI Diagnosis Agent",
        "frontend",
        "Inspects user screenshots and applies surgical UI/CSS/layout patches.",
        ["visual_rework", "screenshot_diagnosis", "ui_patching"],
    ),
    (
        AgentRole.CODE_INSPECTOR,
        "Code Inspector Agent",
        "analysis",
        "Performs single-file bug, security, performance, and formatting audits with rewrites.",
        ["single_file_audit", "code_rewrite", "static_diagnostics"],
    ),
    (
        AgentRole.DEVOPS,
        "DevOps & Packaging Agent",
        "devops",
        "Generates Dockerfiles, docker-compose stacks, and turnkey initdb.d seeding.",
        ["docker_packaging", "compose_orchestration", "deployment_configs"],
    ),
    (
        AgentRole.DATABASE_ANALYST,
        "Database Analyst Agent",
        "database",
        "Analyzes relational data requirements and recommends normalization & engine choices.",
        ["schema_analysis", "normalization", "db_domain_modeling"],
    ),
    (
        AgentRole.DATABASE_ARCHITECT,
        "Database Architect Agent",
        "database",
        "Generates verified SQL DDL, migrations, seed data, and canonical db_contract.json.",
        ["sql_ddl", "db_migrations", "seed_generation", "db_contract"],
    ),
]


def _specialist_to_detail(profile: SpecialistProfile) -> CapabilityProfileDetail:
    caps = sorted({profile.id, profile.domain, *profile.languages, *profile.keywords})
    return CapabilityProfileDetail(
        profile_key=profile.id,
        version=1,
        name=profile.name,
        domain=profile.domain,
        source="builtin_specialist",
        scope="builtin",
        status="active",
        description=(
            f"Built-in {profile.domain} specialist covering "
            f"{', '.join(profile.languages) if profile.languages else 'general software'}."
        ),
        capabilities=caps,
        stack_tags=list(profile.keywords),
        languages=list(profile.languages),
        extensions=list(profile.extensions),
        compatible_roles=_DOMAIN_COMPATIBLE_ROLES.get(profile.domain, [AgentRole.BACKEND.value]),
        build_instructions=profile.build_instructions,
        inspection_checklist=profile.inspection_checklist,
        security_rules=profile.security_rules,
    )


def _role_to_detail(
    role: AgentRole,
    name: str,
    domain: str,
    description: str,
    capabilities: list[str],
) -> CapabilityProfileDetail:
    return CapabilityProfileDetail(
        profile_key=f"role:{role.value}",
        version=1,
        name=name,
        domain=domain,
        source="builtin_role",
        scope="builtin",
        status="active",
        description=description,
        capabilities=sorted({role.value, domain, *capabilities}),
        stack_tags=[],
        languages=[],
        extensions=[],
        compatible_roles=[role.value],
    )


_DETAIL_ONLY_FIELDS = {
    "build_instructions",
    "inspection_checklist",
    "security_rules",
    "validation_evidence",
}


def list_capability_profiles(
    *,
    domain: str | None = None,
    source: str | None = None,
) -> list[CapabilityProfileSummary]:
    """Return all registered capability profiles (10 built-in specialists + 15 pipeline roles)."""
    items: list[CapabilityProfileSummary] = [
        CapabilityProfileSummary(**_specialist_to_detail(p).model_dump(exclude=_DETAIL_ONLY_FIELDS))
        for p in ALL_SPECIALISTS
    ]
    for role, name, dom, desc, caps in _BUILTIN_ROLE_META:
        detail = _role_to_detail(role, name, dom, desc, caps)
        items.append(
            CapabilityProfileSummary(**detail.model_dump(exclude=_DETAIL_ONLY_FIELDS))
        )

    if domain:
        d = domain.strip().lower()
        items = [i for i in items if i.domain.lower() == d]
    if source:
        s = source.strip().lower()
        items = [i for i in items if i.source.lower() == s]
    return items


def get_profile_summary(profile_key: str) -> CapabilityProfileDetail | None:
    """Look up any built-in specialist pack or pipeline role by its canonical profile_key."""
    key = profile_key.strip().lower()
    for p in ALL_SPECIALISTS:
        if p.id.lower() == key:
            return _specialist_to_detail(p)
    for role, name, dom, desc, caps in _BUILTIN_ROLE_META:
        if f"role:{role.value}" == key or role.value == key:
            return _role_to_detail(role, name, dom, desc, caps)
    return None


def get_capability_taxonomy() -> tuple[list[str], list[str]]:
    """Return sorted unique (capabilities, domains) across the full catalogue."""
    profiles = list_capability_profiles()
    caps: set[str] = set()
    domains: set[str] = set()
    for p in profiles:
        caps.update(p.capabilities)
        domains.add(p.domain)
    return sorted(caps), sorted(domains)


async def list_capability_profiles_with_db(
    session: AsyncSession,
    *,
    domain: str | None = None,
    source: str | None = None,
) -> list[CapabilityProfileSummary]:
    """Return built-in profiles merged with persisted dynamic SpecialistProfileRecords."""
    items: list[CapabilityProfileSummary] = []
    if source != "dynamic":
        items.extend(list_capability_profiles(domain=domain, source=source))

    if source in (None, "", "dynamic"):
        stmt = select(SpecialistProfileRecord).order_by(
            SpecialistProfileRecord.profile_key.asc(),
            SpecialistProfileRecord.version.desc(),
        )
        if domain:
            stmt = stmt.where(SpecialistProfileRecord.domain == domain.strip().lower())
        records = list((await session.execute(stmt)).scalars().all())
        for rec in records:
            detail = record_to_detail(rec)
            items.append(
                CapabilityProfileSummary(
                    **detail.model_dump(
                        exclude={
                            "build_instructions",
                            "inspection_checklist",
                            "security_rules",
                            "validation_evidence",
                        }
                    )
                )
            )
    return items


async def get_profile_detail_with_db(
    session: AsyncSession, profile_key_or_id: str
) -> CapabilityProfileDetail | None:
    """Look up a profile by built-in key, dynamic profile ID, or latest dynamic profile_key."""
    builtin = get_profile_summary(profile_key_or_id)
    if builtin is not None:
        return builtin

    by_id = await session.get(SpecialistProfileRecord, profile_key_or_id)
    if by_id is not None:
        return record_to_detail(by_id)

    stmt = (
        select(SpecialistProfileRecord)
        .where(SpecialistProfileRecord.profile_key == profile_key_or_id.strip().lower())
        .order_by(SpecialistProfileRecord.version.desc())
        .limit(1)
    )
    by_key = (await session.execute(stmt)).scalar_one_or_none()
    if by_key is not None:
        return record_to_detail(by_key)
    return None
