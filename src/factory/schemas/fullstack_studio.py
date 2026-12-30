"""Full-Stack Studio contracts (Phase FS-1). Wire format is snake_case (matches TS 1:1).

Dedicated configurator for database-backed, authenticated, dynamic web applications.
The config is deliberately flat (no nested generics) so Gemini / OpenAI / Anthropic / Ollama
and the Next.js client stay in lock-step. User-locked paths live in ``locked_fields`` and
AI-delegated paths in ``delegated_fields`` (same convention as Database Studio).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FS_SCHEMA_VERSION = 1

FsArchetype = Literal[
    "ecommerce",
    "car_dealership",
    "saas_multitenant",
    "restaurant_booking",
    "clinic_booking",
    "real_estate",
    "education_lms",
    "fitness_portal",
    "inventory_erp",
    "custom",
]
FsBackendStack = Literal["fastapi", "php_pdo", "node_ts", "java_spring"]
FsArchitecturePattern = Literal["layered", "modular_monolith", "hexagonal"]
FsApiStyle = Literal["rest_openapi", "rest_server_rendered"]
FsFrontendTier = Literal["vanilla_vault", "react_next"]
FsDbSource = Literal["attach_existing", "generate_inline"]
FsDbEngine = Literal["mysql", "postgresql", "sqlite", "mariadb"]
FsNormalization = Literal["3nf", "2nf"]
FsPrimaryKey = Literal["bigint_auto", "uuid_v7"]
FsAuthMode = Literal["rbac_full", "admin_only", "multi_tenant", "api_key", "managed", "none"]
FsRegistration = Literal["open", "admin_created", "invite_only"]
FsTestDepth = Literal["smoke", "standard", "comprehensive"]
FsReviewDepth = Literal["quick", "standard", "deep"]
FsGateMode = Literal["human", "smart_policy"]
FsDeployTarget = Literal["docker_turnkey", "docker_nginx", "cloud_guide"]
FsSeverity = Literal["repair", "block", "info"]
FsPublicPage = Literal[
    "home",
    "catalog",
    "detail",
    "booking_form",
    "login_register",
    "profile",
    "about",
    "contact",
    "legal",
]
FsAdminModule = Literal[
    "admin_shell",
    "entity_crud",
    "kpi_cards",
    "user_role_manager",
    "audit_log_viewer",
    "csv_export",
]
FsSurfaceStyle = Literal["glass", "flat", "elevated", "bordered"]
FsCornerStyle = Literal["sharp", "balanced", "rounded"]
FsThemePreset = Literal[
    "auto",
    "nebula-glass",
    "arctic-saas",
    "emerald-studio",
    "warm-editorial",
    "sunset-coral",
    "ocean-enterprise",
    "cyber-neon",
    "minimal-mono",
]
FsLlmProvider = Literal["", "gemini", "openai", "anthropic", "ollama", "openrouter", "fake"]

# FsAuthMode -> factory AuthMode (agents/auth_modes.py)
FS_AUTH_TO_FACTORY_AUTH: dict[str, str] = {
    "rbac_full": "builtin",
    "multi_tenant": "builtin",
    "admin_only": "admin_only",
    "api_key": "api_key",
    "managed": "managed",
    "none": "none",
}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class FsBackendConfig(_Strict):
    stack: FsBackendStack = "fastapi"
    architecture: FsArchitecturePattern = "layered"
    api_style: FsApiStyle = "rest_openapi"
    pagination: bool = True
    search_filtering: bool = True
    sorting: bool = True
    structured_errors: bool = True
    healthcheck: bool = True
    seed_cli: bool = True


class FsDatabaseConfig(_Strict):
    source: FsDbSource = "generate_inline"
    db_project_slug: str = Field(default="", max_length=120)
    engine: FsDbEngine = "mysql"
    normalization: FsNormalization = "3nf"
    primary_key: FsPrimaryKey = "bigint_auto"
    timestamps: bool = True
    soft_deletes: bool = False
    audit_logs: bool = False
    seed_data: bool = True
    rollback_migrations: bool = True


class FsAuthConfig(_Strict):
    mode: FsAuthMode = "rbac_full"
    registration: FsRegistration = "open"
    roles: list[str] = Field(default_factory=lambda: ["user", "admin"], max_length=12)
    argon2id: bool = True
    secure_cookies: bool = True
    csrf: bool = True
    rate_limiting: bool = True
    password_reset: bool = True
    strict_cors: bool = True


class FsFrontendConfig(_Strict):
    tier: FsFrontendTier = "vanilla_vault"
    theme_preset: FsThemePreset = "auto"
    surface_style: FsSurfaceStyle = "glass"
    corner_style: FsCornerStyle = "balanced"
    theme_switcher: bool = True
    public_pages: list[FsPublicPage] = Field(default_factory=lambda: ["home", "catalog"])
    admin_modules: list[FsAdminModule] = Field(
        default_factory=lambda: ["admin_shell", "entity_crud", "kpi_cards"]
    )


class FsVerificationConfig(_Strict):
    test_depth: FsTestDepth = "standard"
    review_depth: FsReviewDepth = "standard"
    gate_mode: FsGateMode = "human"
    deploy_target: FsDeployTarget = "docker_turnkey"


class FsEntitySelection(_Strict):
    table: str = Field(min_length=1, max_length=120)
    expose_api: bool = True
    in_admin: bool = True


class FullStackStudioConfig(_Strict):
    schema_version: Literal[1] = 1
    project_name: str = Field(default="my-fullstack-app", min_length=1, max_length=120)
    archetype: FsArchetype = "custom"
    backend: FsBackendConfig = Field(default_factory=FsBackendConfig)
    database: FsDatabaseConfig = Field(default_factory=FsDatabaseConfig)
    auth: FsAuthConfig = Field(default_factory=FsAuthConfig)
    frontend: FsFrontendConfig = Field(default_factory=FsFrontendConfig)
    verification: FsVerificationConfig = Field(default_factory=FsVerificationConfig)
    entities: list[FsEntitySelection] = Field(default_factory=list, max_length=60)
    locked_fields: list[str] = Field(
        default_factory=list,
        description="Field paths locked by the user (never re-asked or overridden by AI).",
    )
    delegated_fields: list[str] = Field(
        default_factory=list,
        description="Field paths delegated to AI ('Let AI decide').",
    )


class FsIssue(_Strict):
    code: str
    severity: FsSeverity
    path: str
    message: str


class FsCompiledBrief(_Strict):
    markdown: str
    factory_auth_mode: str = "none"
    vault_slugs: list[str] = Field(default_factory=list)
    admin_enabled: bool = False
    exposed_tables: list[str] = Field(default_factory=list)
    issues: list[FsIssue] = Field(default_factory=list)
    token_estimate: int = 0


class FullStackAnalyzeRequest(_Strict):
    project_name: str = Field(min_length=1, max_length=120)
    prompt: str = Field(min_length=1, max_length=500_000)
    config: FullStackStudioConfig = Field(default_factory=FullStackStudioConfig)
    answers: dict[str, str] = Field(default_factory=dict)


class FullStackBuildRequest(_Strict):
    project_name: str = Field(min_length=1, max_length=120)
    prompt: str = Field(min_length=1, max_length=500_000)
    config: FullStackStudioConfig
    target_dir: str | None = Field(default=None, max_length=300)
    llm_provider: FsLlmProvider = ""
