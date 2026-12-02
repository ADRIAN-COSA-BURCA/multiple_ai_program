"use client";

import type { PromptAnalysis } from "@/lib/api";

export interface PreflightAnalysisPanelProps {
  analysis: PromptAnalysis | null;
  analyzing: boolean;
  busy: boolean;
  answers: Record<string, string>;
  onAnswerChange: (qid: string, val: string) => void;
  onReanalyze: (useAnswers: boolean) => void;
  onLaunch: () => void;
  onReset: () => void;
}

export function PreflightAnalysisPanel({
  analysis,
  analyzing,
  busy,
  answers,
  onAnswerChange,
  onReanalyze,
  onLaunch,
  onReset,
}: PreflightAnalysisPanelProps) {
  if (analyzing) {
    return (
      <div className="card stack">
        <div className="row" style={{ alignItems: "center", gap: 10 }}>
          <span className="health-dot ok" style={{ background: "var(--accent)" }} />
          <h2 style={{ margin: 0 }}>Project Studio — Analyzing Requirements...</h2>
        </div>
        <div className="muted">
          Reviewing your prompt, detecting architecture tier &amp; Vault blueprints, and preparing
          clarifying questions.
        </div>
      </div>
    );
  }

  if (analysis) {
    return (
      <div className="card stack" style={{ gap: 16 }}>
        <div className="space-between">
          <div>
            <div className="row" style={{ alignItems: "center", gap: 10 }}>
              <h2 style={{ margin: 0 }}>Project Studio — Requirement Readiness</h2>
              <span className={`badge ${analysis.is_sufficient ? "passed" : "not_run"}`}>
                {analysis.is_sufficient
                  ? `READY (${analysis.readiness_score}%)`
                  : `NEEDS CLARIFICATION (${analysis.readiness_score}%)`}
              </span>
            </div>
            <div className="muted" style={{ marginTop: 6 }}>
              {analysis.understanding}
            </div>
          </div>
          <div className="row">
            {analysis.is_sufficient && (
              <button
                type="button"
                className="approve"
                disabled={busy || analyzing}
                onClick={onLaunch}
              >
                {busy ? "Starting..." : "Create & Start Run"}
              </button>
            )}
            <button
              type="button"
              className="secondary"
              onClick={onReset}
              disabled={busy || analyzing}
            >
              Reset Studio
            </button>
          </div>
        </div>

        <div className="verification-box stack" style={{ gap: 8 }}>
          <div style={{ fontSize: 13 }}>
            <strong>Recommended Stack ({analysis.stack.architecture_tier}):</strong>{" "}
            {analysis.stack.frontend} · {analysis.stack.backend} · {analysis.stack.database}
            {analysis.stack.auth_mode && analysis.stack.auth_mode !== "none" && (
              <> · Auth: {analysis.stack.auth_mode}</>
            )}
          </div>
          {analysis.missing_details.length > 0 && (
            <div className="muted">
              <strong>Missing details to clarify:</strong> {analysis.missing_details.join("; ")}
            </div>
          )}
        </div>

        {analysis.questions.length > 0 && (
          <div className="stack" style={{ gap: 12 }}>
            <div className="space-between">
              <h3 style={{ margin: 0 }}>Clarifying Questions ({analysis.questions.length})</h3>
              <span className="muted">
                Pick an option or type your own answer, then click Apply Answers &amp; Re-Analyze
              </span>
            </div>
            <div className="studio-questions-grid">
              {analysis.questions.map((q, idx) => (
                <div key={q.id} className="studio-question-card">
                  <div style={{ fontSize: 13.5, fontWeight: 600 }}>
                    {idx + 1}. {q.question}
                  </div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {q.why}
                  </div>
                  {q.options.length > 0 && (
                    <div className="row" style={{ gap: 6 }}>
                      {q.options.map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          className={`chip ${answers[q.id] === opt ? "active" : ""}`}
                          aria-pressed={answers[q.id] === opt}
                          onClick={() => onAnswerChange(q.id, opt)}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  )}
                  <input
                    value={answers[q.id] || ""}
                    onChange={(e) => onAnswerChange(q.id, e.target.value)}
                    placeholder="Or type your custom answer..."
                  />
                </div>
              ))}
            </div>
            <div className="row">
              <button
                type="button"
                className="approve"
                onClick={() => onReanalyze(true)}
                disabled={analyzing || busy}
              >
                {analyzing ? "Re-analyzing..." : "Apply Answers & Re-Analyze"}
              </button>
              <button
                type="button"
                className="secondary"
                onClick={() => onReanalyze(false)}
                disabled={analyzing || busy}
              >
                Re-run Fresh Analysis
              </button>
            </div>
          </div>
        )}

        {analysis.is_sufficient && analysis.refined_prompt && (
          <div className="stack" style={{ gap: 8 }}>
            <h3 style={{ margin: 0 }}>Compiled Build Specification (Ready to Launch)</h3>
            <pre className="code-viewer" style={{ maxHeight: 260 }}>
              {analysis.refined_prompt}
            </pre>
            <div className="row">
              <button
                type="button"
                className="approve"
                disabled={busy || analyzing}
                onClick={onLaunch}
              >
                {busy ? "Starting Pipeline..." : "2. Create & Start Run"}
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="card stack" style={{ gap: 10 }}>
      <h2 style={{ margin: 0 }}>Project Studio — Ready for a New Build</h2>
      <div className="muted">
        Enter your project slug, theme, and prompt in the left panel, then click{" "}
        <strong>1. Analyze Requirements</strong> to open the full-width specification &amp;
        clarification studio here — or click any previous run in the left sidebar to inspect its
        artifacts, Git diff, and Live Preview.
      </div>
    </div>
  );
}
