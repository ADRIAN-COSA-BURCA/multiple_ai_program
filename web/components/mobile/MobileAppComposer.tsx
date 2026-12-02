"use client";

import { useState } from "react";
import ThemePicker from "@/components/ThemePicker";
import { PreflightAnalysisPanel } from "@/components/runs/PreflightAnalysisPanel";
import { PromptIntakeField, type PromptFileMeta } from "@/components/runs/PromptIntakeField";
import {
  analyzePrompt,
  createRun,
  startRun,
  type PromptAnalysis,
  type ThemeConfig,
} from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";

type MobilePlatform = "flutter" | "react_native_expo" | "android_kotlin";
type MobileNavStyle = "bottom_tabs" | "drawer" | "stack";
type MobileDataMode = "local_first" | "rest_api" | "offline_sync";

export interface MobileAppComposerProps {
  onRunCreated: (runId: string) => void;
}

const PLATFORMS: Array<{ id: MobilePlatform; title: string; stack: string; desc: string }> = [
  {
    id: "flutter",
    title: "Flutter (iOS & Android)",
    stack: "Dart · Material 3 · Riverpod",
    desc: "Cross-platform mobile app with declarative widgets and typed state.",
  },
  {
    id: "react_native_expo",
    title: "React Native (Expo)",
    stack: "TypeScript · Expo Router · Zustand",
    desc: "Rapid cross-platform TypeScript app with file-based navigation.",
  },
  {
    id: "android_kotlin",
    title: "Android Native",
    stack: "Kotlin · Jetpack Compose · MVVM",
    desc: "Modern native Android app with Material 3 Compose UI & Room DB.",
  },
];

export function MobileAppComposer({ onRunCreated }: MobileAppComposerProps) {
  const { provider, llmOverrides } = useLlmSettings();

  const [projectName, setProjectName] = useState("my-mobile-app");
  const [targetDir, setTargetDir] = useState("");
  const [platform, setPlatform] = useState<MobilePlatform>("flutter");
  const [navStyle, setNavStyle] = useState<MobileNavStyle>("bottom_tabs");
  const [dataMode, setDataMode] = useState<MobileDataMode>("local_first");
  const [includeAuth, setIncludeAuth] = useState(true);
  const [themeConfig, setThemeConfig] = useState<ThemeConfig>({ preset: "auto" });

  const [prompt, setPrompt] = useState("");
  const [promptFileMeta, setPromptFileMeta] = useState<PromptFileMeta | null>(null);
  const [analysis, setAnalysis] = useState<PromptAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function buildEnrichedPrompt(raw: string): string {
    const selectedPlatform = PLATFORMS.find((p) => p.id === platform);
    const header = [
      "## Mobile App Configuration",
      `- Target Platform: ${selectedPlatform?.title ?? platform} (${selectedPlatform?.stack ?? ""})`,
      `- Navigation Pattern: ${navStyle}`,
      `- Data Layer: ${dataMode}`,
      `- Authentication Screens: ${includeAuth ? "Included (Login / Register / Profile)" : "None (Guest / Local)"}`,
      "",
      "## Requirements",
    ].join("\n");
    return `${header}\n${raw.trim()}`;
  }

  async function handleAnalyze(useAnswers = false) {
    if (!prompt.trim()) {
      setError("Please describe the mobile app you want to build.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzePrompt(
        {
          project_name: projectName.trim() || "my-mobile-app",
          prompt: buildEnrichedPrompt(prompt),
          mode: "build_new",
          answers: useAnswers ? answers : {},
        },
        provider,
        llmOverrides
      );
      setAnalysis(res);
      if (!useAnswers) {
        const defaults: Record<string, string> = {};
        for (const q of res.questions) {
          if (q.recommended) defaults[q.id] = q.recommended;
        }
        setAnswers(defaults);
      }
      if (res.is_sufficient && res.refined_prompt) {
        setPrompt(res.refined_prompt);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze mobile app prompt");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleLaunch(bypassAnalysisGate = false) {
    if (!bypassAnalysisGate && !analysis?.is_sufficient) {
      await handleAnalyze(false);
      return;
    }
    if (!prompt.trim()) {
      setError("Please describe the mobile app you want to build.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const finalPrompt = analysis?.refined_prompt
        ? analysis.refined_prompt.trim()
        : buildEnrichedPrompt(prompt);
      const created = await createRun({
        project_name: projectName.trim() || "my-mobile-app",
        prompt: finalPrompt,
        mode: "build_new",
        workspace_profile: "mobile-app",
        target_dir: targetDir.trim() || null,
        theme_config: themeConfig,
      });
      await startRun(created.id, provider, llmOverrides);
      onRunCreated(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not launch mobile app build");
    } finally {
      setBusy(false);
    }
  }

  function handleReset() {
    setPrompt("");
    setPromptFileMeta(null);
    setAnalysis(null);
    setAnswers({});
    setError(null);
  }

  return (
    <div className="layout">
      <aside className="stack">
        <section className="card stack" style={{ gap: 14 }}>
          <div>
            <h2 style={{ margin: 0 }}>Mobile App Studio</h2>
            <div className="muted" style={{ fontSize: 12.5, marginTop: 4 }}>
              Scaffold native Android, Flutter, or React Native / Expo apps.
            </div>
          </div>

          <div>
            <label htmlFor="mobile-project-slug">Project slug</label>
            <input
              id="mobile-project-slug"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              placeholder="my-mobile-app"
              required
            />
          </div>

          <div>
            <label htmlFor="mobile-target-dir">Workspace folder (optional)</label>
            <input
              id="mobile-target-dir"
              value={targetDir}
              onChange={(e) => setTargetDir(e.target.value)}
              placeholder={projectName.trim() || "my-mobile-app"}
            />
          </div>

          <div className="stack" style={{ gap: 8 }}>
            <label style={{ margin: 0 }}>Target Platform</label>
            {PLATFORMS.map((p) => (
              <button
                key={p.id}
                type="button"
                className={`run-item ${platform === p.id ? "active" : ""}`}
                aria-pressed={platform === p.id}
                onClick={() => {
                  setPlatform(p.id);
                  setAnalysis(null);
                }}
              >
                <div style={{ fontWeight: 600 }}>{p.title}</div>
                <div className="meta">{p.stack}</div>
                <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                  {p.desc}
                </div>
              </button>
            ))}
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            <div>
              <label htmlFor="mobile-nav-style">Navigation</label>
              <select
                id="mobile-nav-style"
                value={navStyle}
                onChange={(e) => setNavStyle(e.target.value as MobileNavStyle)}
              >
                <option value="bottom_tabs">Bottom Tabs</option>
                <option value="drawer">Navigation Drawer</option>
                <option value="stack">Stack Flow</option>
              </select>
            </div>
            <div>
              <label htmlFor="mobile-data-mode">Data Layer</label>
              <select
                id="mobile-data-mode"
                value={dataMode}
                onChange={(e) => setDataMode(e.target.value as MobileDataMode)}
              >
                <option value="local_first">Local Storage / SQLite</option>
                <option value="rest_api">REST API Client</option>
                <option value="offline_sync">Offline-First + Sync</option>
              </select>
            </div>
          </div>

          <label className="row" style={{ margin: 0, cursor: "pointer" }}>
            <input
              type="checkbox"
              style={{ width: "auto" }}
              checked={includeAuth}
              onChange={(e) => setIncludeAuth(e.target.checked)}
            />
            <span style={{ fontSize: 13 }}>Include Login / Register / Profile screens</span>
          </label>

          <ThemePicker value={themeConfig} onChange={setThemeConfig} />

          <PromptIntakeField
            mode="build_new"
            prompt={prompt}
            onPromptChange={(next) => {
              setPrompt(next);
              setAnalysis(null);
            }}
            promptFileMeta={promptFileMeta}
            onPromptFileMetaChange={setPromptFileMeta}
            onError={setError}
          />

          <div className="row">
            <button
              type="button"
              className="secondary"
              disabled={busy || analyzing}
              onClick={() => void handleAnalyze(false)}
            >
              {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
            </button>
            <button
              type="button"
              className="approve"
              disabled={busy || analyzing || !prompt.trim()}
              onClick={() => void handleLaunch(Boolean(analysis?.is_sufficient))}
            >
              {busy ? "Launching..." : "2. Create & Start Run"}
            </button>
          </div>
        </section>
      </aside>

      <section className="stack">
        {error && <div className="error-box">{error}</div>}
        <PreflightAnalysisPanel
          analysis={analysis}
          analyzing={analyzing}
          busy={busy}
          answers={answers}
          onAnswerChange={(qid, val) => setAnswers((prev) => ({ ...prev, [qid]: val }))}
          onReanalyze={(useAnswers) => void handleAnalyze(useAnswers)}
          onLaunch={() => void handleLaunch(true)}
          onReset={handleReset}
        />
      </section>
    </div>
  );
}
