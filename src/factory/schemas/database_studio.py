"""Database Studio contracts (Phase DB-1).

Standalone DBA configurator schemas + canonical `DbContract` so future Full-Stack
Dynamic Web App Mode can directly import any verified Database Studio project.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DB_STUDIO_SCHEMA_VERSION = 1

DbMode = Literal["new", "audit_upgrade"]
DbEngine = Literal["mysql", "postgresql", "sqlite", "mariadb", "sqlserver", "mongodb"]
DbDomainPreset = Literal[
    "car_dealership",
    "ecommerce",
    "saas_multitenant",
    "booking_clinic",
    "restaurant_pos",
    "education_lms",
    "inventory_warehouse",
    "custom",
]
DbNormalization = Literal["3nf", "bcnf", "star_analytics"]
DbPrimaryKey = Literal["bigint_auto", "uuid_v7", "ulid"]
DbAuthMode = Literal["none", "admin_only", "rbac_full", "multi_tenant"]
DbSeedMode = Literal["none", "minimal", "realistic"]
DbExportFormat = Literal["sql_only", "sqlalchemy", "prisma", "laravel_php", "docker_compose"]
DbAuditSeverity = Literal["critical", "high", "medium", "low", "info"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DbFeatureFlags(_StrictModel):
    """Toggleable DBA features incorporated into the generated schema."""

    timestamps: bool = True
    soft_deletes: bool = False
    audit_logs: bool = False
    audit_triggers: bool = False
    fulltext_indexes: bool = False
    strict_constraints: bool = True
    views_and_reports: bool = False


class DatabaseStudioConfig(_StrictModel):
    """Full user configuration for a Database Studio analyze / generate / audit call."""

    schema_version: Literal[1] = 1
    mode: DbMode = "new"
    engine: DbEngine = "mysql"
    domain_preset: DbDomainPreset = "custom"
    normalization: DbNormalization = "3nf"
    primary_key: DbPrimaryKey = "bigint_auto"
    auth_mode: DbAuthMode = "none"
    seed_mode: DbSeedMode = "realistic"
    export_format: DbExportFormat = "docker_compose"
    features: DbFeatureFlags = Field(default_factory=DbFeatureFlags)
    locked_fields: list[str] = Field(
        default_factory=list,
        description="Field paths explicitly locked by the user (suppresses duplicate AI questions).",
    )
    delegated_fields: list[str] = Field(
        default_factory=list,
        description="Field paths delegated to AI ('Let AI decide').",
    )


class DbClarifyingQuestion(BaseModel):
    """One DBA pre-flight clarifying question."""

    id: str
    key: str | None = None
    question: str
    why: str
    options: list[str] = Field(default_factory=list)
    recommended: str | None = None


class DbProposedEntity(BaseModel):
    """High-level table preview returned during pre-flight analysis."""

    name: str
    purpose: str
    key_columns: list[str] = Field(default_factory=list)


class DbAnalysisOutput(BaseModel):
    """Structured LLM output for DatabaseAnalystAgent."""

    is_sufficient: bool
    readiness_score: int = Field(ge=0, le=100)
    understanding: str
    recommended_engine: DbEngine
    recommended_approach: str
    proposed_entities: list[DbProposedEntity] = Field(default_factory=list)
    missing_details: list[str] = Field(default_factory=list)
    questions: list[DbClarifyingQuestion] = Field(default_factory=list)
    refined_specification: str


class DbContractColumn(BaseModel):
    name: str
    data_type: str
    nullable: bool = False
    primary_key: bool = False
    unique: bool = False
    foreign_key: str | None = None
    default: str | None = None


class DbContractTable(BaseModel):
    name: str
    purpose: str = ""
    columns: list[DbContractColumn] = Field(default_factory=list)
    indexes: list[str] = Field(default_factory=list)


class DbContract(BaseModel):
    """Canonical machine-readable DB contract saved to `db_contract.json`.

    Consumed directly by Full-Stack Dynamic Web App Mode (PHP / FastAPI / Node / Java)
    so backend models, SQL queries, and API routes match the verified DB 1:1.
    """

    schema_version: Literal[1] = 1
    project_slug: str
    engine: DbEngine
    domain_preset: DbDomainPreset
    normalization: DbNormalization
    primary_key: DbPrimaryKey
    auth_mode: DbAuthMode
    auth_tables: list[str] = Field(default_factory=list)
    tables: list[DbContractTable] = Field(default_factory=list)
    seed_summary: str = ""
    schema_sql_path: str = "schema.sql"
    seed_sql_path: str = "seed.sql"
    migration_up_path: str = "migrations/001_initial_up.sql"
    migration_down_path: str = "migrations/001_initial_down.sql"
    export_format: DbExportFormat = "sql_migrations"
    verified: bool = False
    execution_mode: str = "unverified"
    schema_sha256: str = ""


class DbAuditIssue(BaseModel):
    severity: DbAuditSeverity
    category: str
    table: str | None = None
    title: str
    description: str
    recommendation: str


class DbGeneratedFile(BaseModel):
    path: str = Field(min_length=1, max_length=300)
    content: str


class DbArchitectOutput(BaseModel):
    """Structured LLM output for DatabaseArchitectAgent (new + audit_upgrade)."""

    summary: str
    normalization_notes: str
    erd_mermaid: str
    tables: list[DbContractTable] = Field(default_factory=list)
    auth_tables: list[str] = Field(default_factory=list)
    seed_summary: str = ""
    audit_issues: list[DbAuditIssue] = Field(default_factory=list)
    files: list[DbGeneratedFile] = Field(default_factory=list)


class DbVerificationResult(BaseModel):
    """Deterministic execution result produced by DatabaseVerifier (Phase DB-2)."""

    engine: DbEngine
    execution_mode: Literal["live_mysql", "live_sqlite", "static_linter"]
    passed: bool
    schema_ok: bool = False
    seed_ok: bool = False
    rollback_ok: bool = False
    tables_created: int = 0
    rows_seeded: int = 0
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    repair_attempts: int = 0


class DbProjectSummary(BaseModel):
    slug: str
    engine: DbEngine
    mode: DbMode
    domain_preset: DbDomainPreset
    table_count: int = 0
    verified: bool = False
    created_at: datetime
    summary: str = ""


class DbProjectDetail(DbProjectSummary):
    prompt: str
    config: DatabaseStudioConfig
    contract: DbContract
    verification: DbVerificationResult | None = None
    audit_issues: list[DbAuditIssue] = Field(default_factory=list)
    files: list[DbGeneratedFile] = Field(default_factory=list)
