"use client";

import type { RunDetail } from "@/lib/api";

export interface RunTaskTimelineProps {
  detail: RunDetail;
  busy: boolean;
  allowRollback: boolean;
  onRollback: (taskId: string, taskTitle: string, stepNumber: number) => void;
}

export function RunTaskTimeline({
  detail,
  busy,
  allowRollback,
  onRollback,
}: RunTaskTimelineProps) {
  return (
    <>
      <div className="card">
        <h2>Tasks ({detail.tasks.length})</h2>
        <div className="stack" style={{ gap: 8 }}>
          {detail.tasks.length === 0 && <div className="muted">No tasks yet.</div>}
          {detail.tasks.map((t) => (
            <div key={t.id} className="task-row">
              <div className="space-between">
                <strong>
                  {t.sequence + 1}. {t.title}
                </strong>
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  {allowRollback && t.status === "completed" && detail.status !== "running" && (
                    <button
                      type="button"
                      className="secondary"
                      style={{ padding: "2px 8px", fontSize: "11px" }}
                      onClick={() => onRollback(t.id, t.title, t.sequence + 1)}
                      disabled={busy}
                      title={`Roll back workspace files and reset subsequent tasks back to Step ${t.sequence + 1}`}
                    >
                      ↺ Revert to this step
                    </button>
                  )}
                  <span className={`badge ${t.status}`}>{t.status}</span>
                </div>
              </div>
              <div className="muted" style={{ marginTop: 4 }}>
                Role: {t.agent_role} · Tokens: {t.prompt_tokens + t.completion_tokens} · $
                {t.estimated_cost_usd}
              </div>
              {t.result_summary && (
                <div style={{ fontSize: 13, marginTop: 6 }}>{t.result_summary}</div>
              )}
            </div>
          ))}
        </div>
      </div>

      {detail.gate_decisions.length > 0 && (
        <div className="card">
          <h2>Gate History ({detail.gate_decisions.length})</h2>
          <div className="stack" style={{ gap: 8 }}>
            {detail.gate_decisions.map((g) => (
              <div key={g.id} className="task-row">
                <div className="space-between">
                  <strong>{g.gate_name}</strong>
                  <span className={`badge ${g.decision}`}>{g.decision}</span>
                </div>
                <div className="muted" style={{ marginTop: 4 }}>
                  By: {g.decided_by} · {new Date(g.created_at).toLocaleString()}
                </div>
                {g.comment && <div style={{ fontSize: 13, marginTop: 6 }}>{g.comment}</div>}
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  );
}
