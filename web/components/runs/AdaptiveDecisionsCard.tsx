"use client";

import { useEffect, useState } from "react";
import { getRunAdaptiveDecisions, type AdaptiveDecisionItem } from "@/lib/agents-api";

export interface AdaptiveDecisionsCardProps {
  runId: string;
  revisionKey: string;
}

export function AdaptiveDecisionsCard({ runId, revisionKey }: AdaptiveDecisionsCardProps) {
  const [decisions, setDecisions] = useState<AdaptiveDecisionItem[]>([]);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    let active = true;
    void getRunAdaptiveDecisions(runId)
      .then((rows) => {
        if (active) setDecisions(rows);
      })
      .catch(() => {
        // Silently ignore if endpoint unavailable
      });
    return () => {
      active = false;
    };
  }, [runId, revisionKey]);

  if (decisions.length === 0) return null;

  return (
    <div className="card stack" style={{ gap: 10 }}>
      <div className="space-between">
        <div className="row" style={{ gap: 8, alignItems: "center" }}>
          <h2 style={{ margin: 0 }}>Adaptive Decisions ({decisions.length})</h2>
          <span className="badge">AAIE</span>
        </div>
        <button
          type="button"
          className="secondary"
          style={{ padding: "3px 10px", fontSize: 12 }}
          onClick={() => setCollapsed((v) => !v)}
        >
          {collapsed ? "Show Timeline" : "Hide"}
        </button>
      </div>

      {!collapsed && (
        <div className="stack" style={{ gap: 8 }}>
          {decisions.map((d) => (
            <div key={d.id} className="task-row">
              <div className="space-between" style={{ gap: 8, flexWrap: "wrap" }}>
                <div className="row" style={{ gap: 6, alignItems: "center" }}>
                  <strong>{d.decision_type.replace(/_/g, " ")}</strong>
                  {d.selected_profile_key && (
                    <span className="badge passed">{d.selected_profile_key}</span>
                  )}
                  {d.failure_category && (
                    <span className="badge failed">{d.failure_category}</span>
                  )}
                </div>
                <span className="muted" style={{ fontSize: 11.5 }}>
                  {new Date(d.created_at).toLocaleTimeString()}
                </span>
              </div>
              <div style={{ fontSize: 12.5, marginTop: 4 }}>{d.reason}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
