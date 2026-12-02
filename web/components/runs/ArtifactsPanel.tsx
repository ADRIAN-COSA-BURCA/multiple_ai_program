"use client";

import { useEffect, useState } from "react";
import { MarkdownView } from "@/components/MarkdownView";
import type { ArtifactContent, RunDetail } from "@/lib/api";

export interface ArtifactsPanelProps {
  detail: RunDetail;
  selectedArtifact: ArtifactContent | null;
  onSelectArtifact: (artifactId: string) => void;
}

export function ArtifactsPanel({
  detail,
  selectedArtifact,
  onSelectArtifact,
}: ArtifactsPanelProps) {
  const [mdViewMode, setMdViewMode] = useState<"preview" | "raw">("preview");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setCopied(false);
  }, [selectedArtifact?.id]);

  async function handleCopy() {
    if (!selectedArtifact) return;
    await navigator.clipboard.writeText(selectedArtifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  const isMarkdown = selectedArtifact?.path.toLowerCase().endsWith(".md") ?? false;

  if (detail.artifacts.length === 0) {
    return <div className="muted">No artifacts generated yet.</div>;
  }

  return (
    <div className="artifacts-grid">
      <div className="stack" style={{ gap: 6 }}>
        {detail.artifacts.map((a) => (
          <button
            key={a.id}
            type="button"
            className={`artifact-btn ${selectedArtifact?.id === a.id ? "active" : ""}`}
            aria-current={selectedArtifact?.id === a.id ? "true" : undefined}
            onClick={() => onSelectArtifact(a.id)}
          >
            <div>{a.path}</div>
            <div className="muted">
              v{a.version} · {a.size_bytes} B
            </div>
          </button>
        ))}
      </div>

      <div>
        {!selectedArtifact ? (
          <div className="muted">Loading artifact...</div>
        ) : (
          <div className="stack" style={{ gap: 8 }}>
            <div className="space-between">
              <h3 style={{ margin: 0 }}>
                {selectedArtifact.path} (v{selectedArtifact.version})
              </h3>
              <div className="row">
                {isMarkdown && (
                  <button
                    type="button"
                    className="secondary"
                    onClick={() => setMdViewMode((m) => (m === "preview" ? "raw" : "preview"))}
                  >
                    {mdViewMode === "preview" ? "Raw" : "Preview"}
                  </button>
                )}
                <button type="button" className="secondary" onClick={() => void handleCopy()}>
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>
            </div>
            {isMarkdown && mdViewMode === "preview" ? (
              <MarkdownView content={selectedArtifact.content} />
            ) : (
              <pre className="code-viewer">{selectedArtifact.content}</pre>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
