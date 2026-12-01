"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { LlmOverrides, LlmProviderOption } from "./api";

export interface LlmSettingsContextValue {
  provider: LlmProviderOption;
  setProvider: (p: LlmProviderOption) => void;
  apiKey: string;
  setApiKey: (k: string) => void;
  llmModel: string;
  setLlmModel: (m: string) => void;
  ollamaUrl: string;
  setOllamaUrl: (u: string) => void;
  rememberKeyInSession: boolean;
  setRememberKeyInSession: (v: boolean) => void;
  llmOverrides: LlmOverrides | undefined;
  resetLlmSettings: () => void;
}

const STORAGE_PROVIDER = "factory:llm:provider";
const STORAGE_MODEL = "factory:llm:model";
const STORAGE_OLLAMA_URL = "factory:llm:ollama_url";
const STORAGE_API_KEY = "factory:llm:api_key";

const LlmSettingsContext = createContext<LlmSettingsContextValue | null>(null);

export function LlmSettingsProvider({ children }: { children: React.ReactNode }) {
  const [provider, setProviderState] = useState<LlmProviderOption>("");
  const [apiKey, setApiKeyState] = useState<string>("");
  const [llmModel, setLlmModelState] = useState<string>("");
  const [ollamaUrl, setOllamaUrlState] = useState<string>("");
  const [rememberKeyInSession, setRememberKeyInSessionState] = useState<boolean>(false);

  useEffect(() => {
    try {
      const savedProvider = window.localStorage.getItem(STORAGE_PROVIDER) as LlmProviderOption | null;
      const savedModel = window.localStorage.getItem(STORAGE_MODEL);
      const savedOllama = window.localStorage.getItem(STORAGE_OLLAMA_URL);
      const savedKey = window.sessionStorage.getItem(STORAGE_API_KEY);
      if (savedProvider !== null) setProviderState(savedProvider);
      if (savedModel) setLlmModelState(savedModel);
      if (savedOllama) setOllamaUrlState(savedOllama);
      if (savedKey) {
        setApiKeyState(savedKey);
        setRememberKeyInSessionState(true);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  const setProvider = useCallback((p: LlmProviderOption) => {
    setProviderState(p);
    try {
      window.localStorage.setItem(STORAGE_PROVIDER, p);
    } catch {
      // ignore
    }
  }, []);

  const setLlmModel = useCallback((m: string) => {
    setLlmModelState(m);
    try {
      window.localStorage.setItem(STORAGE_MODEL, m);
    } catch {
      // ignore
    }
  }, []);

  const setOllamaUrl = useCallback((u: string) => {
    setOllamaUrlState(u);
    try {
      window.localStorage.setItem(STORAGE_OLLAMA_URL, u);
    } catch {
      // ignore
    }
  }, []);

  const setApiKey = useCallback(
    (k: string) => {
      setApiKeyState(k);
      if (rememberKeyInSession) {
        try {
          if (k.trim()) window.sessionStorage.setItem(STORAGE_API_KEY, k);
          else window.sessionStorage.removeItem(STORAGE_API_KEY);
        } catch {
          // ignore
        }
      }
    },
    [rememberKeyInSession]
  );

  const setRememberKeyInSession = useCallback(
    (v: boolean) => {
      setRememberKeyInSessionState(v);
      try {
        if (v && apiKey.trim()) {
          window.sessionStorage.setItem(STORAGE_API_KEY, apiKey);
        } else {
          window.sessionStorage.removeItem(STORAGE_API_KEY);
        }
      } catch {
        // ignore
      }
    },
    [apiKey]
  );

  const resetLlmSettings = useCallback(() => {
    setProviderState("");
    setApiKeyState("");
    setLlmModelState("");
    setOllamaUrlState("");
    setRememberKeyInSessionState(false);
    try {
      window.localStorage.removeItem(STORAGE_PROVIDER);
      window.localStorage.removeItem(STORAGE_MODEL);
      window.localStorage.removeItem(STORAGE_OLLAMA_URL);
      window.sessionStorage.removeItem(STORAGE_API_KEY);
    } catch {
      // ignore
    }
  }, []);

  const llmOverrides = useMemo<LlmOverrides | undefined>(() => {
    const o: LlmOverrides = {};
    if (apiKey.trim()) o.apiKey = apiKey.trim();
    if (llmModel.trim()) o.model = llmModel.trim();
    if (provider === "ollama" && ollamaUrl.trim()) o.baseUrl = ollamaUrl.trim();
    return Object.keys(o).length > 0 ? o : undefined;
  }, [apiKey, llmModel, provider, ollamaUrl]);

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
