"use client";

import { useMemo, useState } from "react";
import type { RunSummary } from "@/lib/api";
import { resolveProfileForRun } from "@/lib/workspace-profiles";

export type RunFilter = "all" | "build_new" | "ingest_existing" | "awaiting_approval" | "failed";

export interface RunListProps {
  runs: RunSummary[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onDelete?: (run: RunSummary) => void;
  showProfileTags?: boolean;
}

const FILTER_OPTIONS: ReadonlyArray<readonly [RunFilter, string]> = [
  ["all", "All"],
  ["build_new", "Build"],
  ["ingest_existing", "Ingest"],
  ["awaiting_approval", "Gate"],
  ["failed", "Failed"],
];

export function RunList({
  runs,
  selectedId,
  onSelect,
  onDelete,
  showProfileTags = true,
}: RunListProps) {
  const [filter, setFilter] = useState<RunFilter>("all");

  const filteredRuns = useMemo(() => {
    if (filter === "all") return runs;
    if (filter === "build_new" || filter === "ingest_existing") {
      return runs.filter((r) => r.mode === filter);
    }
    return runs.filter((r) => r.status === filter);
  }, [runs, filter]);

  return (
    <section className="card stack" style={{ gap: 10 }}>
      <div className="space-between">
        <h2 style={{ margin: 0 }}>Runs ({filteredRuns.length})</h2>
      </div>
      <div className="row" role="group" aria-label="Filter runs">
        {FILTER_OPTIONS.map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={`chip ${filter === key ? "active" : ""}`}
            aria-pressed={filter === key}
            onClick={() => setFilter(key)}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="stack" style={{ gap: 8 }}>
        {filteredRuns.length === 0 && <div className="muted">No matching runs.</div>}
        {filteredRuns.map((r) => {
          const isSelected = selectedId === r.id;
          const profileTag = showProfileTags ? ` · ${resolveProfileForRun(r).shortTitle}` : "";
          const itemButton = (
            <button
              key={r.id}
              type="button"
              className={`run-item ${isSelected ? "active" : ""}`}
              aria-current={isSelected ? "true" : undefined}
              onClick={() => onSelect(r.id)}
              style={onDelete ? { flex: 1, minWidth: 0 } : undefined}
            >
              <div className="space-between">
                <strong>{r.project_name}</strong>
                <span className={`badge ${r.status}`}>{r.status}</span>
              </div>
              <div className="meta">
                {r.mode}
                {profileTag} · {r.prompt_tokens + r.completion_tokens} tok · ${r.estimated_cost_usd}
              </div>
            </button>
          );

          if (!onDelete) {
            return itemButton;
          }

          return (
            <div key={r.id} className="row" style={{ alignItems: "stretch", gap: 6 }}>
              {itemButton}
              <button
                type="button"
                className="secondary"
                style={{ padding: "4px 8px", fontSize: 12, whiteSpace: "nowrap" }}
                aria-label={`Delete ${r.project_name}`}
                onClick={() => onDelete(r)}
              >
                Delete
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
