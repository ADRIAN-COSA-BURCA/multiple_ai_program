"""Deterministic Full-Stack Studio engine (Phase FS-1, zero LLM tokens).

- Loads the full-stack registry (archetypes, backend stacks, Vault pack mapping).
- Detects an archetype from a free-text brief (word-boundary keyword scoring).
- Builds archetype-aware default configs.
- Validates a config (+ optional Database Studio ``DbContract``) into ``FsIssue`` items.
- Compiles a ``# Full-Stack Studio Specification`` markdown brief for the agent pipeline.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from factory.schemas.database_studio import DbContract
from factory.schemas.fullstack_studio import (
    FS_AUTH_TO_FACTORY_AUTH,
    FsArchetype,
    FsCompiledBrief,
    FsEntitySelection,
    FsIssue,
    FullStackStudioConfig,
)

_REGISTRY_PATH = Path(__file__).resolve().parent.parent / "schemas" / "fullstack_registry.json"
_AUTH_USER_MODES = {"rbac_full", "multi_tenant"}
_NO_LOGIN_UI_MODES = {"api_key", "none"}


@lru_cache(maxsize=1)
def load_fs_registry() -> dict[str, Any]:
    return json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))


def _kw_in_text(kw: str, text: str) -> bool:
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(kw.lower())}(?![a-z0-9])", text))


def detect_fs_archetype(
    prompt: str, registry: dict[str, Any] | None = None
) -> tuple[FsArchetype, float]:
    """Deterministic keyword classifier returning ``(archetype_id, confidence)``."""
    reg = registry or load_fs_registry()
    text = (prompt or "").lower()
    scores: list[tuple[int, str]] = []
    for arch_id, arch in reg["archetypes"].items():
        if arch_id == "custom":
            continue
        strong = sum(1 for kw in arch.get("strong", []) if _kw_in_text(kw, text))
        weak = sum(1 for kw in arch.get("weak", []) if _kw_in_text(kw, text))
        scores.append((3 * strong + weak, arch_id))
    scores.sort(key=lambda x: x[0], reverse=True)
    if scores and scores[0][0] >= 3:
        runner = scores[1][0] if len(scores) > 1 else 0
        if scores[0][0] - runner >= 2:
            conf = min(0.95, 0.55 + (scores[0][0] - runner) * 0.06)
            return scores[0][1], round(conf, 2)  # type: ignore[return-value]
    return "custom", 0.0


def default_config_for_archetype(
    archetype: FsArchetype,
    *,
    project_name: str = "my-fullstack-app",
    registry: dict[str, Any] | None = None,
) -> FullStackStudioConfig:
    """Build a full default config pre-populated from the archetype preset."""
    reg = registry or load_fs_registry()
    arch = reg["archetypes"][archetype]
    cfg = FullStackStudioConfig(project_name=project_name, archetype=archetype)
    cfg.auth.roles = list(arch["roles"])
    cfg.frontend.public_pages = list(arch["public_pages"])  # type: ignore[assignment]
    cfg.frontend.admin_modules = list(arch["admin_modules"])  # type: ignore[assignment]
    if archetype == "saas_multitenant":
        cfg.auth.mode = "multi_tenant"
        cfg.database.audit_logs = True
    cfg.entities = [FsEntitySelection(table=t) for t in arch["recommended_entities"]]
    if "audit_log_viewer" in cfg.frontend.admin_modules:
        cfg.database.audit_logs = True
    return cfg


def _effective_admin_modules(cfg: FullStackStudioConfig) -> list[str]:
    if cfg.auth.mode == "none":
        return []
    return list(dict.fromkeys(cfg.frontend.admin_modules))


def validate_fs_config(
    cfg: FullStackStudioConfig, contract: DbContract | None = None
) -> list[FsIssue]:
    """Return deterministic consistency issues for a config (and optional DB contract)."""
    issues: list[FsIssue] = []

    if cfg.database.source == "attach_existing" and not cfg.database.db_project_slug.strip():
        issues.append(
            FsIssue(
                code="db_slug_missing",
                severity="block",
                path="database.db_project_slug",
                message="Select a Database Studio project to attach (or switch to inline generation).",
            )
        )
    if cfg.database.source == "attach_existing" and contract is None and cfg.database.db_project_slug:
        issues.append(
            FsIssue(
                code="db_contract_unavailable",
                severity="block",
                path="database.db_project_slug",
                message=f"Database project '{cfg.database.db_project_slug}' has no readable db_contract.json.",
            )
        )
    if contract is not None:
        known = {t.name.lower() for t in contract.tables}
        for ent in cfg.entities:
            if ent.table.lower() not in known:
                issues.append(
                    FsIssue(
                        code="entity_not_in_contract",
                        severity="repair",
                        path=f"entities.{ent.table}",
                        message=f"Table '{ent.table}' is not in the attached db_contract.json; it will be ignored.",
                    )
                )
        if contract.engine in ("sqlserver", "mongodb"):
            issues.append(
                FsIssue(
                    code="contract_engine_unsupported",
                    severity="block",
                    path="database.db_project_slug",
                    message=f"Full-Stack Studio supports MySQL/PostgreSQL/SQLite/MariaDB, not '{contract.engine}'.",
                )
            )

    if cfg.auth.mode == "none" and cfg.frontend.admin_modules:
        issues.append(
            FsIssue(
                code="admin_without_auth",
                severity="repair",
                path="frontend.admin_modules",
                message="Admin modules require authentication; they will be disabled while auth is 'none'.",
            )
        )
    if cfg.auth.mode in _NO_LOGIN_UI_MODES and "login_register" in cfg.frontend.public_pages:
        issues.append(
            FsIssue(
                code="login_page_without_user_auth",
                severity="repair",
                path="frontend.public_pages",
                message="Login/Register pages need user accounts; remove them or choose RBAC auth.",
            )
        )
    if cfg.auth.mode == "managed" and cfg.auth.registration != "open":
        issues.append(
            FsIssue(
                code="managed_registration_ignored",
                severity="info",
                path="auth.registration",
                message="Managed OAuth/OIDC providers control sign-up; the registration policy is advisory.",
            )
        )
    if "admin" not in [r.lower() for r in cfg.auth.roles] and cfg.auth.mode in _AUTH_USER_MODES:
        issues.append(
            FsIssue(
                code="admin_role_missing",
                severity="repair",
                path="auth.roles",
                message="RBAC auth needs an 'admin' role; it will be added automatically.",
            )
        )
    if "audit_log_viewer" in cfg.frontend.admin_modules and not cfg.database.audit_logs:
        issues.append(
            FsIssue(
                code="audit_viewer_needs_audit_logs",
                severity="repair",
                path="database.audit_logs",
                message="Audit Log Viewer requires the audit_logs database feature; it will be enabled.",
            )
        )
    if cfg.database.engine == "sqlite" and cfg.verification.deploy_target != "cloud_guide":
        issues.append(
            FsIssue(
                code="sqlite_single_container",
                severity="info",
                path="database.engine",
                message="SQLite runs inside the app container (no separate DB service or initdb.d seeding).",
            )
        )
    if cfg.backend.stack == "java_spring" and cfg.frontend.tier == "react_next":
        issues.append(
            FsIssue(
                code="java_react_two_services",
                severity="info",
                path="frontend.tier",
                message="Spring Boot + Next.js will be packaged as two Docker services.",
            )
        )
    if cfg.backend.api_style == "rest_server_rendered" and cfg.frontend.tier == "react_next":
        issues.append(
            FsIssue(
                code="ssr_with_spa_conflict",
                severity="repair",
                path="backend.api_style",
                message="A React/Next.js frontend needs a REST JSON API; API style becomes 'rest_openapi'.",
            )
        )
    return issues


def resolve_vault_slugs(cfg: FullStackStudioConfig, registry: dict[str, Any] | None = None) -> list[str]:
    """Zero-token Vault pack selection for the dynamic frontend (vanilla tier only)."""
    reg = registry or load_fs_registry()
    packs = reg["vault_packs"]
    if cfg.frontend.tier != "vanilla_vault":
        return [packs["api_client"]] if cfg.backend.api_style == "rest_openapi" else []
    slugs = [packs["header_footer"], packs["toasts"], packs["api_client"]]
    if cfg.frontend.theme_switcher:
        slugs.append(packs["theme_switcher"])
    if cfg.auth.mode not in _NO_LOGIN_UI_MODES:
        slugs.append(packs["auth_portal"])
    if _effective_admin_modules(cfg):
        slugs.append(packs["admin_dashboard"])
    return list(dict.fromkeys(slugs))


def _exposed_tables(cfg: FullStackStudioConfig, contract: DbContract | None) -> list[str]:
    known = {t.name.lower(): t.name for t in contract.tables} if contract else {}
    out: list[str] = []
    for ent in cfg.entities:
        if not ent.expose_api:
            continue
        if contract is not None and ent.table.lower() not in known:
            continue
        out.append(known.get(ent.table.lower(), ent.table))
    return out


def _admin_tables(cfg: FullStackStudioConfig, contract: DbContract | None) -> list[str]:
    exposed = {t.lower() for t in _exposed_tables(cfg, contract)}
    return [e.table for e in cfg.entities if e.in_admin and e.table.lower() in exposed]


def compile_fullstack_brief(
    cfg: FullStackStudioConfig,
    *,
    prompt: str = "",
    contract: DbContract | None = None,
    registry: dict[str, Any] | None = None,
) -> FsCompiledBrief:
    """Compile config (+ optional DB contract) into the deterministic agent-facing brief."""
    reg = registry or load_fs_registry()
    issues = validate_fs_config(cfg, contract)
    stack = reg["backend_stacks"][cfg.backend.stack]
    arch = reg["archetypes"][cfg.archetype]
    factory_auth = FS_AUTH_TO_FACTORY_AUTH[cfg.auth.mode]

    roles = list(dict.fromkeys(r.strip() for r in cfg.auth.roles if r.strip()))
    if cfg.auth.mode in _AUTH_USER_MODES and "admin" not in [r.lower() for r in roles]:
        roles.append("admin")
    admin_modules = _effective_admin_modules(cfg)
    admin_enabled = bool(admin_modules)
    api_style = (
        "rest_openapi" if cfg.frontend.tier == "react_next" else cfg.backend.api_style
    )
    audit_logs = cfg.database.audit_logs or "audit_log_viewer" in admin_modules
    public_pages = [
        p
        for p in cfg.frontend.public_pages
        if not (p == "login_register" and cfg.auth.mode in _NO_LOGIN_UI_MODES)
    ]
    exposed = _exposed_tables(cfg, contract)
    admin_tables = _admin_tables(cfg, contract) if admin_enabled else []
    vault = resolve_vault_slugs(cfg, reg)

    api_caps = [
        name
        for name, on in (
            ("pagination (limit/offset)", cfg.backend.pagination),
            ("search & filtering", cfg.backend.search_filtering),
            ("sorting", cfg.backend.sorting),
            ("RFC-7807 structured errors", cfg.backend.structured_errors),
            ("GET /health", cfg.backend.healthcheck),
            ("seed CLI command", cfg.backend.seed_cli),
        )
        if on
    ]
    security = [
        name
        for name, on in (
            ("Argon2id password hashing", cfg.auth.argon2id),
            ("HttpOnly + SameSite cookies", cfg.auth.secure_cookies),
            ("Double-submit CSRF", cfg.auth.csrf),
            ("login rate limiting", cfg.auth.rate_limiting),
            ("password reset flow", cfg.auth.password_reset),
            ("strict CORS allowlist", cfg.auth.strict_cors),
        )
        if on
    ]

    lines: list[str] = [
        "# Full-Stack Studio Specification",
        "",
        "This is a FULL-STACK DYNAMIC WEB APPLICATION (database-backed, authenticated). "
        "It is NOT a static website. Honor every HARD requirement below.",
        "",
        "## Application",
        f"- **Project:** `{cfg.project_name}`",
        f"- **Archetype:** {arch['label']} — {arch['description']}",
        "- **App type:** full_stack_web_app",
        "",
        "## Backend (HARD)",
        f"- **Stack:** {stack['label']} (language: {stack['language']}, verified with: {stack['test_runner']})",
        f"- **Architecture pattern:** {cfg.backend.architecture}",
        f"- **API style:** {api_style}",
        f"- **API capabilities:** {', '.join(api_caps) or 'none'}",
        "",
        "## Database (HARD)",
        f"- **Source:** {cfg.database.source}"
        + (f" (`{cfg.database.db_project_slug}`)" if cfg.database.source == "attach_existing" else ""),
        f"- **Engine:** {contract.engine if contract else cfg.database.engine}",
        f"- **Normalization:** {contract.normalization if contract else cfg.database.normalization}"
        f" · **Primary key:** {contract.primary_key if contract else cfg.database.primary_key}",
        f"- **Features:** timestamps={cfg.database.timestamps}, soft_deletes={cfg.database.soft_deletes}, "
        f"audit_logs={audit_logs}, seed_data={cfg.database.seed_data}, "
        f"rollback_migrations={cfg.database.rollback_migrations}",
    ]
    if contract is not None:
        lines.append(
            "- **Schema authority:** `db/db_contract.json` is authoritative. Bind data models, SQL, "
            "and API routes 1:1 to its tables/columns; do NOT invent or rename tables."
        )
    lines += [
        f"- **Tables exposed as CRUD API:** {', '.join(f'`{t}`' for t in exposed) or '(derive from brief)'}",
        "",
        "## Authentication (HARD)",
        f"- **Auth mode:** `{factory_auth}` (studio choice: {cfg.auth.mode})",
        f"- **Registration:** {cfg.auth.registration}",
        f"- **Roles:** {', '.join(f'`{r}`' for r in roles) or '(none)'}",
        f"- **Security controls:** {', '.join(security) or 'none'}",
        "",
        "## Frontend",
        f"- **Tier:** {cfg.frontend.tier}",
        f"- **Theme:** preset={cfg.frontend.theme_preset}, surface={cfg.frontend.surface_style}, "
        f"corners={cfg.frontend.corner_style}, theme_switcher={cfg.frontend.theme_switcher}",
        f"- **Public pages:** {', '.join(f'`{p}`' for p in public_pages) or '(none)'}",
        f"- **Admin dashboard:** "
        + (
            f"enabled — modules: {', '.join(f'`{m}`' for m in admin_modules)}; "
            f"tables: {', '.join(f'`{t}`' for t in admin_tables) or '(all exposed)'}"
            if admin_enabled
            else "disabled"
        ),
        f"- **Vault packs:** {', '.join(f'`{s}`' for s in vault) or '(none)'}",
        "",
        "## Verification & Delivery",
        f"- **Tests:** {cfg.verification.test_depth}",
        f"- **Security review depth:** {cfg.verification.review_depth}",
        f"- **Approval gate:** {cfg.verification.gate_mode}",
        f"- **Deploy target:** {cfg.verification.deploy_target}",
    ]
    if prompt.strip():
        lines += ["", "## User Brief", prompt.strip()]

    blocking = [i for i in issues if i.severity == "block"]
    if blocking:
        lines += ["", "## Unresolved Blockers"] + [f"- {i.message}" for i in blocking]

    markdown = "\n".join(lines) + "\n"
    return FsCompiledBrief(
        markdown=markdown,
        factory_auth_mode=factory_auth,
        vault_slugs=vault,
        admin_enabled=admin_enabled,
        exposed_tables=exposed,
        issues=issues,
        token_estimate=max(1, len(markdown) // 4),
    )


_DB_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,80}$")
_FS_CONFIG_REL = ".factory/fullstack_config.json"


def save_run_fullstack_config(
    ws_root: Path,
    cfg: FullStackStudioConfig,
    compiled: FsCompiledBrief,
) -> Path:
    """Persist Full-Stack Studio config + compiled brief inside ``ws_root/.factory/``."""
    from factory.tools.workspace import WorkspaceTool

    ws = WorkspaceTool(ws_root)
    payload = {
        "schema_version": cfg.schema_version,
        "config": cfg.model_dump(mode="json"),
        "compiled": compiled.model_dump(mode="json"),
    }
    written = ws.write_text(_FS_CONFIG_REL, json.dumps(payload, indent=2))
    return written.absolute_path


def load_run_fullstack_config(
    ws_root: Path,
) -> tuple[FullStackStudioConfig, FsCompiledBrief] | None:
    """Load persisted Full-Stack Studio config + compiled brief if present."""
    cfg_path = ws_root / ".factory" / "fullstack_config.json"
    if not cfg_path.is_file():
        return None
    try:
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg = FullStackStudioConfig.model_validate(raw["config"])
        compiled = FsCompiledBrief.model_validate(raw["compiled"])
        return cfg, compiled
    except Exception:
        return None


def _db_project_dir(workspaces_dir: Path, slug: str) -> Path | None:
    clean = (slug or "").strip().lower()
    if not _DB_SLUG_RE.match(clean):
        return None
    db_root = (Path(workspaces_dir) / "_databases").resolve()
    cand = (db_root / clean).resolve()
    if not cand.is_relative_to(db_root) or not cand.is_dir():
        return None
    return cand


def load_db_studio_contract(workspaces_dir: Path, slug: str) -> DbContract | None:
    """Load canonical ``db_contract.json`` from a Database Studio project."""
    proj = _db_project_dir(workspaces_dir, slug)
    if proj is None:
        return None
    contract_path = proj / "db_contract.json"
    if not contract_path.is_file():
        return None
    try:
        return DbContract.model_validate_json(contract_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def attach_db_studio_bundle(
    workspaces_dir: Path,
    slug: str,
    ws_root: Path,
) -> DbContract:
    """Copy verified Database Studio bundle files safely into ``ws_root/db/``."""
    from factory.tools.workspace import WorkspaceTool

    proj = _db_project_dir(workspaces_dir, slug)
    if proj is None:
        raise FileNotFoundError(f"Database Studio project '{slug}' not found.")
    contract = load_db_studio_contract(workspaces_dir, slug)
    if contract is None:
        raise FileNotFoundError(f"Database Studio project '{slug}' has no valid db_contract.json.")

    ws = WorkspaceTool(ws_root)
    for src in sorted(proj.rglob("*")):
        if not src.is_file() or src.is_symlink():
            continue
        rel = src.relative_to(proj).as_posix()
        if rel == "_meta.json" or rel.startswith("."):
            continue
        if not (
            rel == "db_contract.json"
            or rel.endswith((".sql", ".js", ".mmd", ".md"))
        ):
            continue
        try:
            content = src.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        ws.write_text(f"db/{rel}", content)
    return contract
