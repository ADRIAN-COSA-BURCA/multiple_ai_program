export type RunMode = "build_new" | "ingest_existing";
export type RunStatus =
  | "pending"
  | "running"
  | "awaiting_approval"
  | "completed"
  | "failed"
  | "cancelled";
export type TaskStatus = "pending" | "running" | "completed" | "failed" | "skipped";
export type GateDecisionType = "approved" | "rejected" | "changes_requested";

export interface RunSummary {
  id: string;
  project_name: string;
  prompt: string;
  mode: RunMode;
  source_path: string | null;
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

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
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
      else if (Array.isArray(body?.detail)) detail = body.detail.map((d: { msg?: string }) => d.msg).join("; ");
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export function listRuns(): Promise<RunSummary[]> {
  return request<RunSummary[]>("/runs");
}

export function getRun(runId: string): Promise<RunDetail> {
  return request<RunDetail>(`/runs/${runId}`);
}

export function createRun(payload: {
  project_name: string;
  prompt: string;
  mode: RunMode;
  source_path?: string | null;
}): Promise<RunSummary> {
  return request<RunSummary>("/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function startRun(runId: string): Promise<RunSummary> {
  return request<RunSummary>(`/runs/${runId}/start`, { method: "POST" });
}

export function resumeRun(runId: string): Promise<RunSummary> {
  return request<RunSummary>(`/runs/${runId}/resume`, { method: "POST" });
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

export function gateNameForMode(mode: RunMode): string {
  return mode === "ingest_existing" ? "gap_review" : "design_review";
}
