"use client";

import React, { useEffect, useState } from "react";
import { getRunTelemetry, type RunTelemetry } from "@/lib/api";

export interface ExecutionTelemetryCardProps {
  runId: string;
  revisionKey: string;
}

export function ExecutionTelemetryCard({ runId, revisionKey }: ExecutionTelemetryCardProps) {
  const [data, setData] = useState<RunTelemetry | null>(null);
  const [expanded, setExpanded] = useState(true);

  useEffect(() => {
    let active = true;
    void getRunTelemetry(runId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setData(null);
      });
    return () => {
      active = false;
    };
  }, [runId, revisionKey]);

  const hasWaves = Boolean(data && data.subtask_waves.length > 0);
  const hasTools = Boolean(data && data.tool_audit.length > 0);
  const hasContract = Boolean(data && data.contract_sync);

  if (!data || (!hasWaves && !hasTools && !hasContract)) {
    return null;
  }

  const totalSubtasks = data.subtask_waves.reduce((acc, g) => acc + g.subtasks.length, 0);

  return (
    <div className="card" style={{ padding: "1rem 1.25rem" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "0.75rem",
          flexWrap: "wrap",
        }}
      >
        <div>
          <h3 style={{ margin: 0, fontSize: "1rem" }}>
            Enterprise Execution Telemetry (E1 · E2 · E4)
          </h3>
          <div className="muted" style={{ fontSize: "0.8rem", marginTop: "0.15rem" }}>
            {hasWaves && `${totalSubtasks} sub-task wave(s)`}
            {hasWaves && (hasTools || hasContract) ? " · " : ""}
            {hasTools && `${data.tool_audit.length} sandboxed tool call(s)`}
            {hasTools && hasContract ? " · " : ""}
            {hasContract &&
              data.contract_sync &&
              `${data.contract_sync.schemas_count} TS schema(s), ${data.contract_sync.endpoints_count} endpoint(s) synced`}
          </div>
        </div>
        <button
          type="button"
          className="secondary"
          onClick={() => setExpanded((v) => !v)}
          style={{ fontSize: "0.8rem", padding: "0.3rem 0.65rem" }}
        >
          {expanded ? "Hide Details" : "Show Details"}
        </button>
      </div>

      {expanded && (
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "1rem",
            marginTop: "0.9rem",
          }}
        >
          {/* Stage E2: Per-Task Sub-Task Waves */}
          {hasWaves && (
            <div>
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginBottom: "0.45rem" }}>
                E2 Per-Task Execution Waves
              </div>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
                  gap: "0.55rem",
                }}
              >
                {data.subtask_waves.flatMap((group) =>
                  group.subtasks.map((st) => (
                    <div
                      key={`${group.task_id}-${st.id}`}
                      style={{
                        border: "1px solid var(--border, #334155)",
                        borderRadius: 8,
                        padding: "0.6rem 0.75rem",
                        fontSize: "0.8rem",
                      }}
                    >
                      <div style={{ fontWeight: 600 }}>
                        [{st.id}] {st.title}
                      </div>
                      <div className="muted" style={{ fontSize: "0.75rem", marginTop: "0.2rem" }}>
                        {group.agent_role} · {st.mode} · {st.files_written.length} file(s) ·{" "}
                        {st.duration_ms}ms
                      </div>
                      <div className="muted" style={{ fontSize: "0.74rem", marginTop: "0.15rem" }}>
                        {st.prompt_tokens} in / {st.completion_tokens} out · ${st.estimated_cost_usd}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* Stage E4: Contract-First OpenAPI -> TypeScript Sync */}
          {hasContract && data.contract_sync && (
            <div>
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginBottom: "0.35rem" }}>
                E4 Contract-First OpenAPI → TypeScript Sync ({data.contract_sync.source})
              </div>
              <div
                style={{
                  display: "flex",
                  flexWrap: "wrap",
                  gap: "0.35rem",
                  marginBottom: "0.4rem",
                }}
              >
                {data.contract_sync.schema_names.map((name) => (
                  <span
                    key={name}
                    style={{
                      fontSize: "0.74rem",
                      padding: "0.15rem 0.45rem",
                      borderRadius: 4,
                      background: "rgba(59,130,246,0.14)",
                      fontFamily: "monospace",
                    }}
                  >
                    interface {name}
                  </span>
                ))}
              </div>
              {data.contract_sync.endpoints.length > 0 && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
                  {data.contract_sync.endpoints.map((ep) => (
                    <span
                      key={ep}
                      style={{
                        fontSize: "0.74rem",
                        padding: "0.15rem 0.45rem",
                        borderRadius: 4,
                        background: "rgba(34,197,94,0.12)",
                        fontFamily: "monospace",
                      }}
                    >
                      {ep}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Stage E1: Bounded Workspace Tool Loop Audit Log */}
          {hasTools && (
            <div>
              <div style={{ fontWeight: 600, fontSize: "0.86rem", marginBottom: "0.35rem" }}>
                E1 Sandboxed Tool Audit Log (OWASP LLM06 Guarded)
              </div>
              <div style={{ maxHeight: 200, overflowY: "auto", fontSize: "0.78rem" }}>
                <table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead>
                    <tr style={{ textAlign: "left", borderBottom: "1px solid var(--border, #334155)" }}>
                      <th style={{ padding: "0.3rem 0.4rem" }}>Turn</th>
                      <th style={{ padding: "0.3rem 0.4rem" }}>Tool</th>
                      <th style={{ padding: "0.3rem 0.4rem" }}>Target Path</th>
                      <th style={{ padding: "0.3rem 0.4rem" }}>Status</th>
                      <th style={{ padding: "0.3rem 0.4rem" }}>Bytes / Latency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.tool_audit.map((entry, idx) => (
                      <tr
                        key={`${entry.turn}-${entry.tool_name}-${idx}`}
                        style={{ borderBottom: "1px solid rgba(148,163,184,0.15)" }}
                      >
                        <td style={{ padding: "0.3rem 0.4rem" }}>
                          {entry.subtask_id ? `${entry.subtask_id}#${entry.turn}` : `#${entry.turn}`}
                        </td>
                        <td style={{ padding: "0.3rem 0.4rem", fontFamily: "monospace" }}>
                          {entry.tool_name}
                        </td>
                        <td style={{ padding: "0.3rem 0.4rem", fontFamily: "monospace" }}>
                          {entry.path || "—"}
                        </td>
                        <td style={{ padding: "0.3rem 0.4rem" }}>
                          {entry.ok ? "✓ OK" : `✕ Blocked: ${entry.error || "denied"}`}
                        </td>
                        <td style={{ padding: "0.3rem 0.4rem" }}>
                          {entry.bytes_processed} B · {entry.duration_ms}ms
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
