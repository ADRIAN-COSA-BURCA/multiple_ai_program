export interface StageDraft {
  stage_number: number;
  title: string;
  goal: string;
  expected_outputs: string[];
}

export interface ProgrammeStage {
  id: string;
  programme_id: string;
  stage_number: number;
  title: string;
  goal: string;
  expected_outputs: string[];
  gate_checks: Record<string, boolean>;
  auto_gate_evidence?: Record<string, string>;
  git_tag?: string | null;
  tests_passed_count?: number | null;
  baseline_tests_expected?: number | null;
  regression_detected?: boolean;
  regression_warning?: string | null;
  status: string;
  run_id: string | null;
  run_status: string | null;
  summary: string | null;
  approved_by: string | null;
  approved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProgrammeSummary {
  id: string;
  name: string;
  description: string;
  workspace_slug: string;
  status: string;
  total_stages: number;
  approved_stages: number;
  created_at: string;
  updated_at: string;
}

export interface ProgrammeDetail extends ProgrammeSummary {
  master_plan_md: string;
  stages: ProgrammeStage[];
}

export interface StageLaunchResponse {
  stage: ProgrammeStage;
  run_id: string;
  target_dir: string;
  mode: string;
  auto_started?: boolean;
}

export interface StageRollbackResponse {
  programme: ProgrammeDetail;
  rolled_back_to_stage: number;
  git_tag: string | null;
  head_sha: string | null;
  reset_stage_numbers: number[];
}

export interface StageSmokeTestResult {
  passed: boolean;
  stage_id: string | null;
  compose_project: string;
  health_url: string | null;
  http_status: number | null;
  duration_seconds: number;
  services_started: number;
  message: string;
  logs_excerpt: string;
  torn_down: boolean;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (body?.detail?.message) detail = body.detail.message;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export function listProgrammes(): Promise<ProgrammeSummary[]> {
  return req<ProgrammeSummary[]>("/programmes");
}

export function getProgramme(programmeId: string): Promise<ProgrammeDetail> {
  return req<ProgrammeDetail>(`/programmes/${programmeId}`);
}

export function parseStagesPlan(markdown: string): Promise<{ stages: StageDraft[] }> {
  return req<{ stages: StageDraft[] }>("/programmes/parse-plan", {
    method: "POST",
    body: JSON.stringify({ markdown }),
  });
}

export function createProgramme(payload: {
  name: string;
  description: string;
  master_plan_md: string;
  stages: StageDraft[];
}): Promise<ProgrammeDetail> {
  return req<ProgrammeDetail>("/programmes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function addProgrammeStage(
  programmeId: string,
  payload: { title: string; goal: string; expected_outputs: string[] }
): Promise<ProgrammeStage> {
  return req<ProgrammeStage>(`/programmes/${programmeId}/stages`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function launchProgrammeStage(
  programmeId: string,
  stageId: string,
  options?: {
    workspaceProfile?: string;
    autoStart?: boolean;
    provider?: string;
    llmHeaders?: Record<string, string>;
  }
): Promise<StageLaunchResponse> {
  const qs = options?.provider ? `?provider=${encodeURIComponent(options.provider)}` : "";
  return req<StageLaunchResponse>(`/programmes/${programmeId}/stages/${stageId}/launch${qs}`, {
    method: "POST",
    headers: options?.llmHeaders,
    body: JSON.stringify({
      workspace_profile: options?.workspaceProfile ?? "dynamic-web",
      auto_start: options?.autoStart ?? true,
    }),
  });
}

export function rollbackProgrammeToStage(
  programmeId: string,
  stageId: string
): Promise<StageRollbackResponse> {
  return req<StageRollbackResponse>(`/programmes/${programmeId}/stages/${stageId}/rollback`, {
    method: "POST",
  });
}

export interface ProgrammeDossierResponse {
  programme_id: string;
  filename: string;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_cost_usd: string;
  markdown: string;
}

export function runProgrammeStageSmokeTest(
  programmeId: string,
  stageId: string,
  options?: { healthPath?: string; timeoutSeconds?: number }
): Promise<StageSmokeTestResult> {
  return req<StageSmokeTestResult>(`/programmes/${programmeId}/stages/${stageId}/smoke-test`, {
    method: "POST",
    body: JSON.stringify({
      health_path: options?.healthPath ?? "/health",
      timeout_seconds: options?.timeoutSeconds ?? 45,
      keep_running: false,
    }),
  });
}

export function approveProgrammeStage(
  programmeId: string,
  stageId: string,
  payload: { gate_checks: Record<string, boolean>; summary?: string }
): Promise<ProgrammeDetail> {
  return req<ProgrammeDetail>(`/programmes/${programmeId}/stages/${stageId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteProgramme(programmeId: string): Promise<void> {
  return req<void>(`/programmes/${programmeId}`, { method: "DELETE" });
}

export function getProgrammeDossier(programmeId: string): Promise<ProgrammeDossierResponse> {
  return req<ProgrammeDossierResponse>(`/programmes/${programmeId}/dossier`);
}
