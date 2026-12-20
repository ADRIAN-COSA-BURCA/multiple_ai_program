import { API_BASE } from "./api";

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

export interface CapabilityProfileSummary {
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
}

export interface CapabilityProfileDetail extends CapabilityProfileSummary {
  build_instructions: string;
  inspection_checklist: string;
  security_rules: string;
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

export function getAgentProfileDetail(profileKey: string): Promise<CapabilityProfileDetail> {
  return agentsRequest<CapabilityProfileDetail>(`/agents/${encodeURIComponent(profileKey)}`);
}

export function matchCapabilities(payload: TaskMatchRequest): Promise<CapabilityMatchResult> {
  return agentsRequest<CapabilityMatchResult>("/agents/match", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
