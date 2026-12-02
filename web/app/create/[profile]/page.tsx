"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { FullStackStudio } from "@/components/fullstack/FullStackStudio";
import { LlmSettingsBar } from "@/components/layout/LlmSettingsBar";
import { TopNav } from "@/components/layout/TopNav";
import { MobileAppComposer } from "@/components/mobile/MobileAppComposer";
import { ProjectStudio } from "@/components/studio/ProjectStudio";
import ThemePicker from "@/components/ThemePicker";
import {
  analyzePrompt,
  createRun,
  startRun,
  type PromptAnalysis,
  type ThemeConfig,
} from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";
import { createInitialStudioState, studioReducer } from "@/lib/studio-reducer";
import {
  WORKSPACE_PROFILES,
  isValidWorkspaceProfileId,
  type WorkspaceProfile,
} from "@/lib/workspace-profiles";

function StaticWebWorkspace({
  profile,
  onRunCreated,
}: {
  profile: WorkspaceProfile;
  onRunCreated: (runId: string) => void;
}) {
  const { provider, llmOverrides } = useLlmSettings();

  const [projectName, setProjectName] = useState("my-website");
  const [targetDir, setTargetDir] = useState("");
  const [themeConfig, setThemeConfig] = useState<ThemeConfig>({ preset: "auto" });
  const [studioState, studioDispatch] = useReducer(studioReducer, undefined, () =>
    createInitialStudioState("custom")
  );
  const studioHydratedRef = useRef(false);

  const [prompt, setPrompt] = useState("");
  const [analysis, setAnalysis] = useState<PromptAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(profile.draftStorageKey);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && parsed.schema_version === 1) {
          studioDispatch({ type: "LOAD_SAVED", config: parsed });
        }
      }
    } catch {
      // ignore corrupted draft
    } finally {
      studioHydratedRef.current = true;
    }
  }, [profile.draftStorageKey]);

  useEffect(() => {
    if (!studioHydratedRef.current) return;
    try {
      localStorage.setItem(profile.draftStorageKey, JSON.stringify(studioState.config));
    } catch {
      // ignore storage quota errors
    }
  }, [profile.draftStorageKey, studioState.config]);

  async function handleAnalyze(useAnswers = false) {
    if (!prompt.trim()) {
      setError("Please describe the website you want to build.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzePrompt(
        {
          project_name: projectName.trim() || "my-website",
          prompt: prompt.trim(),
          mode: "build_new",
          answers: useAnswers ? answers : {},
          studio_config: studioState.config,
        },
        provider,
        llmOverrides
      );
      setAnalysis(res);
      if (res.studio) {
        studioDispatch({ type: "APPLY_ANALYSIS", studio: res.studio });
      }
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
      setError(err instanceof Error ? err.message : "Failed to analyze prompt");
    } finally {
      setAnalyzing(false);
    }
  }

  async function launchBuildRun(bypassAnalysisGate = false) {
    if (!bypassAnalysisGate && !analysis?.is_sufficient) {
      await handleAnalyze(false);
      return;
    }
    if (!prompt.trim()) {
      setError("Please describe the website you want to build.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const created = await createRun({
        project_name: projectName.trim() || "my-website",
        prompt: (analysis?.refined_prompt || prompt).trim(),
        mode: "build_new",
        workspace_profile: "static-web",
        target_dir: targetDir.trim() ? targetDir.trim() : null,
        theme_config: themeConfig,
        studio_config: studioState.config,
      });
      await startRun(created.id, provider, llmOverrides);
      try {
        localStorage.removeItem(profile.draftStorageKey);
      } catch {
        // ignore
      }
      onRunCreated(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start website build");
    } finally {
      setBusy(false);
    }
  }

  function handleResetAll() {
    setPrompt("");
    setAnalysis(null);
    setAnswers({});
    setError(null);
    studioDispatch({ type: "RESET" });
    try {
      localStorage.removeItem(profile.draftStorageKey);
    } catch {
      // ignore
    }
  }

  return (
    <div className="layout">
      <aside className="stack">
        <section className="card stack" style={{ gap: 12 }}>
          <div>
            <h2 style={{ margin: 0 }}>{profile.title}</h2>
            <div className="muted" style={{ fontSize: 12.5, marginTop: 4 }}>
              {profile.tagline}
            </div>
          </div>

          <div>
            <label htmlFor="static-project-slug">Project slug</label>
            <input
              id="static-project-slug"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              placeholder="my-website"
              required
            />
          </div>

          <div>
            <label htmlFor="static-target-dir">Working Directory (optional)</label>
            <div style={{ display: "flex", gap: 8 }}>
              <input
                id="static-target-dir"
                value={targetDir}
                onChange={(e) => setTargetDir(e.target.value)}
                placeholder={projectName.trim() || "my-website"}
              />
              <button
                type="button"
                className="secondary"
                style={{ whiteSpace: "nowrap", padding: "6px 10px", fontSize: 12 }}
                onClick={() => setTargetDir(projectName.trim() || "my-website")}
              >
                Use Slug
              </button>
            </div>
            <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 4 }}>
              Output path: <code>workspaces/{targetDir.trim() || projectName.trim() || "[run-id]"}</code>
            </div>
          </div>

          <ThemePicker value={themeConfig} onChange={setThemeConfig} />

          {analysis && (
            <div className="verification-box stack" style={{ gap: 6 }}>
              <div className="space-between">
                <strong style={{ fontSize: 12.5 }}>Readiness</strong>
                <span className={`badge ${analysis.is_sufficient ? "passed" : "not_run"}`}>
                  {analysis.is_sufficient
                    ? `READY (${analysis.readiness_score}%)`
                    : `CLARIFY (${analysis.readiness_score}%)`}
                </span>
              </div>
              <div className="muted" style={{ fontSize: 12 }}>
                {analysis.questions.length > 0
                  ? `${analysis.questions.length} clarifying question(s) open in Project Studio →`
                  : "Requirements verified. Launch when ready."}
              </div>
            </div>
          )}
        </section>
      </aside>

      <section className="stack">
        {error && <div className="error-box">{error}</div>}
        <ProjectStudio
          state={studioState}
          dispatch={studioDispatch}
          prompt={prompt}
          onPromptChange={(next) => {
            setPrompt(next);
            setAnalysis(null);
          }}
          analysis={analysis}
          analyzing={analyzing}
          answers={answers}
          onAnswerChange={(qid, val) => setAnswers((prev) => ({ ...prev, [qid]: val }))}
          onAnalyze={() => void handleAnalyze(Object.keys(answers).length > 0)}
          onLaunch={() => void launchBuildRun(true)}
          busy={busy}
          onResetAll={handleResetAll}
        />
      </section>
    </div>
  );
}

export default function CreateProfilePage() {
  const params = useParams<{ profile?: string }>();
  const router = useRouter();
  const { provider, llmOverrides } = useLlmSettings();

  const rawProfile = typeof params?.profile === "string" ? params.profile : "";
  const profile = isValidWorkspaceProfileId(rawProfile)
    ? WORKSPACE_PROFILES[rawProfile]
    : null;

  const isBuildComposer =
    profile &&
    (profile.composer === "static_studio" ||
      profile.composer === "fullstack_studio" ||
      profile.composer === "fullstack_api" ||
      profile.composer === "mobile_composer");

  const handleRunCreated = (runId: string) => {
    router.push(`/projects/${runId}`);
  };

  return (
    <>
      <TopNav
        actions={
          <Link href="/" className="btn-link secondary">
            ← Launcher Hub
          </Link>
        }
      />

      {!isBuildComposer || !profile ? (
        <main style={{ maxWidth: 680, margin: "40px auto", padding: "0 20px" }}>
          <div className="card stack" style={{ gap: 12, textAlign: "center", padding: 28 }}>
            <h2 style={{ margin: 0 }}>Workspace Profile Not Found</h2>
            <p className="muted" style={{ margin: 0 }}>
              Unknown creation profile <code>{rawProfile || "(empty)"}</code>. Choose a build
              workspace from the Launcher Hub.
            </p>
            <div style={{ display: "flex", justifyContent: "center", gap: 10, marginTop: 8 }}>
              <Link href="/" className="btn-link approve">
                Return to Launcher Hub
              </Link>
              <Link href="/projects" className="btn-link secondary">
                My Projects
              </Link>
            </div>
          </div>
        </main>
      ) : (
        <div style={{ maxWidth: 1520, margin: "0 auto", padding: "14px 20px 0" }}>
          <LlmSettingsBar />
        </div>
      )}

      {profile?.composer === "static_studio" && (
        <StaticWebWorkspace profile={profile} onRunCreated={handleRunCreated} />
      )}

      {profile?.composer === "fullstack_studio" && (
        <FullStackStudio
          provider={provider}
          llmOverrides={llmOverrides}
          onOpenDatabaseStudio={() => router.push("/databases")}
          onRunCreated={handleRunCreated}
        />
      )}

      {profile?.composer === "fullstack_api" && (
        <FullStackStudio
          apiOnly
          provider={provider}
          llmOverrides={llmOverrides}
          onOpenDatabaseStudio={() => router.push("/databases")}
          onRunCreated={handleRunCreated}
        />
      )}

      {profile?.composer === "mobile_composer" && (
        <MobileAppComposer onRunCreated={handleRunCreated} />
      )}
    </>
  );
}
