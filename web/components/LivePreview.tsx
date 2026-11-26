"use client";

import { useEffect, useRef, useState } from "react";
import { getPreviewUrl } from "@/lib/api";

type ViewportMode = "desktop" | "tablet" | "mobile";

interface LivePreviewProps {
  runId: string;
  entryPath?: string | null;
  revisionKey?: string | number;
}

export function LivePreview({ runId, entryPath, revisionKey }: LivePreviewProps) {
  const [viewport, setViewport] = useState<ViewportMode>("desktop");
  const [refreshKey, setRefreshKey] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  const previewUrl = getPreviewUrl(runId);
  const iframeSrc = `${previewUrl}?v=${refreshKey}${revisionKey !== undefined ? `-${revisionKey}` : ""}`;

  useEffect(() => {
    setIsLoading(true);
  }, [refreshKey, runId, revisionKey]);

  function handleRefresh() {
    setIsLoading(true);
    setRefreshKey((prev) => prev + 1);
  }

  const viewportWidths: Record<ViewportMode, string> = {
    desktop: "100%",
    tablet: "768px",
    mobile: "375px",
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", minHeight: "680px", gap: "12px" }}>
      {/* Top preview toolbar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexWrap: "wrap",
          gap: "10px",
          padding: "8px 14px",
          background: "var(--panel-alt)",
          border: "1px solid var(--border)",
          borderRadius: "8px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          <span className="muted" style={{ fontSize: "12px", fontWeight: 600, textTransform: "uppercase" }}>
            Viewport:
          </span>
          <div style={{ display: "inline-flex", borderRadius: "6px", overflow: "hidden", border: "1px solid var(--border)" }}>
            <button
              type="button"
              onClick={() => setViewport("desktop")}
              style={{
                background: viewport === "desktop" ? "var(--accent)" : "transparent",
                color: viewport === "desktop" ? "#0b1120" : "var(--text)",
                border: "none",
                padding: "4px 10px",
                fontSize: "12px",
                fontWeight: viewport === "desktop" ? 600 : 400,
                cursor: "pointer",
              }}
            >
              Desktop
            </button>
            <button
              type="button"
              onClick={() => setViewport("tablet")}
              style={{
                background: viewport === "tablet" ? "var(--accent)" : "transparent",
                color: viewport === "tablet" ? "#0b1120" : "var(--text)",
                border: "none",
                borderLeft: "1px solid var(--border)",
                borderRight: "1px solid var(--border)",
                padding: "4px 10px",
                fontSize: "12px",
                fontWeight: viewport === "tablet" ? 600 : 400,
                cursor: "pointer",
              }}
            >
              Tablet (768px)
            </button>
            <button
              type="button"
              onClick={() => setViewport("mobile")}
              style={{
                background: viewport === "mobile" ? "var(--accent)" : "transparent",
                color: viewport === "mobile" ? "#0b1120" : "var(--text)",
                border: "none",
                padding: "4px 10px",
                fontSize: "12px",
                fontWeight: viewport === "mobile" ? 600 : 400,
                cursor: "pointer",
              }}
            >
              Mobile (375px)
            </button>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          {entryPath && (
            <span
              style={{
                fontSize: "12px",
                fontFamily: "monospace",
                color: "var(--muted)",
                background: "var(--panel)",
                padding: "3px 8px",
                borderRadius: "4px",
                border: "1px solid var(--border)",
              }}
            >
              {entryPath}
            </span>
          )}
          <button
            type="button"
            className="secondary"
            onClick={handleRefresh}
            style={{ padding: "4px 10px", fontSize: "12px" }}
            title="Reload live preview"
          >
            ↻ Reload
          </button>
          <a
            href={previewUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-link secondary"
            style={{ padding: "4px 10px", fontSize: "12px" }}
            title="Open in standalone browser tab"
          >
            ↗ Open in New Tab
          </a>
        </div>
      </div>

      {/* Frame wrapper */}
      <div
        style={{
          flex: 1,
          display: "flex",
          justifyContent: "center",
          alignItems: "flex-start",
          background: "#050811",
          border: "1px solid var(--border)",
          borderRadius: "8px",
          padding: viewport === "desktop" ? "0" : "20px",
          overflow: "auto",
          minHeight: "600px",
          position: "relative",
        }}
      >
        {isLoading && (
          <div
            style={{
              position: "absolute",
              top: "14px",
              right: "14px",
              zIndex: 10,
              fontSize: "11px",
              background: "rgba(17, 24, 39, 0.8)",
              padding: "3px 8px",
              borderRadius: "4px",
              border: "1px solid var(--border)",
              color: "var(--accent)",
            }}
          >
            Loading preview...
          </div>
        )}

        <div
          style={{
            width: viewportWidths[viewport],
            height: viewport === "desktop" ? "680px" : "660px",
            transition: "width 0.25s ease-in-out",
            background: "#ffffff",
            borderRadius: viewport === "desktop" ? "0" : "12px",
            boxShadow: viewport === "desktop" ? "none" : "0 20px 30px rgba(0,0,0,0.6)",
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
          }}
        >
          <iframe
            key={`${refreshKey}-${revisionKey ?? ""}`}
            ref={iframeRef}
            src={iframeSrc}
            title="Live Web Preview"
            sandbox="allow-scripts allow-forms allow-modals allow-same-origin"
            style={{
              width: "100%",
              height: "100%",
              border: "none",
              background: "#ffffff",
            }}
            onLoad={() => setIsLoading(false)}
          />
        </div>
      </div>
    </div>
  );
}
