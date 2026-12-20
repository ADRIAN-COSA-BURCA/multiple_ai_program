import { API_BASE, type LlmOverrides, type LlmProviderOption } from "./api";

export type ProfileSource = "builtin_specialist" | "builtin_role" | "dynamic";
export type ProfileScope = "builtin" | "task" | "project" | "shared";
export type ProfileStatus =
  | "candidate"
  | "validated"
  | "active"
  | "suspended"
  | "deprecated"
  | "retired";
export type DiagnosisCategory = "covered" | "capability_gap" | "ambiguous_input";

export interface ValidationCheck {
  name: string;
  passed: boolean;
  message: string;
}

export interface ValidationEvidence {
  passed: boolean;
  checks: ValidationCheck[];
  summary: string;
}

export interface CapabilityProfileSummary {
  id?: string | null;
  profile_key: string;
  version: number;
  name: string;
  domain: string;
  source: ProfileSource;
  scope: ProfileScope;
  status: ProfileStatus;
  description: string;
  capabilities: string[];
  stack_tags: string[];
  languages: string[];
  extensions: string[];
  compatible_roles: string[];
  file_scope?: string[];
  created_by?: string | null;
  approved_by?: string | null;
}

export interface CapabilityProfileDetail extends CapabilityProfileSummary {
  build_instructions: string;
  inspection_checklist: string;
  security_rules: string;
  validation_evidence?: ValidationEvidence | null;
}

export interface AdaptiveConfigRead {
  enabled: boolean;
  mode: "off" | "recommend_only" | "controlled_auto";
  parallel_execution_enabled: boolean;
  max_new_profiles_per_run: number;
  max_workers_per_run: number;
}

export interface CapabilityCatalogueResponse {
  capabilities: string[];
  domains: string[];
  total_profiles: number;
  builtin_specialists_count: number;
  builtin_roles_count: number;
  dynamic_profiles_count: number;
  config: AdaptiveConfigRead;
}

export interface TaskMatchRequest {
  prompt: string;
  title?: string;
  files?: string[];
  workspace_profile?: string | null;
  preferred_role?: string | null;
}

export interface MatchedCandidate {
  profile_key: string;
  name: string;
  domain: string;
  source: ProfileSource;
  score: number;
  matched_signals: string[];
}

export interface CapabilityMatchResult {
  diagnosis_category: DiagnosisCategory;
  required_capabilities: string[];
  uncovered_capabilities: string[];
  candidates: MatchedCandidate[];
  selected_profile_key: string | null;
  selected_profile_name: string | null;
  confidence: number;
  gap_detected: boolean;
  gap_reason: string | null;
  explanation: string;
  zero_token: boolean;
}

export interface ProfileDraftRequest {
  profile_key: string;
  target_domain?: string;
  gap_description: string;
  sample_prompt?: string;
  scope?: "task" | "project" | "shared";
  source_run_id?: string | null;
}

function buildLlmHeaders(overrides?: LlmOverrides): Record<string, string> {
  const headers: Record<string, string> = {};
  if (overrides?.apiKey?.trim()) headers["X-LLM-API-Key"] = overrides.apiKey.trim();
  if (overrides?.model?.trim()) headers["X-LLM-Model"] = overrides.model.trim();
  if (overrides?.baseUrl?.trim()) headers["X-LLM-Base-URL"] = overrides.baseUrl.trim();
  return headers;
}

async function agentsRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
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
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export function listAgentProfiles(params?: {
  domain?: string;
  source?: string;
}): Promise<CapabilityProfileSummary[]> {
  const qs = new URLSearchParams();
  if (params?.domain) qs.set("domain", params.domain);
  if (params?.source) qs.set("source", params.source);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return agentsRequest<CapabilityProfileSummary[]>(`/agents${suffix}`);
}

export function getCapabilityCatalogue(): Promise<CapabilityCatalogueResponse> {
  return agentsRequest<CapabilityCatalogueResponse>("/agents/capabilities");
}

export function getAgentProfileDetail(profileKeyOrId: string): Promise<CapabilityProfileDetail> {
  return agentsRequest<CapabilityProfileDetail>(`/agents/${encodeURIComponent(profileKeyOrId)}`);
}

export function matchCapabilities(payload: TaskMatchRequest): Promise<CapabilityMatchResult> {
  return agentsRequest<CapabilityMatchResult>("/agents/match", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function draftAgentProfile(
  payload: ProfileDraftRequest,
  provider?: LlmProviderOption,
  overrides?: LlmOverrides
): Promise<CapabilityProfileDetail> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  return agentsRequest<CapabilityProfileDetail>(`/agents/profiles/draft${q}`, {
    method: "POST",
    headers: buildLlmHeaders(overrides),
    body: JSON.stringify(payload),
  });
}

export interface AdaptiveDecisionItem {
  id: string;
  run_id: string;
  task_id: string | null;
  decision_type: string;
  diagnosis_category: string;
  matched_candidates_json: MatchedCandidate[];
  selected_profile_key: string | null;
  failure_category: string | null;
  reason: string;
  created_at: string;
}

export interface ProfilePerformanceSummary {
  profile_key: string;
  sample_count: number;
  passed_count: number;
  sufficient_evidence: boolean;
  evidence_label: "insufficient_evidence" | "proven" | "needs_review";
  verified_pass_rate: number | null;
  avg_duration_ms: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_cost_usd: string;
  cost_per_success_usd: string | null;
}

export function getAgentPerformanceSummary(): Promise<ProfilePerformanceSummary[]> {
  return agentsRequest<ProfilePerformanceSummary[]>("/agents/performance/summary");
}

export function getRunAdaptiveDecisions(runId: string): Promise<AdaptiveDecisionItem[]> {
  return agentsRequest<AdaptiveDecisionItem[]>(
    `/runs/${encodeURIComponent(runId)}/adaptive-decisions`
  );
}

export function runProfileLifecycleAction(
  profileId: string,
  action: "validate" | "activate" | "promote" | "suspend" | "retire"
): Promise<CapabilityProfileDetail> {
  return agentsRequest<CapabilityProfileDetail>(
    `/agents/profiles/${encodeURIComponent(profileId)}/${action}`,
    { method: "POST" }
  );
}
