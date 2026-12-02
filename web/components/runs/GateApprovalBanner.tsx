"use client";

import { useState } from "react";
import type { GateDecisionType } from "@/lib/api";

export interface GateApprovalBannerProps {
  gateName: string;
  busy: boolean;
  onDecision: (decision: GateDecisionType, comment: string) => Promise<boolean>;
}

export function GateApprovalBanner({ gateName, busy, onDecision }: GateApprovalBannerProps) {
  const [comment, setComment] = useState("");

  async function handleClick(decision: GateDecisionType) {
    const ok = await onDecision(decision, comment);
    if (ok) {
      setComment("");
    }
  }

  return (
    <div className="gate-banner stack" role="region" aria-label="Human approval gate">
      <div>
        <strong>Human Gate: {gateName}</strong>
        <div className="muted">
          Review the generated documents below, then approve to continue or reject to cancel the run.
        </div>
      </div>
      <div>
        <label htmlFor="comment">Reviewer comment (optional)</label>
        <input
          id="comment"
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder="Looks good / reason for rejection..."
        />
      </div>
      <div className="row">
        <button
          type="button"
          className="approve"
          onClick={() => void handleClick("approved")}
          disabled={busy}
        >
          Approve &amp; Resume
        </button>
        <button
          type="button"
          className="rework"
          onClick={() => void handleClick("changes_requested")}
          disabled={busy}
        >
          Request Changes &amp; Rework
        </button>
        <button
          type="button"
          className="reject"
          onClick={() => void handleClick("rejected")}
          disabled={busy}
        >
          Reject &amp; Cancel
        </button>
      </div>
    </div>
  );
}
