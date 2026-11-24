"use client";

import { ChangeEvent, DragEvent, useRef, useState } from "react";
import {
  CodeInspectResult,
  InspectionScope,
  LlmOverrides,
  LlmProviderOption,
  inspectCode,
} from "@/lib/api";

interface Props {
  provider: LlmProviderOption;
  onProviderChange: (p: LlmProviderOption) => void;
  llmOverrides: LlmOverrides;
}

const LANGUAGES = [
  { value: "auto", label: "Auto-detect" },
  { value: "python", label: "Python" },
  { value: "html", label: "HTML" },
  { value: "css", label: "CSS / SCSS" },
  { value: "javascript", label: "JavaScript" },
  { value: "typescript", label: "TypeScript / TSX" },
  { value: "php", label: "PHP" },
  { value: "java", label: "Java" },
  { value: "kotlin", label: "Kotlin (Android)" },
  { value: "dart", label: "Dart (Flutter)" },
  { value: "swift", label: "Swift (iOS)" },
  { value: "sql", label: "SQL / Database" },
  { value: "json", label: "JSON" },
  { value: "yaml", label: "YAML" },
  { value: "dockerfile", label: "Dockerfile" },
  { value: "shell", label: "Shell / PowerShell" },
];

const FOCUS_OPTIONS = [
  { id: "syntax_bug", label: "Bugs & Syntax" },
  { id: "security", label: "Security (OWASP)" },
  { id: "alignment_formatting", label: "Alignment & Formatting" },
  { id: "performance", label: "Performance" },
  { id: "maintainability", label: "Upgrades & Maintainability" },
];

const ACCEPTED_EXTS =
  ".py,.html,.htm,.css,.scss,.js,.jsx,.mjs,.cjs,.ts,.tsx,.php,.java,.kt,.kts,.dart,.swift,.sql,.json,.yml,.yaml,.toml,.xml,.sh,.ps1,.vue,.svelte,.md,.txt";

export default function CodeInspectorPanel({
  provider,
  onProviderChange,
  llmOverrides,
}: Props) {
  const [code, setCode] = useState("");
  const [filename, setFilename] = useState("");
  const [language, setLanguage] = useState("auto");
  const [scope, setScope] = useState<InspectionScope>("full_file");
  const [focus, setFocus] = useState<string[]>(FOCUS_OPTIONS.map((f) => f.id));
  const [instruction, setInstruction] = useState("");
  const [includeRewrite, setIncludeRewrite] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CodeInspectResult | null>(null);
  const [codeView, setCodeView] = useState<"diff" | "improved">("diff");
  const [copied, setCopied] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  function loadFileObject(file: File) {
    if (file.size > 300_000) {
      setError("File exceeds the 300 KB limit for single-file inspection.");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const text = typeof reader.result === "string" ? reader.result : "";
      setCode(text);
      setFilename(file.name);
      setLanguage("auto");
      setScope("full_file");
      setError(null);
    };
    reader.onerror = () => setError("Could not read the selected file.");
    reader.readAsText(file);
  }

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) loadFileObject(file);
    e.target.value = "";
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file) loadFileObject(file);
  }

  function toggleFocus(id: string) {
    setFocus((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function handleInspect() {
    if (!code.trim()) {
      setError("Paste code or drop a file to inspect.");
      return;
    }
    setBusy(true);
    setError(null);
    setCopied(false);
    try {
      const res = await inspectCode(
        {
          code,
          filename: filename.trim() || null,
          language,
          scope,
          focus,
          instruction: instruction.trim() || null,
          include_rewrite: includeRewrite,
        },
        provider,
        llmOverrides
      );
      setResult(res);
      setCodeView(res.unified_diff ? "diff" : "improved");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code inspection failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCopyImproved() {
    if (!result?.improved_code) return;
    try {
      await navigator.clipboard.writeText(result.improved_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Clipboard copy failed; select and copy the code manually.");
    }
  }

  function handleDownloadImproved() {
    if (!result?.improved_code) return;
    const blob = new Blob([result.improved_code], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename.trim() || `improved.${result.detected_language || "txt"}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const scoreColor =
    !result
      ? "#94a3b8"
      : result.health_score >= 85
        ? "#22c55e"
        : result.health_score >= 60
          ? "#f59e0b"
          : "#ef4444";

  return (
    <main className="layout">
      <aside className="stack">
        <section className="card stack">
          <h2>Code Inspector &amp; Improver</h2>
          <div className="muted">
            Upload any source file or paste a partial code snippet for instant static syntax checks,
            security &amp; alignment auditing, upgrade recommendations, and a ready-to-use rewrite.
          </div>

          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            style={{
              border: "1px dashed #334155",
              borderRadius: 8,
              padding: "12px",
              textAlign: "center",
              background: "rgba(15, 23, 42, 0.5)",
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept={ACCEPTED_EXTS}
              style={{ display: "none" }}
              onChange={handleFileChange}
            />
            <div className="row" style={{ justifyContent: "center", gap: 8 }}>
              <button
                type="button"
                className="secondary"
                onClick={() => fileInputRef.current?.click()}
                disabled={busy}
              >
                Upload Code File...
              </button>
              {filename && <span className="muted">{filename}</span>}
            </div>
            <div className="muted" style={{ fontSize: 12, marginTop: 6 }}>
              Drag &amp; drop .py, .html, .css, .js, .ts/.tsx, .php, .java, .kt, .dart, .swift,
              .sql, .json, .yml
            </div>
          </div>

          <div className="row" style={{ gap: 8 }}>
            <div style={{ flex: 1 }}>
              <label htmlFor="inspect-scope">Scope</label>
              <select
                id="inspect-scope"
                value={scope}
                onChange={(e) => setScope(e.target.value as InspectionScope)}
              >
                <option value="full_file">Full file</option>
                <option value="partial_snippet">Partial code snippet</option>
              </select>
            </div>
            <div style={{ flex: 1 }}>
              <label htmlFor="inspect-lang">Language</label>
              <select
                id="inspect-lang"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                {LANGUAGES.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="row" style={{ gap: 8 }}>
            <div style={{ flex: 1 }}>
              <label htmlFor="inspect-filename">Filename (optional)</label>
              <input
                id="inspect-filename"
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                placeholder="e.g. app/routes.py or index.html"
              />
            </div>
            <div style={{ flex: 1 }}>
              <label htmlFor="inspect-provider">LLM provider</label>
              <select
                id="inspect-provider"
                value={provider}
                onChange={(e) => onProviderChange(e.target.value as LlmProviderOption)}
              >
                <option value="">Default (.env)</option>
                <option value="gemini">Google Gemini</option>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="ollama">Ollama (local)</option>
                <option value="fake">Offline demo (fake)</option>
              </select>
            </div>
          </div>

          <div>
            <label>Checks to run</label>
            <div className="row" style={{ flexWrap: "wrap", gap: 8, marginTop: 4 }}>
              {FOCUS_OPTIONS.map((f) => (
                <label
                  key={f.id}
                  style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: 13 }}
                >
                  <input
                    type="checkbox"
                    checked={focus.includes(f.id)}
                    onChange={() => toggleFocus(f.id)}
                  />
                  {f.label}
                </label>
              ))}
            </div>
          </div>

          <div>
            <label htmlFor="inspect-instruction">
              Specific goal or question (optional)
            </label>
            <input
              id="inspect-instruction"
              value={instruction}
              onChange={(e) => setInstruction(e.target.value)}
              placeholder="e.g. Fix SQL injection, improve CSS alignment, modernize to ES2022..."
            />
          </div>

          <div>
            <label htmlFor="inspect-code">Source code ({code.length.toLocaleString()} chars)</label>
            <textarea
              id="inspect-code"
              rows={14}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="Paste your full file or partial code snippet here..."
              style={{ fontFamily: "monospace", fontSize: 13 }}
            />
          </div>

          <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 13 }}>
              <input
                type="checkbox"
                checked={includeRewrite}
                onChange={(e) => setIncludeRewrite(e.target.checked)}
              />
              Generate fixed &amp; upgraded rewrite + diff
            </label>
            <div className="row" style={{ gap: 8 }}>
              <button
                type="button"
                className="secondary"
                onClick={() => {
                  setCode("");
                  setFilename("");
                  setInstruction("");
                  setResult(null);
                  setError(null);
                }}
                disabled={busy}
              >
                Clear
              </button>
              <button
                type="button"
                className="approve"
                onClick={() => void handleInspect()}
                disabled={busy || !code.trim()}
              >
                {busy ? "Inspecting..." : "Inspect & Improve Code"}
              </button>
            </div>
          </div>

          {error && <div className="error-box">{error}</div>}
        </section>
      </aside>

      <section className="card stack">
        {!result ? (
          <div className="muted" style={{ padding: 24, textAlign: "center" }}>
            Upload a file or paste code on the left, then click{" "}
            <strong>Inspect &amp; Improve Code</strong> to run deterministic static checks + AI
            security, bug, alignment, and upgrade analysis.
          </div>
        ) : (
          <>
            <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <h2 style={{ marginBottom: 4 }}>
                  Inspection Report{" "}
                  <span className="muted" style={{ fontSize: 14 }}>
                    ({result.detected_language} · {result.scope.replace("_", " ")})
                  </span>
                </h2>
                {result.specialist_name && (
                  <div style={{ marginBottom: 6 }}>
                    <span
                      style={{
                        display: "inline-block",
                        fontSize: 12,
                        padding: "2px 8px",
                        borderRadius: 999,
                        background: "rgba(56, 189, 248, 0.14)",
                        border: "1px solid rgba(56, 189, 248, 0.35)",
                        color: "#7dd3fc",
                      }}
                    >
                      Expert: {result.specialist_name}
                    </span>
                  </div>
                )}
                <div className="muted">{result.summary}</div>
              </div>
              <div
                style={{
                  padding: "8px 14px",
                  borderRadius: 10,
                  border: `1px solid ${scoreColor}`,
                  color: scoreColor,
                  fontWeight: 700,
                  fontSize: 18,
                }}
              >
                {result.health_score} / 100
              </div>
            </div>

            <div className="muted" style={{ fontSize: 12 }}>
              Tokens: {result.prompt_tokens} in / {result.completion_tokens} out · Estimated cost: $
              {result.estimated_cost_usd}
            </div>

            <div>
              <h3>Static &amp; Syntax Checks ({result.static_diagnostics.length})</h3>
              {result.static_diagnostics.length === 0 ? (
                <div className="muted">No deterministic syntax, alignment, or secret errors detected.</div>
              ) : (
                <ul className="stack" style={{ listStyle: "none", padding: 0, gap: 6 }}>
                  {result.static_diagnostics.map((d, i) => (
                    <li key={i} className="gate-banner">
                      <strong>
                        [{d.severity.toUpperCase()}] {d.tool}
                        {d.line ? ` · Line ${d.line}` : ""}
                      </strong>
                      <div>{d.message}</div>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <h3>Findings ({result.findings.length})</h3>
              {result.findings.length === 0 ? (
                <div className="muted">No issues found.</div>
              ) : (
                <div className="stack" style={{ gap: 8 }}>
                  {result.findings.map((f, idx) => (
                    <div key={idx} className="gate-banner stack" style={{ gap: 4 }}>
                      <div className="row" style={{ justifyContent: "space-between" }}>
                        <strong>
                          [{f.severity.toUpperCase()}] {f.title}
                        </strong>
                        <span className="muted" style={{ fontSize: 12 }}>
                          {f.category}
                          {f.line ? ` · Line ${f.line}` : ""}
                        </span>
                      </div>
                      <div>{f.explanation}</div>
                      <div className="muted">
                        <strong>Fix:</strong> {f.suggestion}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {result.upgrade_suggestions.length > 0 && (
              <div>
                <h3>Upgrade &amp; Modernization Suggestions</h3>
                <ul style={{ margin: "6px 0", paddingLeft: 20 }}>
                  {result.upgrade_suggestions.map((s, idx) => (
                    <li key={idx} style={{ marginBottom: 4 }}>
                      {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {result.improved_code && (
              <div className="stack" style={{ gap: 8 }}>
                <div
                  className="row"
                  style={{ justifyContent: "space-between", alignItems: "center" }}
                >
                  <div className="row" style={{ gap: 8 }}>
                    {result.unified_diff && (
                      <button
                        type="button"
                        className={codeView === "diff" ? "approve" : "secondary"}
                        onClick={() => setCodeView("diff")}
                      >
                        Unified Diff
                      </button>
                    )}
                    <button
                      type="button"
                      className={codeView === "improved" ? "approve" : "secondary"}
                      onClick={() => setCodeView("improved")}
                    >
                      Improved Code
                    </button>
                  </div>
                  <div className="row" style={{ gap: 8 }}>
                    <button type="button" className="secondary" onClick={() => void handleCopyImproved()}>
                      {copied ? "Copied!" : "Copy Improved Code"}
                    </button>
                    <button type="button" className="secondary" onClick={handleDownloadImproved}>
                      Download Fixed File
                    </button>
                  </div>
                </div>
                {result.rewrite_notes && (
                  <div className="muted">
                    <strong>Rewrite notes:</strong> {result.rewrite_notes}
                  </div>
                )}
                <pre
                  style={{
                    maxHeight: 460,
                    overflow: "auto",
                    padding: 12,
                    borderRadius: 8,
                    background: "#0b1120",
                    fontSize: 12,
                  }}
                >
                  {codeView === "diff" && result.unified_diff
                    ? result.unified_diff
                    : result.improved_code}
                </pre>
              </div>
            )}
          </>
        )}
      </section>
    </main>
  );
}
