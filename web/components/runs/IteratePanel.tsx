"use client";

import { useState } from "react";
import type { RunDetail, ScreenshotAttachment } from "@/lib/api";

interface LocalScreenshot extends ScreenshotAttachment {
  previewUrl: string;
}

export interface IteratePanelProps {
  detail: RunDetail;
  busy: boolean;
  onSubmit: (instruction: string, screenshots: ScreenshotAttachment[]) => Promise<boolean>;
  onCancel: () => void;
}

export function IteratePanel({ detail, busy, onSubmit, onCancel }: IteratePanelProps) {
  const [instruction, setInstruction] = useState("");
  const [screenshots, setScreenshots] = useState<LocalScreenshot[]>([]);

  if (detail.status !== "completed" && detail.status !== "failed") return null;

  async function handleFileSelect(files: FileList | File[] | null) {
    if (!files || files.length === 0) return;
    const incoming = Array.from(files).filter((f) => f.type.startsWith("image/"));
    if (incoming.length === 0) return;
    const remaining = Math.max(0, 4 - screenshots.length);
    const toRead = incoming.slice(0, remaining);
    const loaded = await Promise.all(
      toRead.map(
        (file) =>
          new Promise<LocalScreenshot>((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => {
              const dataUrl = String(reader.result || "");
              const base64 = dataUrl.includes(",") ? dataUrl.split(",", 2)[1] : dataUrl;
              resolve({
                filename: file.name || "screenshot.png",
                mime_type: file.type || "image/png",
                data_base64: base64,
                previewUrl: dataUrl,
              });
            };
            reader.onerror = () => reject(new Error("Could not read screenshot file"));
            reader.readAsDataURL(file);
          })
      )
    );
    setScreenshots((prev) => [...prev, ...loaded].slice(0, 4));
  }

  async function handleApply() {
    const payload: ScreenshotAttachment[] = screenshots.map(
      ({ filename, mime_type, data_base64 }) => ({
        filename,
        mime_type,
        data_base64,
      })
    );
    const ok = await onSubmit(instruction, payload);
    if (ok) {
      setInstruction("");
      setScreenshots([]);
    }
  }

  return (
    <div className="gate-banner stack" role="region" aria-label="Iterate on workspace">
      <div>
        <strong>Iterate on Workspace (Add Feature / Modify)</strong>
        <div className="muted">
          Describe a follow-up feature, UI tweak, or bug fix. The factory will apply surgical
          patches, re-verify in the isolated runner, and create a new Git checkpoint.
        </div>
      </div>
      <textarea
        rows={3}
        value={instruction}
        onChange={(e) => setInstruction(e.target.value)}
        onPaste={(e) => {
          const items = e.clipboardData?.files;
          if (items && items.length > 0) {
            void handleFileSelect(items);
          }
        }}
        placeholder="e.g. Fix the squished contact form cards and make the destination filter buttons switch cards... (Tip: paste screenshots with Ctrl+V or upload below!)"
        disabled={busy}
      />
      <div className="stack" style={{ gap: "0.5rem" }}>
        <div className="row" style={{ alignItems: "center", gap: "0.75rem" }}>
          <label
            htmlFor="iterate-screenshot-input"
            style={{
              cursor: busy ? "not-allowed" : "pointer",
              padding: "0.4rem 0.75rem",
              borderRadius: "6px",
              border: "1px dashed var(--border, #64748b)",
              fontSize: "0.85rem",
              display: "inline-flex",
              alignItems: "center",
              gap: "0.4rem",
            }}
          >
            📷 Attach Screenshots ({screenshots.length}/4)
          </label>
          <input
            id="iterate-screenshot-input"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            multiple
            disabled={busy || screenshots.length >= 4}
            style={{ display: "none" }}
            onChange={(e) => {
              void handleFileSelect(e.target.files);
              e.target.value = "";
            }}
          />
          <span className="muted" style={{ fontSize: "0.8rem" }}>
            Optional: upload or paste (Ctrl+V) screenshots for Visual Rework Agent analysis
          </span>
        </div>
        {screenshots.length > 0 && (
          <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
            {screenshots.map((shot, idx) => (
              <div
                key={`${shot.filename}-${idx}`}
                style={{
                  position: "relative",
                  border: "1px solid var(--border, #334155)",
                  borderRadius: "6px",
                  overflow: "hidden",
                  width: "96px",
                  height: "64px",
                }}
              >
                <img
                  src={shot.previewUrl}
                  alt={shot.filename}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
                <button
                  type="button"
                  aria-label={`Remove ${shot.filename}`}
                  onClick={() => setScreenshots((prev) => prev.filter((_, i) => i !== idx))}
                  style={{
                    position: "absolute",
                    top: "2px",
                    right: "2px",
                    background: "rgba(0,0,0,0.75)",
                    color: "#fff",
                    border: "none",
                    borderRadius: "999px",
                    width: "18px",
                    height: "18px",
                    fontSize: "11px",
                    lineHeight: "18px",
                    padding: 0,
                    cursor: "pointer",
                  }}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="row">
        <button
          type="button"
          className="approve"
          onClick={() => void handleApply()}
          disabled={busy || instruction.trim().length < 3}
        >
          {screenshots.length > 0
            ? `Run Visual Rework (${screenshots.length} photo${screenshots.length > 1 ? "s" : ""})`
            : "Apply Follow-Up Changes"}
        </button>
        <button type="button" className="secondary" onClick={onCancel} disabled={busy}>
          Cancel
        </button>
      </div>
    </div>
  );
}
