"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LlmSettingsBar } from "@/components/layout/LlmSettingsBar";
import { TopNav } from "@/components/layout/TopNav";
import { IngestIntakeForm } from "@/components/runs/IngestIntakeForm";
import { PreflightAnalysisPanel } from "@/components/runs/PreflightAnalysisPanel";
import { PromptIntakeField, type PromptFileMeta } from "@/components/runs/PromptIntakeField";
import { analyzePrompt, createRun, startRun, type PromptAnalysis } from "@/lib/api";
import { useLlmSettings } from "@/lib/llm-context";

export default function RefactorPage() {
  const router = useRouter();
  const { provider, llmOverrides } = useLlmSettings();

  const [projectName, setProjectName] = useState("repo-refactor");
  const [sourcePath, setSourcePath] = useState("");
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const [prompt, setPrompt] = useState("");
  const [promptFileMeta, setPromptFileMeta] = useState<PromptFileMeta | null>(null);
  const [analysis, setAnalysis] = useState<PromptAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalyze(useAnswers = false) {
    if (!sourcePath.trim()) {
      setError("Please select a folder, choose a workspace, or enter a Git URL first.");
      return;
    }
    if (!prompt.trim()) {
      setError("Please enter your refactoring, bug-fix, or audit goal.");
      return;
    }
    setError(null);
    setAnalyzing(true);
    try {
      const res = await analyzePrompt(
        {
          project_name: projectName.trim() || "repo-refactor",
          prompt: prompt.trim(),
          mode: "ingest_existing",
          source_path: sourcePath.trim(),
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
      setError(err instanceof Error ? err.message : "Failed to analyze repository");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleLaunch(bypassAnalysisGate = false) {
    if (!bypassAnalysisGate && !analysis?.is_sufficient) {
      await handleAnalyze(false);
      return;
    }
    if (!sourcePath.trim() || !prompt.trim()) {
      setError("Please provide both a source repository and an audit/refactor goal.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const created = await createRun({
        project_name: projectName.trim() || "repo-refactor",
        prompt: (analysis?.refined_prompt || prompt).trim(),
        mode: "ingest_existing",
        workspace_profile: "repo-refactor",
        source_path: sourcePath.trim(),
      });
      await startRun(created.id, provider, llmOverrides);
      router.push(`/projects/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start repository refactor run");
    } finally {
      setBusy(false);
    }
  }

  function handleReset() {
    setPrompt("");
    setPromptFileMeta(null);
    setAnalysis(null);
    setAnswers({});
    setUploadStatus(null);
    setError(null);
  }

  return (
    <>
      <TopNav />
      <div style={{ maxWidth: 1480, margin: "0 auto", padding: "14px 24px 0" }}>
        <LlmSettingsBar />
      </div>

      <main className="layout">
        <aside className="stack">
          <section className="card stack" style={{ gap: 12 }}>
            <div>
              <h2 style={{ margin: 0 }}>Refactor Existing Repo</h2>
              <div className="muted" style={{ fontSize: 12.5, marginTop: 4 }}>
                Import a local folder, container workspace, or Git repository for gap analysis and
                verified unified diff patching.
              </div>
            </div>

            <div>
              <label htmlFor="refactor-project-slug">Project slug</label>
              <input
                id="refactor-project-slug"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="repo-refactor"
                required
              />
            </div>

            <IngestIntakeForm
              sourcePath={sourcePath}
              onSourcePathChange={(next) => {
                setSourcePath(next);
                setAnalysis(null);
              }}
              uploadStatus={uploadStatus}
              onUploadStatusChange={setUploadStatus}
              busy={busy}
              onBusyChange={setBusy}
              onError={setError}
            />

            <PromptIntakeField
              mode="ingest_existing"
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
                {analyzing ? "Analyzing..." : "1. Analyze Repository"}
              </button>
              <button
                type="button"
                className={analysis?.is_sufficient ? "approve" : ""}
                disabled={busy || analyzing || !analysis?.is_sufficient}
                onClick={() => void handleLaunch(false)}
              >
                {busy ? "Starting..." : "2. Start Audit & Refactor"}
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
            onLaunch={() => void handleLaunch(false)}
            onReset={handleReset}
          />
        </section>
      </main>
    </>
  );
}
