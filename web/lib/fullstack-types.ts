/**
 * Full-Stack Studio TypeScript contracts (Phase FS-4).
 * Strict 1:1 parity with `src/factory/schemas/fullstack_studio.py` (snake_case wire format).
 */

import type { PromptAnalysis, RunSummary } from "./api";
import type { DbContract } from "./db-api";

export type FsArchetype =
  | "ecommerce"
  | "car_dealership"
  | "saas_multitenant"
  | "restaurant_booking"
  | "clinic_booking"
  | "real_estate"
  | "education_lms"
  | "fitness_portal"
  | "inventory_erp"
  | "custom";

export type FsBackendStack = "fastapi" | "php_pdo" | "node_ts" | "java_spring";
export type FsArchitecturePattern = "layered" | "modular_monolith" | "hexagonal";
export type FsApiStyle = "rest_openapi" | "rest_server_rendered";
export type FsFrontendTier = "vanilla_vault" | "react_next";
export type FsDbSource = "attach_existing" | "generate_inline";
export type FsDbEngine = "mysql" | "postgresql" | "sqlite" | "mariadb";
export type FsNormalization = "3nf" | "2nf";
export type FsPrimaryKey = "bigint_auto" | "uuid_v7";
export type FsAuthMode =
  | "rbac_full"
  | "admin_only"
  | "multi_tenant"
  | "api_key"
  | "managed"
  | "none";
export type FsRegistration = "open" | "admin_created" | "invite_only";
export type FsTestDepth = "smoke" | "standard" | "comprehensive";
export type FsReviewDepth = "quick" | "standard" | "deep";
export type FsGateMode = "human" | "smart_policy";
export type FsDeployTarget = "docker_turnkey" | "docker_nginx" | "cloud_guide";
export type FsSeverity = "repair" | "block" | "info";
export type FsPublicPage =
  | "home"
  | "catalog"
  | "detail"
  | "booking_form"
  | "login_register"
  | "profile"
  | "about"
  | "contact"
  | "legal";
export type FsAdminModule =
  | "admin_shell"
  | "entity_crud"
  | "kpi_cards"
  | "user_role_manager"
  | "audit_log_viewer"
  | "csv_export";
export type FsSurfaceStyle = "glass" | "flat" | "elevated" | "bordered";
export type FsCornerStyle = "sharp" | "balanced" | "rounded";
export type FsThemePreset =
  | "auto"
  | "nebula-glass"
  | "arctic-saas"
  | "emerald-studio"
  | "warm-editorial"
  | "sunset-coral"
  | "ocean-enterprise"
  | "cyber-neon"
  | "minimal-mono";

export interface FsBackendConfig {
  stack: FsBackendStack;
  architecture: FsArchitecturePattern;
  api_style: FsApiStyle;
  pagination: boolean;
  search_filtering: boolean;
  sorting: boolean;
  structured_errors: boolean;
  healthcheck: boolean;
  seed_cli: boolean;
}

export interface FsDatabaseConfig {
  source: FsDbSource;
  db_project_slug: string;
  engine: FsDbEngine;
  normalization: FsNormalization;
  primary_key: FsPrimaryKey;
  timestamps: boolean;
  soft_deletes: boolean;
  audit_logs: boolean;
  seed_data: boolean;
  rollback_migrations: boolean;
}

export interface FsAuthConfig {
  mode: FsAuthMode;
  registration: FsRegistration;
  roles: string[];
  argon2id: boolean;
  secure_cookies: boolean;
  csrf: boolean;
  rate_limiting: boolean;
  password_reset: boolean;
  strict_cors: boolean;
}

export interface FsFrontendConfig {
  tier: FsFrontendTier;
  theme_preset: FsThemePreset;
  surface_style: FsSurfaceStyle;
  corner_style: FsCornerStyle;
  theme_switcher: boolean;
  public_pages: FsPublicPage[];
  admin_modules: FsAdminModule[];
}

export interface FsVerificationConfig {
  test_depth: FsTestDepth;
  review_depth: FsReviewDepth;
  gate_mode: FsGateMode;
  deploy_target: FsDeployTarget;
}

export interface FsEntitySelection {
  table: string;
  expose_api: boolean;
  in_admin: boolean;
}

export interface FullStackStudioConfig {
  schema_version: 1;
  project_name: string;
  archetype: FsArchetype;
  backend: FsBackendConfig;
  database: FsDatabaseConfig;
  auth: FsAuthConfig;
  frontend: FsFrontendConfig;
  verification: FsVerificationConfig;
  entities: FsEntitySelection[];
  locked_fields: string[];
  delegated_fields: string[];
}

export interface FsIssue {
  code: string;
  severity: FsSeverity;
  path: string;
  message: string;
}

export interface FsCompiledBrief {
  markdown: string;
  factory_auth_mode: string;
  vault_slugs: string[];
  admin_enabled: boolean;
  exposed_tables: string[];
  issues: FsIssue[];
  token_estimate: number;
}

export interface FsArchetypeMeta {
  label: string;
  description: string;
  db_preset: string;
  roles: string[];
  public_pages: FsPublicPage[];
  admin_modules: FsAdminModule[];
  recommended_entities: string[];
}

export interface FsStackMeta {
  label: string;
  language: string;
  test_runner: string;
  auth_templates: boolean;
  notes: string;
}

export interface FsRegistry {
  schema_version: number;
  backend_stacks: Record<FsBackendStack, FsStackMeta>;
  archetypes: Record<FsArchetype, FsArchetypeMeta>;
  vault_packs: Record<string, string>;
}

export interface FullStackAnalyzeResponse extends PromptAnalysis {
  detected_archetype: FsArchetype;
  detected_confidence: number;
  compiled: FsCompiledBrief;
  attached_contract: DbContract | null;
}

export interface FullStackBuildResponse {
  run: RunSummary;
  compiled: FsCompiledBrief;
}

export function createDefaultFullStackConfig(
  archetype: FsArchetype = "custom",
  registry?: FsRegistry | null
): FullStackStudioConfig {
  const meta = registry?.archetypes?.[archetype];
  return {
    schema_version: 1,
    project_name: "my-fullstack-app",
    archetype,
    backend: {
      stack: "fastapi",
      architecture: "layered",
      api_style: "rest_openapi",
      pagination: true,
      search_filtering: true,
      sorting: true,
      structured_errors: true,
      healthcheck: true,
      seed_cli: true,
    },
    database: {
      source: "generate_inline",
      db_project_slug: "",
      engine: "mysql",
      normalization: "3nf",
      primary_key: "bigint_auto",
      timestamps: true,
      soft_deletes: false,
      audit_logs: archetype === "saas_multitenant",
      seed_data: true,
      rollback_migrations: true,
    },
    auth: {
      mode: archetype === "saas_multitenant" ? "multi_tenant" : "rbac_full",
      registration: "open",
      roles: meta ? [...meta.roles] : ["user", "admin"],
      argon2id: true,
      secure_cookies: true,
      csrf: true,
      rate_limiting: true,
      password_reset: true,
      strict_cors: true,
    },
    frontend: {
      tier: "vanilla_vault",
      theme_preset: "auto",
      surface_style: "glass",
      corner_style: "balanced",
      theme_switcher: true,
      public_pages: meta ? [...meta.public_pages] : ["home", "catalog", "login_register"],
      admin_modules: meta
        ? [...meta.admin_modules]
        : ["admin_shell", "entity_crud", "kpi_cards"],
    },
    verification: {
      test_depth: "standard",
      review_depth: "standard",
      gate_mode: "human",
      deploy_target: "docker_turnkey",
    },
    entities: meta
      ? meta.recommended_entities.map((table) => ({ table, expose_api: true, in_admin: true }))
      : [],
    locked_fields: [],
    delegated_fields: [],
  };
}
