import type { StudioAnalysis, WebsiteStudioConfig } from "./studio-types";

export type RunMode = "build_new" | "ingest_existing";
export type LlmProviderOption =
  | ""
  | "gemini"
  | "openai"
  | "anthropic"
  | "ollama"
  | "openrouter"
  | "fake";

export interface LlmOverrides {
  apiKey?: string;
  model?: string;
  baseUrl?: string;
}

function buildLlmHeaders(overrides?: LlmOverrides): Record<string, string> {
  const headers: Record<string, string> = {};
  if (overrides?.apiKey?.trim()) headers["X-LLM-API-Key"] = overrides.apiKey.trim();
  if (overrides?.model?.trim()) headers["X-LLM-Model"] = overrides.model.trim();
  if (overrides?.baseUrl?.trim()) headers["X-LLM-Base-URL"] = overrides.baseUrl.trim();
  return headers;
}
export type RunStatus =
  | "pending"
  | "running"
  | "awaiting_approval"
  | "completed"
  | "failed"
  | "cancelled";
export type TaskStatus = "pending" | "running" | "completed" | "failed" | "skipped";
export type GateDecisionType = "approved" | "rejected" | "changes_requested";

export interface HealthStatus {
  status: "ok" | "degraded";
  db: "ok" | "error";
}

export interface RunSummary {
  id: string;
  project_name: string;
  prompt: string;
  mode: RunMode;
  workspace_profile?: string | null;
  source_path: string | null;
  target_dir?: string | null;
  status: RunStatus;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: string;
  created_at: string;
  updated_at: string;
}

export interface TaskItem {
  id: string;
  run_id: string;
  agent_role: string;
  title: string;
  description: string;
  sequence: number;
  status: TaskStatus;
  result_summary: string | null;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface ArtifactItem {
  id: string;
  run_id: string;
  task_id: string | null;
  name: string;
  artifact_type: string;
  version: number;
  path: string;
  content_sha256: string;
  size_bytes: number;
  created_at: string;
}

export interface ArtifactContent extends ArtifactItem {
  content: string;
}

export interface GateDecisionItem {
  id: string;
  run_id: string;
  task_id: string | null;
  gate_name: string;
  decision: GateDecisionType;
  comment: string | null;
  decided_by: string;
  created_at: string;
}

export interface RunDetail extends RunSummary {
  tasks: TaskItem[];
  artifacts: ArtifactItem[];
  gate_decisions: GateDecisionItem[];
}

export interface TestSuiteVerdict {
  verdict: "passed" | "failed" | "not_run" | string;
  passed: boolean;
  exit_code: number;
  command: string;
  duration_seconds: number;
  timed_out: boolean;
  skipped: boolean;
  not_run_reason: string | null;
  summary: string;
  passed_count: number;
  failed_count: number;
  error_count: number;
  skipped_count: number;
  isolated: boolean;
  output: string;
}

export interface DiffLineItem {
  line_type: "add" | "del" | "context" | string;
  marker: string;
  old_lineno: number | null;
  new_lineno: number | null;
  content: string;
}

export interface DiffHunkItem {
  header: string;
  old_start: number;
  old_count: number;
  new_start: number;
  new_count: number;
  lines: DiffLineItem[];
}

export interface DiffFileItem {
  path: string;
  status: "modified" | "added" | "deleted" | string;
  additions: number;
  deletions: number;
  is_test: boolean;
  patch: string;
  hunks: DiffHunkItem[];
}

export interface RunDiff {
  run_id: string;
  mode: RunMode;
  has_working_copy: boolean;
  baseline_commit: string | null;
  working_commit: string | null;
  original_unchanged: boolean;
  verification_status: "passed" | "failed" | "not_run" | "not_applied" | string;
  repair_attempts: number;
  max_repair_attempts: number;
  test_report_artifact_id: string | null;
  baseline_test: TestSuiteVerdict | null;
  final_test: TestSuiteVerdict | null;
  error: string | null;
  files: DiffFileItem[];
  total_additions: number;
  total_deletions: number;
  any_test_files_changed: boolean;
  patch: string;
  truncated: boolean;
}

export interface ClarifyingQuestion {
  id: string;
  key?: string | null;
  question: string;
  why: string;
  options: string[];
  recommended: string | null;
}

export interface StackRecommendation {
  app_type: string;
  architecture_tier: string;
  frontend: string;
  backend: string;
  database: string;
  auth_mode?: string;
}

export interface PromptAnalysis {
  is_sufficient: boolean;
  readiness_score: number;
  understanding: string;
  recommended_approach: string;
  stack: StackRecommendation;
  missing_details: string[];
  questions: ClarifyingQuestion[];
  refined_prompt: string;
  repo_scanned: boolean;
  studio?: StudioAnalysis | null;
}

export interface BrowseSourceEntry {
  name: string;
  path: string;
  has_source_subdir: boolean;
}

export interface RunFilesResponse {
  run_id: string;
  workspace_path: string;
  files: { path: string; content: string }[];
  truncated: boolean;
}

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: init?.credentials ?? "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.detail)) {
        detail = body.detail.map((d: { msg?: string }) => d.msg).join("; ");
      } else if (body?.detail && typeof body.detail === "object") {
        const d = body.detail as { message?: string; code?: string; issues?: Array<{ message?: string }> };
        if (d.message) detail = d.message;
        else if (Array.isArray(d.issues) && d.issues.length > 0) {
          detail = d.issues.map((i) => i.message || "").filter(Boolean).join("; ");
        } else if (d.code) detail = d.code;
      }
    } catch {
      // ignore non-JSON error body
    }
    if (typeof window !== "undefined" && (res.status === 401 || res.status === 403)) {
      window.dispatchEvent(
        new CustomEvent("factory:auth-error", { detail: { status: res.status, detail } })
      );
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function getHealth(): Promise<HealthStatus> {
  return request<HealthStatus>("/health");
}

export function listRuns(workspaceProfile?: string): Promise<RunSummary[]> {
  const q = workspaceProfile ? `?workspace_profile=${encodeURIComponent(workspaceProfile)}` : "";
  return request<RunSummary[]>(`/runs${q}`);
}

export function getRun(runId: string): Promise<RunDetail> {
  return request<RunDetail>(`/runs/${runId}`);
}

export type SurfaceStyle = "glass" | "flat" | "elevated" | "bordered";
export type CornerStyle = "sharp" | "balanced" | "rounded";

export interface ThemeConfig {
  preset: string;
  surface_style?: SurfaceStyle | null;
  corner_style?: CornerStyle | null;
  primary_color?: string | null;
  accent_color?: string | null;
}

export interface ThemePresetInfo {
  id: string;
  name: string;
  tagline: string;
  default_mode: "dark" | "light";
  best_for: string;
  default_surface: SurfaceStyle;
  default_corners: CornerStyle;
  swatches: string[];
}

export function listThemePresets(): Promise<ThemePresetInfo[]> {
  return request<ThemePresetInfo[]>("/vault/themes");
}

export function createRun(payload: {
  project_name: string;
  prompt: string;
  mode: RunMode;
  workspace_profile?: string | null;
  source_path?: string | null;
  target_dir?: string | null;
  theme_config?: ThemeConfig | null;
  studio_config?: WebsiteStudioConfig | null;
}): Promise<RunSummary> {
  return request<RunSummary>("/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function startRun(
  runId: string,
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<RunSummary> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<RunSummary>(`/runs/${runId}/start${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
  });
}

export function resumeRun(
  runId: string,
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<RunSummary> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<RunSummary>(`/runs/${runId}/resume${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
  });
}

export function deleteRun(runId: string): Promise<void> {
  return request<void>(`/runs/${runId}`, { method: "DELETE" });
}

export function submitGateDecision(
  runId: string,
  payload: {
    gate_name: string;
    decision: GateDecisionType;
    comment?: string | null;
    decided_by?: string;
  }
): Promise<GateDecisionItem> {
  return request<GateDecisionItem>(`/runs/${runId}/gates`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getArtifactContent(runId: string, artifactId: string): Promise<ArtifactContent> {
  return request<ArtifactContent>(`/runs/${runId}/artifacts/${artifactId}/content`);
}

export function downloadWorkspaceUrl(runId: string): string {
  return `${API_BASE}/runs/${runId}/download`;
}

export function gateNameForMode(mode: RunMode): string {
  return mode === "ingest_existing" ? "gap_review" : "design_review";
}

export function applyApprovedFixes(
  runId: string,
  provider?: LlmProviderOption,
  scopeFiles?: string[] | null,
  overrides?: LlmOverrides
): Promise<RunSummary> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<RunSummary>(`/runs/${runId}/apply${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify(scopeFiles ? { scope_files: scopeFiles } : {}),
  });
}

export function getRunDiff(runId: string): Promise<RunDiff> {
  return request<RunDiff>(`/runs/${runId}/diff`);
}

export function analyzePrompt(
  payload: {
    project_name: string;
    prompt: string;
    mode: RunMode;
    source_path?: string | null;
    answers?: Record<string, string>;
    studio_config?: WebsiteStudioConfig | null;
  },
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<PromptAnalysis> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<PromptAnalysis>(`/runs/analyze${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify(payload),
  });
}

export function uploadSourceFolder(payload: {
  folder_name: string;
  files: { path: string; content: string }[];
}): Promise<{ source_path: string; file_count: number; skipped_count: number }> {
  return request(`/runs/upload-source`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function browseSources(): Promise<BrowseSourceEntry[]> {
  return request<BrowseSourceEntry[]>("/runs/browse-sources");
}

export function getRunFiles(runId: string): Promise<RunFilesResponse> {
  return request<RunFilesResponse>(`/runs/${runId}/files`);
}

export interface GitHubPushPayload {
  repo_url: string;
  branch?: string;
  token?: string;
  force?: boolean;
}

export interface GitHubPushResult {
  success: boolean;
  repo_url: string;
  branch: string;
  commit_hash: string;
  message: string;
}

export function pushToGitHub(
  runId: string,
  payload: GitHubPushPayload
): Promise<GitHubPushResult> {
  return request<GitHubPushResult>(`/runs/${runId}/push-github`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface PreviewStatus {
  available: boolean;
  entry_path: string | null;
}

export function getPreviewStatus(runId: string): Promise<PreviewStatus> {
  return request<PreviewStatus>(`/runs/${runId}/preview-status`);
}

export function getPreviewUrl(runId: string): string {
  return `${API_BASE}/runs/${runId}/preview/`;
}

export interface CheckpointItem {
  hash: string;
  short_hash: string;
  message: string;
  timestamp: string | null;
  is_current: boolean;
}

export interface CheckpointsResponse {
  run_id: string;
  checkpoints: CheckpointItem[];
}

export function getRunCheckpoints(runId: string): Promise<CheckpointsResponse> {
  return request<CheckpointsResponse>(`/runs/${runId}/checkpoints`);
}

export interface RollbackPayload {
  task_id?: string;
  commit_hash?: string;
}

export interface RollbackResult {
  success: boolean;
  run_id: string;
  target_task_id: string | null;
  commit_hash: string;
  rolled_back_tasks_count: number;
  message: string;
}

export function rollbackRun(
  runId: string,
  payload: RollbackPayload
): Promise<RollbackResult> {
  return request<RollbackResult>(`/runs/${runId}/rollback`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface ScreenshotAttachment {
  filename: string;
  mime_type: string;
  data_base64: string;
}

export function iterateRun(
  runId: string,
  instruction: string,
  provider?: LlmProviderOption,
  targetFiles?: string[] | null,
  overrides?: LlmOverrides,
  screenshots?: ScreenshotAttachment[] | null
): Promise<RunSummary> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<RunSummary>(`/runs/${runId}/iterate${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify({
      instruction,
      target_files: targetFiles && targetFiles.length > 0 ? targetFiles : null,
      screenshots: screenshots && screenshots.length > 0 ? screenshots : null,
    }),
  });
}

export type InspectionScope = "full_file" | "partial_snippet";

export interface StaticDiagnostic {
  tool: string;
  severity: "error" | "warning" | "info";
  line: number | null;
  message: string;
}

export interface InspectionFinding {
  category:
    | "syntax_bug"
    | "security"
    | "alignment_formatting"
    | "performance"
    | "maintainability";
  severity: "critical" | "high" | "medium" | "low" | "info";
  line: number | null;
  title: string;
  explanation: string;
  suggestion: string;
}

export interface CodeInspectPayload {
  code: string;
  filename?: string | null;
  language?: string;
  scope?: InspectionScope;
  focus?: string[];
  instruction?: string | null;
  include_rewrite?: boolean;
}

export interface CodeInspectResult {
  detected_language: string;
  specialist_id?: string;
  specialist_name?: string;
  filename: string | null;
  scope: InspectionScope;
  health_score: number;
  summary: string;
  static_diagnostics: StaticDiagnostic[];
  findings: InspectionFinding[];
  upgrade_suggestions: string[];
  improved_code: string;
  rewrite_notes: string;
  unified_diff: string;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: string;
}

export function inspectCode(
  payload: CodeInspectPayload,
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<CodeInspectResult> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<CodeInspectResult>(`/inspect${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify(payload),
  });
}

export interface DockerServiceInfo {
  name: string;
  service: string;
  state: string;
  status: string;
  ports: string[];
  urls: string[];
}

export interface DockerEnvironmentStatus {
  run_id: string;
  project_dir: string;
  compose_project: string;
  docker_available: boolean;
  docker_error: string | null;
  has_dockerfile: boolean;
  has_compose: boolean;
  has_env: boolean;
  running: boolean;
  primary_url: string | null;
  app_port: number | null;
  db_port: number | null;
  services: DockerServiceInfo[];
}

export interface DockerRunSummary {
  run_id: string;
  project_name: string;
  run_status: string;
  mode: string;
  has_dockerfile: boolean;
  has_compose: boolean;
  has_env: boolean;
  running: boolean;
  primary_url: string | null;
  app_port: number | null;
  db_port: number | null;
  service_count: number;
}

export interface DockerOverview {
  docker_available: boolean;
  docker_error: string | null;
  environments: DockerRunSummary[];
}

export interface DockerPrepareResult {
  summary: string;
  stack_detected: string;
  primary_service: string;
  internal_port: number;
  needs_database: boolean;
  generated_files: string[];
  run_instructions: string;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: string;
  status: DockerEnvironmentStatus;
}

export interface DockerActionResult {
  success: boolean;
  message: string;
  output: string;
  status: DockerEnvironmentStatus;
}

export function getDockerOverview(): Promise<DockerOverview> {
  return request<DockerOverview>("/docker/status");
}

export function getRunDockerStatus(runId: string): Promise<DockerEnvironmentStatus> {
  return request<DockerEnvironmentStatus>(`/docker/${runId}/status`);
}

export function prepareDockerEnvironment(
  runId: string,
  instruction: string | null,
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<DockerPrepareResult> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return request<DockerPrepareResult>(`/docker/${runId}/prepare${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify({ instruction: instruction?.trim() || null }),
  });
}

export function startDockerEnvironment(
  runId: string,
  opts: { rebuild?: boolean; app_port?: number | null; db_port?: number | null } = {}
): Promise<DockerActionResult> {
  return request<DockerActionResult>(`/docker/${runId}/up`, {
    method: "POST",
    body: JSON.stringify({
      rebuild: opts.rebuild ?? true,
      app_port: opts.app_port ?? null,
      db_port: opts.db_port ?? null,
    }),
  });
}

export function stopDockerEnvironment(
  runId: string,
  removeVolumes = false
): Promise<DockerActionResult> {
  return request<DockerActionResult>(`/docker/${runId}/down`, {
    method: "POST",
    body: JSON.stringify({ remove_volumes: removeVolumes }),
  });
}

export function getDockerLogs(runId: string, tail = 200): Promise<{ run_id: string; logs: string }> {
  return request<{ run_id: string; logs: string }>(`/docker/${runId}/logs?tail=${tail}`);
}

// ============================================================================
// Universal Code & Asset Vault (Zero-Token Library)
// ============================================================================

export interface VaultEntrySummary {
  id: string;
  name: string;
  slug: string;
  category: string;
  language: string;
  tags?: string[] | null;
  description: string;
  is_builtin: boolean;
  is_active: boolean;
  file_count: number;
  total_bytes: number;
  created_at: string;
  updated_at: string;
}

export interface VaultEntryRead extends VaultEntrySummary {
  interface_contract: string;
  files: Record<string, string>;
}

export interface VaultIngestRequest {
  run_id: string;
  name: string;
  slug: string;
  category: string;
  language: string;
  tags?: string[];
  description: string;
  interface_contract: string;
  include_paths?: string[];
}

export function listVaultEntries(params?: {
  category?: string;
  language?: string;
  active_only?: boolean;
}): Promise<VaultEntrySummary[]> {
  const q = new URLSearchParams();
  if (params?.category) q.set("category", params.category);
  if (params?.language) q.set("language", params.language);
  if (params?.active_only) q.set("active_only", "true");
  const qs = q.toString();
  return request<VaultEntrySummary[]>(`/vault${qs ? `?${qs}` : ""}`);
}

export function getVaultEntry(id: string): Promise<VaultEntryRead> {
  return request<VaultEntryRead>(`/vault/${id}`);
}

export function updateVaultEntry(
  id: string,
  payload: {
    name?: string;
    description?: string;
    interface_contract?: string;
    is_active?: boolean;
  }
): Promise<VaultEntryRead> {
  return request<VaultEntryRead>(`/vault/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteVaultEntry(id: string): Promise<void> {
  return request<void>(`/vault/${id}`, { method: "DELETE" });
}

export function ingestFromRun(payload: VaultIngestRequest): Promise<VaultEntryRead> {
  return request<VaultEntryRead>("/vault/ingest-from-run", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// --- Upgrade K2: Live Execution Telemetry (E1 Tool Audit + E2 Waves + E4 Contract Sync) ---

export interface TelemetrySubtaskItem {
  id: string;
  title: string;
  mode: string;
  files_written: string[];
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: string;
  duration_ms: number;
  summary: string;
}

export interface TelemetryWaveGroup {
  task_id: string;
  agent_role: string;
  subtasks: TelemetrySubtaskItem[];
}

export interface TelemetryToolAuditEntry {
  task_id?: string;
  agent_role?: string;
  subtask_id?: string;
  turn: number;
  tool_name: string;
  path?: string | null;
  ok: boolean;
  error?: string | null;
  bytes_processed: number;
  duration_ms: number;
}

export interface TelemetryContractSync {
  source: string;
  schemas_count: number;
  endpoints_count: number;
  schema_names: string[];
  endpoints: string[];
}

export interface RunTelemetry {
  run_id: string;
  subtask_waves: TelemetryWaveGroup[];
  tool_audit: TelemetryToolAuditEntry[];
  contract_sync: TelemetryContractSync | null;
}

export function getRunTelemetry(runId: string): Promise<RunTelemetry> {
  return request<RunTelemetry>(`/runs/${runId}/telemetry`);
}




