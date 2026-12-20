/**
 * Database Studio API client (Phase DB-3).
 */

import { API_BASE, LlmOverrides, LlmProviderOption } from "./api";

export type DbMode = "new" | "audit_upgrade";
export type DbEngine = "mysql" | "postgresql" | "sqlite" | "mariadb" | "sqlserver" | "mongodb";
export type DbDomainPreset =
  | "car_dealership"
  | "ecommerce"
  | "saas_multitenant"
  | "booking_clinic"
  | "restaurant_pos"
  | "education_lms"
  | "inventory_warehouse"
  | "custom";
export type DbNormalization = "3nf" | "bcnf" | "star_analytics";
export type DbPrimaryKey = "bigint_auto" | "uuid_v7" | "ulid";
export type DbAuthMode = "none" | "admin_only" | "rbac_full" | "multi_tenant";
export type DbSeedMode = "none" | "minimal" | "realistic";
export type DbExportFormat = "sql_only" | "sqlalchemy" | "prisma" | "laravel_php" | "docker_compose";

export interface DbFeatureFlags {
  timestamps: boolean;
  soft_deletes: boolean;
  audit_logs: boolean;
  audit_triggers: boolean;
  fulltext_indexes: boolean;
  strict_constraints: boolean;
  views_and_reports: boolean;
}

export interface DatabaseStudioConfig {
  schema_version: 1;
  mode: DbMode;
  engine: DbEngine;
  domain_preset: DbDomainPreset;
  normalization: DbNormalization;
  primary_key: DbPrimaryKey;
  auth_mode: DbAuthMode;
  seed_mode: DbSeedMode;
  export_format: DbExportFormat;
  features: DbFeatureFlags;
  locked_fields: string[];
  delegated_fields: string[];
}

export interface DbClarifyingQuestion {
  id: string;
  key?: string | null;
  question: string;
  why: string;
  options: string[];
  recommended: string | null;
}

export interface DbProposedEntity {
  name: string;
  purpose: string;
  key_columns: string[];
}

export interface DbAnalyzeResponse {
  is_sufficient: boolean;
  readiness_score: number;
  understanding: string;
  recommended_engine: DbEngine;
  recommended_approach: string;
  proposed_entities: DbProposedEntity[];
  missing_details: string[];
  questions: DbClarifyingQuestion[];
  refined_specification: string;
  detected_preset: DbDomainPreset;
  detected_confidence: number;
}

export interface DbContractColumn {
  name: string;
  data_type: string;
  nullable: boolean;
  primary_key: boolean;
  unique: boolean;
  foreign_key: string | null;
  default: string | null;
}

export interface DbContractTable {
  name: string;
  purpose: string;
  columns: DbContractColumn[];
  indexes: string[];
}

export interface DbContract {
  schema_version: 1;
  project_slug: string;
  engine: DbEngine;
  domain_preset: DbDomainPreset;
  normalization: DbNormalization;
  primary_key: DbPrimaryKey;
  auth_mode: DbAuthMode;
  auth_tables: string[];
  tables: DbContractTable[];
  seed_summary: string;
  schema_sql_path: string;
  seed_sql_path: string;
  migration_up_path: string;
  migration_down_path: string;
}

export interface DbAuditIssue {
  severity: "critical" | "high" | "medium" | "low" | "info";
  category: string;
  table: string | null;
  title: string;
  description: string;
  recommendation: string;
}

export interface DbGeneratedFile {
  path: string;
  content: string;
}

export interface DbVerificationResult {
  engine: DbEngine;
  execution_mode: "live_mysql" | "live_sqlite" | "static_linter";
  passed: boolean;
  schema_ok: boolean;
  seed_ok: boolean;
  rollback_ok: boolean;
  tables_created: number;
  rows_seeded: number;
  errors: string[];
  warnings: string[];
  repair_attempts: number;
}

export interface DbProjectSummary {
  slug: string;
  engine: DbEngine;
  mode: DbMode;
  domain_preset: DbDomainPreset;
  table_count: number;
  verified: boolean;
  created_at: string;
  summary: string;
}

export interface DbProjectDetail extends DbProjectSummary {
  prompt: string;
  config: DatabaseStudioConfig;
  contract: DbContract;
  verification: DbVerificationResult | null;
  audit_issues: DbAuditIssue[];
  files: DbGeneratedFile[];
}

export interface DbRegistry {
  schema_version: number;
  engines: Record<
    DbEngine,
    {
      label: string;
      dialect_notes: string;
      supports_live_verification: boolean;
      docker_image: string | null;
      default_port: number | null;
    }
  >;
  presets: Record<
    DbDomainPreset,
    {
      id: DbDomainPreset;
      label: string;
      icon: string;
      blurb: string;
      default_auth: DbAuthMode;
      default_features: Partial<DbFeatureFlags>;
      recommended_entities: string[];
    }
  >;
}

function buildHeaders(overrides?: LlmOverrides): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (overrides?.apiKey?.trim()) headers["X-LLM-API-Key"] = overrides.apiKey.trim();
  if (overrides?.model?.trim()) headers["X-LLM-Model"] = overrides.model.trim();
  if (overrides?.baseUrl?.trim()) headers["X-LLM-Base-URL"] = overrides.baseUrl.trim();
  return headers;
}

async function dbRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: init?.credentials ?? "include",
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.detail)) {
        detail = body.detail.map((d: { msg?: string }) => d.msg).join("; ");
      } else if (body?.detail?.message) {
        detail = body.detail.message;
      }
    } catch {
      // ignore non-JSON
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function getDbRegistry(): Promise<DbRegistry> {
  return dbRequest<DbRegistry>("/databases/registry");
}

export function listDatabaseProjects(): Promise<DbProjectSummary[]> {
  return dbRequest<DbProjectSummary[]>("/databases");
}

export function getDatabaseProject(slug: string): Promise<DbProjectDetail> {
  return dbRequest<DbProjectDetail>(`/databases/${encodeURIComponent(slug)}`);
}

export function deleteDatabaseProject(slug: string): Promise<void> {
  return dbRequest<void>(`/databases/${encodeURIComponent(slug)}`, { method: "DELETE" });
}

export function downloadDatabaseZipUrl(slug: string): string {
  return `${API_BASE}/databases/${encodeURIComponent(slug)}/download`;
}

export function analyzeDatabaseRequest(
  payload: {
    project_slug: string;
    prompt: string;
    config: DatabaseStudioConfig;
    answers?: Record<string, string>;
    existing_schema?: string | null;
  },
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<DbAnalyzeResponse> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return dbRequest<DbAnalyzeResponse>(`/databases/analyze${q}`, {
    method: "POST",
    headers: buildHeaders(overrides),
    body: JSON.stringify(payload),
  });
}

export function generateDatabaseProject(
  payload: {
    project_slug: string;
    prompt: string;
    config: DatabaseStudioConfig;
    answers?: Record<string, string>;
    existing_schema?: string | null;
  },
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<DbProjectDetail> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return dbRequest<DbProjectDetail>(`/databases/generate${q}`, {
    method: "POST",
    headers: buildHeaders(overrides),
    body: JSON.stringify(payload),
  });
}

export function createDefaultDbConfig(): DatabaseStudioConfig {
  return {
    schema_version: 1,
    mode: "new",
    engine: "mysql",
    domain_preset: "custom",
    normalization: "3nf",
    primary_key: "bigint_auto",
    auth_mode: "none",
    seed_mode: "realistic",
    export_format: "docker_compose",
    features: {
      timestamps: true,
      soft_deletes: false,
      audit_logs: false,
      audit_triggers: false,
      fulltext_indexes: false,
      strict_constraints: true,
      views_and_reports: false,
    },
    locked_fields: [],
    delegated_fields: [],
  };
}
