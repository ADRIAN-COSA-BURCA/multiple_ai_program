"use client";

import { useState } from "react";
import type { LlmProviderOption } from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";

export function LlmSettingsBar() {
  const {
    provider,
    setProvider,
    apiKey,
    setApiKey,
    llmModel,
    setLlmModel,
    ollamaUrl,
    setOllamaUrl,
    rememberKeyInSession,
    setRememberKeyInSession,
  } = useLlmSettings();

  const [expanded, setExpanded] = useState(false);

  const hasCloudProvider =
    provider === "gemini" ||
    provider === "openai" ||
    provider === "anthropic" ||
    provider === "openrouter";
  const hasOverrides = Boolean(apiKey.trim() || llmModel.trim() || ollamaUrl.trim());

  return (
    <div
      className="card"
      style={{
        padding: "10px 14px",
        display: "flex",
        flexDirection: "column",
        gap: 10,
      }}
    >
      <div className="space-between" style={{ flexWrap: "wrap", gap: 10 }}>
        <div className="row" style={{ gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          <label
            htmlFor="ws-llm-provider"
            style={{ margin: 0, fontSize: 12.5, fontWeight: 600, whiteSpace: "nowrap" }}
          >
            LLM Provider
          </label>
          <select
            id="ws-llm-provider"
            value={provider}
            onChange={(e) => setProvider(e.target.value as LlmProviderOption)}
            style={{ width: "auto", padding: "5px 10px", fontSize: 12.5 }}
          >
            <option value="">Default (.env)</option>
            <option value="gemini">Google Gemini</option>
            <option value="openai">OpenAI</option>
            <option value="anthropic">Anthropic Claude</option>
            <option value="openrouter">OpenRouter (DeepSeek / Qwen / Kimi / Free)</option>
            <option value="ollama">Ollama (local)</option>
            <option value="fake">Offline Demo (free)</option>
          </select>
          {hasOverrides && (
            <span className="badge passed" style={{ fontSize: 11 }}>
              Custom overrides active
            </span>
          )}
        </div>

        {(hasCloudProvider || provider === "ollama") && (
          <button
            type="button"
            className="secondary"
            style={{ padding: "4px 10px", fontSize: 12 }}
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
          >
            {expanded ? "Hide Key & Model" : "API Key / Model Override"}
          </button>
        )}
      </div>

      {expanded && hasCloudProvider && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: 10,
            paddingTop: 6,
            borderTop: "1px solid var(--border)",
          }}
        >
          <div>
            <label htmlFor="ws-llm-apikey" style={{ fontSize: 12 }}>
              API key (optional — uses .env if blank)
            </label>
            <input
              id="ws-llm-apikey"
              type="password"
              autoComplete="off"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder={
                provider === "openai"
                  ? "sk-..."
                  : provider === "anthropic"
                  ? "sk-ant-..."
                  : provider === "openrouter"
                  ? "sk-or-v1-..."
                  : "AIza..."
              }
            />
          </div>
          <div>
            <label htmlFor="ws-llm-model" style={{ fontSize: 12 }}>
              Model override (optional)
            </label>
            <input
              id="ws-llm-model"
              list={provider === "openrouter" ? "ws-openrouter-models" : undefined}
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              placeholder={
                provider === "openai"
                  ? "gpt-4o-mini"
                  : provider === "anthropic"
                  ? "claude-sonnet-4-5"
                  : provider === "openrouter"
                  ? "deepseek/deepseek-v4.1-flash"
                  : "gemini-3.8-flash"
              }
            />
            {provider === "openrouter" && (
              <datalist id="ws-openrouter-models">
                <option value="deepseek/deepseek-v4.1-flash">DeepSeek V4.1 Flash (ultra-low cost)</option>
                <option value="qwen/qwen3.8-flash-next">Qwen 3.8 Flash Next (fast coding)</option>
                <option value="qwen/qwen3.8-flash">Qwen 3.8 Flash (1M context)</option>
                <option value="moonshotai/kimi-k3.1-pro">Kimi K3.1 Pro (deep reasoning)</option>
                <option value="openrouter/free">OpenRouter Free Router ($0)</option>
              </datalist>
            )}
          </div>
          <label
            className="row"
            style={{ margin: 0, cursor: "pointer", alignSelf: "end", paddingBottom: 8 }}
          >
            <input
              type="checkbox"
              style={{ width: "auto" }}
              checked={rememberKeyInSession}
              onChange={(e) => setRememberKeyInSession(e.target.checked)}
            />
            <span style={{ fontSize: 12 }}>Remember in this tab (session only)</span>
          </label>
        </div>
      )}

      {expanded && provider === "ollama" && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
            gap: 10,
            paddingTop: 6,
            borderTop: "1px solid var(--border)",
          }}
        >
          <div>
            <label htmlFor="ws-llm-ollama-url" style={{ fontSize: 12 }}>
              Ollama URL (optional)
            </label>
            <input
              id="ws-llm-ollama-url"
              value={ollamaUrl}
              onChange={(e) => setOllamaUrl(e.target.value)}
              placeholder="http://host.docker.internal:11434"
            />
          </div>
          <div>
            <label htmlFor="ws-llm-ollama-model" style={{ fontSize: 12 }}>
              Ollama model (optional)
            </label>
            <input
              id="ws-llm-ollama-model"
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              placeholder="qwen2.5-coder:7b"
            />
          </div>
        </div>
      )}
    </div>
  );
}
