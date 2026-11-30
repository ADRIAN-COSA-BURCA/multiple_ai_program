"""DatabaseArchitectAgent: Principal DBA & Data Modeler for Database Studio.

Generates verified, production-grade SQL DDL, reversible Up/Down migrations,
FK-ordered seed data, sample queries, Mermaid ER diagrams, Docker Compose,
optional ORM exports, and canonical `db_contract.json` for Full-Stack reuse.
Also audits, fixes, upgrades, and seeds existing uploaded schemas.
"""

from __future__ import annotations

import hashlib

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.schemas.database_studio import (
    DatabaseStudioConfig,
    DbArchitectOutput,
    DbContract,
    DbVerificationResult,
)


def build_db_contract(
    project_slug: str,
    config: DatabaseStudioConfig,
    parsed: DbArchitectOutput,
    *,
    verification: DbVerificationResult | None = None,
) -> DbContract:
    """Build canonical machine-readable `db_contract.json` for Full-Stack Mode reuse."""
    by_path = {f.path.replace("\\", "/").lstrip("/"): f.content for f in parsed.files}
    file_paths = set(by_path.keys())
    mig_up = (
        "migrations/002_upgrade_up.sql"
        if "migrations/002_upgrade_up.sql" in file_paths
        else "migrations/001_initial_up.sql"
    )
    mig_down = (
        "migrations/002_upgrade_down.sql"
        if "migrations/002_upgrade_down.sql" in file_paths
        else "migrations/001_initial_down.sql"
    )
    if config.engine == "mongodb":
        schema_path = "schema.js" if "schema.js" in file_paths else (
            "schema.sql" if "schema.sql" in file_paths else mig_up
        )
        seed_path = "seed.js" if "seed.js" in file_paths else (
            "seed.sql" if "seed.sql" in file_paths else ""
        )
    else:
        schema_path = "schema.sql" if "schema.sql" in file_paths else mig_up
        seed_path = "seed.sql" if "seed.sql" in file_paths else ""

    schema_content = by_path.get(schema_path, "")
    schema_sha256 = hashlib.sha256(schema_content.encode("utf-8")).hexdigest() if schema_content else ""

    return DbContract(
        project_slug=project_slug,
        engine=config.engine,
        domain_preset=config.domain_preset,
        normalization=config.normalization,
        primary_key=config.primary_key,
        auth_mode=config.auth_mode,
        auth_tables=list(parsed.auth_tables),
        tables=list(parsed.tables),
        seed_summary=parsed.seed_summary,
        schema_sql_path=schema_path,
        seed_sql_path=seed_path,
        migration_up_path=mig_up if mig_up in file_paths else "",
        migration_down_path=mig_down if mig_down in file_paths else "",
        export_format=config.export_format,
        verified=bool(verification.passed) if verification is not None else False,
        execution_mode=verification.execution_mode if verification is not None else "unverified",
        schema_sha256=schema_sha256,
    )


def _artifact_type_for_path(path: str) -> ArtifactType:
    low = path.lower()
    if low.endswith(".md"):
        return ArtifactType.MARKDOWN
    if low.endswith(".json"):
        return ArtifactType.JSON
    if low.endswith(".mmd"):
        return ArtifactType.DIAGRAM
    return ArtifactType.CODE


class DatabaseArchitectAgent(BaseAgent[DbArchitectOutput]):
    """Principal DBA & Data Modeler producing runnable SQL, migrations, seeds & ERD."""

    role = AgentRole.DATABASE_ARCHITECT
    output_schema = DbArchitectOutput
    temperature = 0.15
    max_tokens = 32_768
    system_prompt = (
        "You are a Principal Database Architect (20+ years experience across MySQL 8.4, "
        "PostgreSQL 16, SQLite 3, MariaDB 11, SQL Server, and MongoDB).\n"
        "You design clean, normalized, production-grade databases that execute with ZERO syntax "
        "or foreign-key errors on real database engines.\n\n"
        "MANDATORY SQL ENGINEERING LAWS (NON-NEGOTIABLE):\n"
        "1. STRICT TARGET DIALECT: Follow the exact SQL dialect requested:\n"
        "   - MySQL 8.4 / MariaDB 11: ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci "
        "(use utf8mb4_unicode_ci for MariaDB), BIGINT UNSIGNED AUTO_INCREMENT (or CHAR(36) for UUID), "
        "DECIMAL(12,2) for money (NEVER FLOAT/DOUBLE), TIMESTAMP/DATETIME with CURRENT_TIMESTAMP, "
        "backtick-quote reserved words (`order`, `group`, `rank`, `status`, `key`) or avoid them.\n"
        "   - Do NOT use `DELIMITER //` in `schema.sql` unless triggers are explicitly requested; "
        "prefer standard semicolon-terminated statements so standard SQL runners execute cleanly.\n"
        "   - PostgreSQL 16: BIGINT GENERATED ALWAYS AS IDENTITY or UUID DEFAULT gen_random_uuid(), "
        "TIMESTAMPTZ, NUMERIC(12,2), JSONB, GIN indexes.\n"
        "   - SQLite 3: PRAGMA foreign_keys = ON; INTEGER PRIMARY KEY AUTOINCREMENT (or TEXT UUID), "
        "TEXT ISO-8601 timestamps, INTEGER cents or REAL/NUMERIC with CHECK constraints.\n"
        "   - SQL Server: BIGINT IDENTITY(1,1) or UNIQUEIDENTIFIER DEFAULT NEWID(), NVARCHAR for Unicode strings, "
        "DATETIMEOFFSET(0) for timestamps, DECIMAL(12,2) for money, bracket-quote reserved words.\n"
        "   - MongoDB 7: Emit `schema.js` (mongosh createCollection with $jsonSchema + createIndex) "
        "and `seed.js` (insertMany with valid ObjectId references).\n"
        "2. NORMALIZATION & CONSTRAINTS: Honor requested normalization (3NF default), explicit "
        "PRIMARY KEY, UNIQUE, NOT NULL, CHECK constraints, named FOREIGN KEYs with sensible "
        "ON DELETE (RESTRICT/CASCADE/SET NULL) and explicit indexes on EVERY foreign key column.\n"
        "3. REQUESTED FEATURES: Honor EVERY enabled feature in '# Database Studio Configuration':\n"
        "   - timestamps: `created_at` & `updated_at` on every entity table.\n"
        "   - soft_deletes: `deleted_at` nullable column + composite index where helpful.\n"
        "   - audit_logs: `audit_logs` table (actor_id, entity_type, entity_id, action, old_values JSON, "
        "new_values JSON, ip_address, created_at).\n"
        "   - audit_triggers / fulltext_indexes / strict_constraints / views_and_reports: emit corresponding "
        "triggers, FULLTEXT/GIN indexes, CHECK constraints, or reporting VIEWs when enabled.\n"
        "   - auth_mode='admin_only': `admin_users` table (email, password_hash, role, is_active, last_login_at).\n"
        "   - auth_mode='rbac_full': `users`, `roles`, `permissions`, `role_permissions`, `user_roles`, "
        "`user_sessions`, `password_reset_tokens`.\n"
        "   - auth_mode='multi_tenant': `organizations` + `org_id` FK on tenant-scoped tables + RBAC.\n"
        "4. REFERENTIALLY VALID SEED DATA: In `seed.sql`, insert parent rows BEFORE child rows in "
        "strict topological FK order so `seed.sql` executes cleanly with foreign key checks ON. "
        "Use realistic domain data (never 'test1'/'foo'). For password_hash use realistic Argon2id/bcrypt "
        "placeholder hashes.\n"
        "5. CLEAN REVERSIBLE MIGRATIONS: `migrations/001_initial_up.sql` creates all objects; "
        "`migrations/001_initial_down.sql` drops child tables BEFORE parent tables (reverse FK order) "
        "using `DROP TABLE IF EXISTS` so rollback leaves ZERO orphan tables.\n"
        "6. REQUIRED FILES FOR 'new' MODE:\n"
        "   - `schema.sql` (complete standalone DDL — or `schema.js` for MongoDB)\n"
        "   - `migrations/001_initial_up.sql`\n"
        "   - `migrations/001_initial_down.sql`\n"
        "   - `seed.sql` (when seed_mode != 'none')\n"
        "   - `queries.sql` (8-12 realistic production queries with comments explaining index usage)\n"
        "   - `erd.mmd` (valid Mermaid `erDiagram` syntax — no unsupported directives)\n"
        "   - `docker-compose.yml` (ready-to-run local DB mounting schema.sql & seed.sql)\n"
        "   - `README.md` (data dictionary, normalization justification, backup & security notes)\n"
        "   - Optional ORM export if requested (`orm/models.py`, `orm/schema.prisma`, or `orm/laravel_migration.php`).\n"
        "7. REQUIRED FILES FOR 'audit_upgrade' MODE:\n"
        "   - Populate `audit_issues` with concrete severity-ranked findings (missing FKs, missing indexes, "
        "weak types like VARCHAR for prices/dates, 1NF/2NF violations, security flaws).\n"
        "   - Emit `audit_report.md`, `migrations/002_upgrade_up.sql` (safe non-destructive ALTER/CREATE), "
        "`migrations/002_upgrade_down.sql`, `erd.mmd`, and `seed.sql` (if requested).\n"
        "8. STRUCTURED CONTRACT: Always populate `tables` (exact table & column definitions matching "
        "your SQL 1:1) and `auth_tables` so `db_contract.json` can be consumed directly by Full-Stack Mode."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        parts = [
            f"Project Slug: {ctx.project_name}",
            f"Task: {ctx.task_title}",
            "",
            "## Database Specification & Studio Configuration",
            ctx.prompt,
        ]
        if ctx.prior_artifacts.get("existing_schema"):
            parts.extend(
                [
                    "",
                    "## Existing Uploaded Schema / DDL (Audit / Upgrade Mode)",
                    ctx.prior_artifacts["existing_schema"][:40_000],
                ]
            )
        if ctx.prior_artifacts.get("verification_error"):
            parts.extend(
                [
                    "",
                    "## PREVIOUS SQL VERIFICATION FAILED — FIX THESE EXACT ERRORS",
                    ctx.prior_artifacts["verification_error"][:8_000],
                ]
            )
            if ctx.prior_artifacts.get("previous_failed_sql"):
                parts.extend(
                    [
                        "",
                        "## PREVIOUS ATTEMPT'S FAILING FILES (INSPECT & FIX)",
                        ctx.prior_artifacts["previous_failed_sql"][:36_000],
                    ]
                )
            parts.append("Fix every SQL error above and return the complete corrected file set.")
        parts.append("\nGenerate the complete, verified database bundle.")
        return "\n".join(parts)

    def to_result(self, parsed: DbArchitectOutput, usage: LLMUsage) -> AgentResult:
        # Deduplicate paths preserving last entry
        seen: dict[str, ArtifactSpec] = {}
        for f in parsed.files:
            clean_path = f.path.replace("\\", "/").lstrip("/")
            seen[clean_path] = ArtifactSpec(
                name=clean_path,
                path=clean_path,
                artifact_type=_artifact_type_for_path(clean_path),
                content=f.content,
            )
        if parsed.erd_mermaid.strip() and "erd.mmd" not in seen:
            seen["erd.mmd"] = ArtifactSpec(
                name="erd.mmd",
                path="erd.mmd",
                artifact_type=ArtifactType.DIAGRAM,
                content=parsed.erd_mermaid,
            )
        return AgentResult(
            summary=parsed.summary,
            artifacts=list(seen.values()),
            raw_output=parsed.model_dump(),
            usage=usage,
        )
