"""Deterministic failure classification & smart escalation policy (AAIE Stage 3).

Prevents blind retries and stops the platform from ever creating a new specialist
for missing credentials, runner outages, provider rate limits, or permission denials.
"""

from __future__ import annotations

import re
from typing import Literal

from factory.adaptive.matcher import match_task_capabilities
from factory.adaptive.schemas import TaskMatchRequest
from factory.schemas.common import FactoryModel

FailureCategory = Literal[
    "missing_credential",
    "runner_unavailable",
    "provider_error",
    "permission_denied",
    "budget_exceeded",
    "contract_mismatch",
    "capability_mismatch",
    "code_defect",
    "ambiguous_requirements",
    "unknown",
]

EscalationAction = Literal[
    "retry_same_agent",
    "fix_credentials_or_env",
    "pause_for_clarification",
    "recommend_new_specialist",
    "escalate_to_human",
]


class FailureClassifyRequest(FactoryModel):
    error_message: str
    prompt: str = ""
    files: list[str] = []
    workspace_profile: str | None = None


class FailureClassification(FactoryModel):
    category: FailureCategory
    recommended_action: EscalationAction
    should_create_specialist: bool = False
    reason: str
    matched_signal: str


_RULES: list[tuple[FailureCategory, EscalationAction, re.Pattern[str], str]] = [
    (
        "missing_credential",
        "fix_credentials_or_env",
        re.compile(
            r"(api[_\s-]?key|unauthorized|invalid[_\s-]?api|missing\s+credential|llm\s+is\s+not\s+configured|401)",
            re.IGNORECASE,
        ),
        "Missing or invalid provider credentials — configure API key in UI or .env.",
    ),
    (
        "runner_unavailable",
        "fix_credentials_or_env",
        re.compile(
            r"(runner\s+unavailable|connection\s+refused|docker\s+daemon|not_run|runner\s+timed\s+out|failed\s+to\s+connect\s+to\s+runner)",
            re.IGNORECASE,
        ),
        "Isolated test runner or Docker environment is unavailable — restore runner health.",
    ),
    (
        "provider_error",
        "retry_same_agent",
        re.compile(
            r"(rate\s*limit|429|503|service\s+unavailable|overloaded|readtimeout|timed\s+out|resource_exhausted|quota)",
            re.IGNORECASE,
        ),
        "Transient LLM provider rate-limit or timeout — retry same agent within bounded limits.",
    ),
    (
        "permission_denied",
        "escalate_to_human",
        re.compile(
            r"(ownershiperror|workspaceboundaryerror|path\s+traversal|permission\s+denied|forbidden|403|policy\s+violation)",
            re.IGNORECASE,
        ),
        "Workspace boundary, ownership, or governance policy blocked the operation.",
    ),
    (
        "budget_exceeded",
        "escalate_to_human",
        re.compile(r"(budget\s+exceeded|max\s+tokens\s+exceeded|cost\s+limit|max_attempts)", re.IGNORECASE),
        "Configured token, retry, or cost budget was reached — human review required.",
    ),
    (
        "contract_mismatch",
        "retry_same_agent",
        re.compile(
            r"(validationerror|pydantic|schema\s+mismatch|missing\s+required\s+field|api\s+contract|received\s+no\s+parsed\s+output)",
            re.IGNORECASE,
        ),
        "Structured output or API contract validation failed — retry with error feedback.",
    ),
    (
        "code_defect",
        "retry_same_agent",
        re.compile(
            r"(syntaxerror|importerror|modulenotfounderror|typeerror|attributeerror|assertionerror|pytest\s+failed|tsc\s+failed|compilation\s+error)",
            re.IGNORECASE,
        ),
        "Code or test defect detected during verification — route to QA/repair loop.",
    ),
]


def classify_failure(
    error_message: str,
    *,
    prompt: str = "",
    files: list[str] | None = None,
    workspace_profile: str | None = None,
) -> FailureClassification:
    """Deterministically classify a task failure and select a bounded escalation action (0 tokens)."""
    err = (error_message or "").strip()

    # 1. Check infrastructure, auth, policy, and transient provider errors FIRST.
    #    These must NEVER trigger dynamic specialist creation.
    for category, action, pattern, reason in _RULES:
        m = pattern.search(err)
        if m:
            return FailureClassification(
                category=category,
                recommended_action=action,
                should_create_specialist=False,
                reason=reason,
                matched_signal=m.group(0),
            )

    # 2. If not a known infra/code/provider issue, check whether the task has a genuine capability gap.
    if prompt.strip():
        match_res = match_task_capabilities(
            TaskMatchRequest(
                prompt=prompt,
                files=files or [],
                workspace_profile=workspace_profile,
            )
        )
        if match_res.gap_detected:
            return FailureClassification(
                category="capability_mismatch",
                recommended_action="recommend_new_specialist",
                should_create_specialist=True,
                reason=(
                    f"Task failed and matches uncovered domain(s): "
                    f"{', '.join(match_res.uncovered_capabilities)}. "
                    "Recommend drafting and validating a dedicated declarative specialist profile."
                ),
                matched_signal=",".join(match_res.uncovered_capabilities),
            )
        if match_res.diagnosis_category == "ambiguous_input":
            return FailureClassification(
                category="ambiguous_requirements",
                recommended_action="pause_for_clarification",
                should_create_specialist=False,
                reason="Requirements are under-specified — ask the user for clarification.",
                matched_signal="ambiguous_input",
            )

    return FailureClassification(
        category="unknown",
        recommended_action="escalate_to_human",
        should_create_specialist=False,
        reason="Unclassified failure — inspect task logs and decide whether to retry or modify prompt.",
        matched_signal="unclassified",
    )
