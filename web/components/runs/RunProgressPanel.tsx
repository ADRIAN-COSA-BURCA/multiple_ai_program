"use client";

import { useEffect, useState } from "react";
import type { RunDetail } from "@/lib/api";

export interface RunProgressPanelProps {
  detail: RunDetail;
}

export function RunProgressPanel({ detail }: RunProgressPanelProps) {
  const [liveNow, setLiveNow] = useState<number>(() => Date.now());

  useEffect(() => {
    if (detail.status !== "running") return;
    setLiveNow(Date.now());
    const tick = setInterval(() => setLiveNow(Date.now()), 1000);
    return () => clearInterval(tick);
  }, [detail.status]);

  if (detail.status !== "running") return null;

  const activeTask =
    [...detail.tasks].reverse().find((t) => t.status === "running") ||
    detail.tasks[detail.tasks.length - 1];
  const isVisualRework = activeTask?.title.startsWith("Visual Rework:");
  const isIterate = activeTask?.title.startsWith("Iterate:") || isVisualRework;
  const stageMatch = activeTask?.result_summary?.match(/\[Stage (\d)\/4\]/);
  const currentStage = stageMatch ? Number(stageMatch[1]) : 1;
  const startedMs = activeTask?.started_at ? new Date(activeTask.started_at).getTime() : null;
  const elapsedSec =
    startedMs && !Number.isNaN(startedMs)
      ? Math.max(0, Math.floor((liveNow - startedMs) / 1000))
      : null;
  const stages = isVisualRework
    ? [
        "1. Context & Screenshots",
        "2. Vision Diagnosis & Patch",
        "3. Static & Test Verify",
        "4. Git Checkpoint",
      ]
    : [
        "1. Load Workspace",
        "2. AI Patch Generation",
        "3. Static & Test Verify",
        "4. Git Checkpoint",
      ];

  return (
    <div
      className="verification-box stack"
      role="status"
      aria-live="polite"
      style={{
        gap: "0.65rem",
        borderColor: "var(--accent, #38bdf8)",
        background: "rgba(56, 189, 248, 0.08)",
      }}
    >
      <div className="space-between" style={{ alignItems: "center" }}>
        <div className="row" style={{ alignItems: "center", gap: "0.5rem" }}>
          <span
            className="health-dot ok"
            style={{
              background: "var(--accent, #38bdf8)",
              boxShadow: "0 0 8px var(--accent, #38bdf8)",
            }}
          />
          <strong>
            {isVisualRework
              ? "Visual Rework Agent Re-Engineering..."
              : isIterate
              ? "Re-Engineering Workspace..."
              : "Pipeline Executing..."}
          </strong>
        </div>
        <span className="muted" style={{ fontSize: "12px", fontFamily: "monospace" }}>
          {elapsedSec !== null ? `Elapsed: ${elapsedSec}s` : "Live"} · Auto-refreshing every 2s
        </span>
      </div>
      {activeTask ? (
        <>
          <div style={{ fontSize: "13px" }}>
            <strong>Active Step:</strong> {activeTask.sequence + 1}. {activeTask.title}{" "}
            <span className="muted">(Role: {activeTask.agent_role})</span>
          </div>
          {activeTask.result_summary && (
            <div
              style={{
                fontSize: "12.5px",
                color: "var(--accent, #38bdf8)",
                fontFamily: "monospace",
              }}
            >
              ▸ {activeTask.result_summary}
            </div>
          )}
        </>
      ) : (
        <div className="muted" style={{ fontSize: "13px" }}>
          ▸ Initializing background worker and preparing workspace...
        </div>
      )}
      {isIterate && (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(4, minmax(0, 1fr))",
            gap: "6px",
            marginTop: "2px",
          }}
        >
          {stages.map((label, i) => {
            const stageNum = i + 1;
            const isDone = stageNum < currentStage;
            const isActive = stageNum === currentStage;
            return (
              <div
                key={label}
                style={{
                  padding: "5px 8px",
                  borderRadius: "6px",
                  fontSize: "11px",
                  fontWeight: isActive ? 700 : 500,
                  textAlign: "center",
                  border: `1px solid ${
                    isActive
                      ? "var(--accent, #38bdf8)"
                      : isDone
                      ? "#22c55e"
                      : "var(--border, #334155)"
                  }`,
                  background: isActive
                    ? "rgba(56, 189, 248, 0.18)"
                    : isDone
                    ? "rgba(34, 197, 94, 0.14)"
                    : "transparent",
                  color: isActive
                    ? "var(--text, #f8fafc)"
                    : isDone
                    ? "#4ade80"
                    : "var(--muted, #94a3b8)",
                }}
              >
                {isDone ? "✓ " : isActive ? "● " : ""}
                {label}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
