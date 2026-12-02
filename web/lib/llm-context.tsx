"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { LlmOverrides, LlmProviderOption } from "./api";

export interface LlmSettingsContextValue {
  provider: LlmProviderOption;
  setProvider: React.Dispatch<React.SetStateAction<LlmProviderOption>>;
  apiKey: string;
  setApiKey: React.Dispatch<React.SetStateAction<string>>;
  llmModel: string;
  setLlmModel: React.Dispatch<React.SetStateAction<string>>;
  ollamaUrl: string;
  setOllamaUrl: React.Dispatch<React.SetStateAction<string>>;
  rememberKeyInSession: boolean;
  setRememberKeyInSession: React.Dispatch<React.SetStateAction<boolean>>;
  llmOverrides: LlmOverrides;
  resetLlmSettings: () => void;
}

const LEGACY_API_KEY = "factory_llm_api_key";
const LEGACY_MODEL = "factory_llm_model";
const LEGACY_BASE_URL = "factory_llm_base_url";

const LlmSettingsContext = createContext<LlmSettingsContextValue | null>(null);

export function LlmSettingsProvider({ children }: { children: React.ReactNode }) {
  const [provider, setProvider] = useState<LlmProviderOption>("");
  const [apiKey, setApiKey] = useState("");
  const [llmModel, setLlmModel] = useState("");
  const [ollamaUrl, setOllamaUrl] = useState("");
  const [rememberKeyInSession, setRememberKeyInSession] = useState(false);

  useEffect(() => {
    try {
      const savedKey = sessionStorage.getItem(LEGACY_API_KEY);
      const savedModel = sessionStorage.getItem(LEGACY_MODEL);
      const savedUrl = sessionStorage.getItem(LEGACY_BASE_URL);
      if (savedKey || savedModel || savedUrl) {
        if (savedKey) setApiKey(savedKey);
        if (savedModel) setLlmModel(savedModel);
        if (savedUrl) setOllamaUrl(savedUrl);
        setRememberKeyInSession(true);
      }
    } catch {
      // ignore sessionStorage access issues
    }
  }, []);

  useEffect(() => {
    try {
      if (rememberKeyInSession) {
        if (apiKey) sessionStorage.setItem(LEGACY_API_KEY, apiKey);
        else sessionStorage.removeItem(LEGACY_API_KEY);
        if (llmModel) sessionStorage.setItem(LEGACY_MODEL, llmModel);
        else sessionStorage.removeItem(LEGACY_MODEL);
        if (ollamaUrl) sessionStorage.setItem(LEGACY_BASE_URL, ollamaUrl);
        else sessionStorage.removeItem(LEGACY_BASE_URL);
      } else {
        sessionStorage.removeItem(LEGACY_API_KEY);
        sessionStorage.removeItem(LEGACY_MODEL);
        sessionStorage.removeItem(LEGACY_BASE_URL);
      }
    } catch {
      // ignore sessionStorage access issues
    }
  }, [rememberKeyInSession, apiKey, llmModel, ollamaUrl]);

  const resetLlmSettings = useCallback(() => {
    setProvider("");
    setApiKey("");
    setLlmModel("");
    setOllamaUrl("");
    setRememberKeyInSession(false);
    try {
      sessionStorage.removeItem(LEGACY_API_KEY);
      sessionStorage.removeItem(LEGACY_MODEL);
      sessionStorage.removeItem(LEGACY_BASE_URL);
    } catch {
      // ignore sessionStorage access issues
    }
  }, []);

  const llmOverrides = useMemo<LlmOverrides>(
    () => ({
      apiKey: apiKey.trim() || undefined,
      model: llmModel.trim() || undefined,
      baseUrl: provider === "ollama" ? ollamaUrl.trim() || undefined : undefined,
    }),
    [apiKey, llmModel, ollamaUrl, provider]
  );

  const value = useMemo<LlmSettingsContextValue>(
    () => ({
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
      llmOverrides,
      resetLlmSettings,
    }),
    [
      provider,
      apiKey,
      llmModel,
      ollamaUrl,
      rememberKeyInSession,
      llmOverrides,
      resetLlmSettings,
    ]
  );

  return <LlmSettingsContext.Provider value={value}>{children}</LlmSettingsContext.Provider>;
}

export function useLlmSettings(): LlmSettingsContextValue {
  const ctx = useContext(LlmSettingsContext);
  if (!ctx) {
    throw new Error("useLlmSettings must be used within an <LlmSettingsProvider>");
  }
  return ctx;
}
