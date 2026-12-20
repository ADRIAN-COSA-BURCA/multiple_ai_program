/**
 * Full-Stack Studio REST API client (Phase FS-4).
 */

import { API_BASE, LlmOverrides, LlmProviderOption } from "./api";
import type {
  FsRegistry,
  FullStackAnalyzeResponse,
  FullStackBuildResponse,
  FullStackStudioConfig,
} from "./fullstack-types";

function llmHeaders(overrides?: LlmOverrides): Record<string, string> {
  const headers: Record<string, string> = {};
  if (overrides?.apiKey?.trim()) headers["X-LLM-API-Key"] = overrides.apiKey.trim();
  if (overrides?.model?.trim()) headers["X-LLM-Model"] = overrides.model.trim();
  if (overrides?.baseUrl?.trim()) headers["X-LLM-Base-URL"] = overrides.baseUrl.trim();
  return headers;
}

async function parseJsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    let detail = `HTTP ${res.status}`;
    if (text) {
      try {
        const parsed = JSON.parse(text);
        if (typeof parsed?.detail === "string") {
          detail = parsed.detail;
        } else if (Array.isArray(parsed?.detail)) {
          detail = parsed.detail
            .map((d: { loc?: (string | number)[]; msg?: string }) =>
              d.loc ? `${d.loc.join(".")}: ${d.msg ?? "invalid"}` : (d.msg ?? String(d))
            )
            .join("; ");
        }
      } catch {
        detail = text.slice(0, 300);
      }
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export async function getFullStackRegistry(): Promise<FsRegistry> {
  const res = await fetch(`${API_BASE}/fullstack/registry`, {
    credentials: "include",
    cache: "no-store",
  });
  return parseJsonOrThrow<FsRegistry>(res);
}

export async function analyzeFullStack(
  payload: {
    project_name: string;
    prompt: string;
    config: FullStackStudioConfig;
    answers?: Record<string, string>;
  },
  provider: LlmProviderOption = "",
  overrides?: LlmOverrides
): Promise<FullStackAnalyzeResponse> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  const res = await fetch(`${API_BASE}/fullstack/analyze${q}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...llmHeaders(overrides) },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<FullStackAnalyzeResponse>(res);
}

export async function buildFullStack(
  payload: {
    project_name: string;
    prompt: string;
    config: FullStackStudioConfig;
    target_dir?: string | null;
    llm_provider?: LlmProviderOption;
  },
  provider: LlmProviderOption = "",
  overrides?: LlmOverrides
): Promise<FullStackBuildResponse> {
  const q = provider ? `?provider=${encodeURIComponent(provider)}` : "";
  const res = await fetch(`${API_BASE}/fullstack/build${q}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...llmHeaders(overrides) },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<FullStackBuildResponse>(res);
}
