"use client";

import { useRef, useState } from "react";
import type { RunMode } from "@/lib/api";

export interface PromptFileMeta {
  name: string;
  size: number;
}

export interface PromptIntakeFieldProps {
  mode: RunMode;
  prompt: string;
  onPromptChange: (next: string) => void;
  promptFileMeta: PromptFileMeta | null;
  onPromptFileMetaChange: (meta: PromptFileMeta | null) => void;
  onError: (msg: string | null) => void;
}

export function PromptIntakeField({
  mode,
  prompt,
  onPromptChange,
  promptFileMeta,
  onPromptFileMetaChange,
  onError,
}: PromptIntakeFieldProps) {
  const [isDraggingPromptFile, setIsDraggingPromptFile] = useState(false);
  const promptFileInputRef = useRef<HTMLInputElement | null>(null);

  function handlePromptFileUpload(file: File) {
    const validExtensions = [".md", ".markdown", ".txt", ".text", ".rst", ".json", ".yaml", ".yml"];
    const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    const isTextMime = file.type.startsWith("text/") || file.type === "application/json";
    if (!validExtensions.includes(ext) && !isTextMime) {
      onError(
        `Unsupported requirements file: "${file.name}". Please upload a Markdown (.md) or text (.txt) file.`
      );
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      onError(
        `File "${file.name}" is too large (${(file.size / (1024 * 1024)).toFixed(1)} MB). Limit is 5 MB.`
      );
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result;
      if (typeof text === "string") {
        onPromptChange(text);
        onPromptFileMetaChange({ name: file.name, size: file.size });
        onError(null);
      }
    };
    reader.onerror = () => {
      onError(`Failed to read "${file.name}".`);
    };
    reader.readAsText(file, "UTF-8");
  }

  function handlePromptDragOver(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(true);
  }

  function handlePromptDragLeave(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(false);
  }

  function handlePromptDrop(e: React.DragEvent) {
    e.preventDefault();
    e.stopPropagation();
    setIsDraggingPromptFile(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      handlePromptFileUpload(files[0]);
    }
  }

  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: "6px",
        }}
      >
        <label htmlFor="prompt" style={{ marginBottom: 0 }}>
          {mode === "ingest_existing" ? "Improvement / audit goal" : "Application prompt"}
        </label>
        <div>
          <input
            type="file"
            ref={promptFileInputRef}
            style={{ display: "none" }}
            accept=".md,.markdown,.txt,.text,.rst,.json"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) {
                handlePromptFileUpload(file);
                e.target.value = "";
              }
            }}
          />
          <button
            type="button"
            className="secondary"
            style={{
              fontSize: "12px",
              padding: "3px 8px",
              display: "inline-flex",
              alignItems: "center",
              gap: "4px",
              cursor: "pointer",
            }}
            onClick={() => promptFileInputRef.current?.click()}
            title="Upload requirements from a .md or .txt file"
          >
            📄 Upload File (.md, .txt)
          </button>
        </div>
      </div>

      {promptFileMeta && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            background: "var(--panel-alt)",
            border: "1px solid var(--accent)",
            borderRadius: "6px",
            padding: "6px 10px",
            marginBottom: "8px",
            fontSize: "12px",
            color: "var(--text)",
          }}
        >
          <span>
            📋 Loaded from <strong>{promptFileMeta.name}</strong> (
            {(promptFileMeta.size / 1024).toFixed(1)} KB · {prompt.length.toLocaleString()} chars)
          </span>
          <button
            type="button"
            style={{
              background: "transparent",
              border: "none",
              color: "var(--danger)",
              cursor: "pointer",
              fontWeight: 700,
              padding: "0 4px",
            }}
            onClick={() => onPromptFileMetaChange(null)}
            title="Dismiss file attachment badge"
            aria-label="Dismiss file attachment badge"
          >
            ✕
          </button>
        </div>
      )}

      <div
        onDragOver={handlePromptDragOver}
        onDragLeave={handlePromptDragLeave}
        onDrop={handlePromptDrop}
        style={{
          position: "relative",
          borderRadius: "6px",
          outline: isDraggingPromptFile ? "2px dashed var(--accent)" : "none",
          outlineOffset: "2px",
        }}
      >
        <textarea
          id="prompt"
          value={prompt}
          onChange={(e) => {
            onPromptChange(e.target.value);
            if (!e.target.value.trim()) {
              onPromptFileMetaChange(null);
            }
          }}
          placeholder={
            isDraggingPromptFile
              ? "Drop your requirements .md or .txt file here..."
              : "Describe what to build or analyze, or upload / drag & drop a .md or .txt requirements file..."
          }
          rows={8}
          required
        />
        {isDraggingPromptFile && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              backgroundColor: "rgba(15, 23, 42, 0.88)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              borderRadius: "6px",
              color: "var(--accent)",
              fontWeight: 600,
              fontSize: "14px",
              pointerEvents: "none",
            }}
          >
            📥 Drop your .md or .txt file here to load requirements
          </div>
        )}
      </div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          marginTop: "4px",
          fontSize: "11px",
          color: "var(--muted)",
        }}
      >
        <span>Supports Markdown (.md) and plain text (.txt) specifications</span>
        {prompt.length > 0 && <span>{prompt.length.toLocaleString()} / 500,000 characters</span>}
      </div>
    </div>
  );
}
