"""Tests for Part 2: Policy-as-Code Smart Approval Gates (.factory/approvals.yml)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from factory.db.models import GateDecision, Run
from factory.llm.demo import demo_responder
from factory.llm.fake import FakeLLMClient
from factory.orchestrator import FactoryOrchestrator, TaskStep
from factory.pipelines.build_new import DESIGN_REVIEW_GATE, build_registry
from factory.schemas.common import AgentRole, GateDecisionType, RunMode, RunStatus
from factory.tools.approvals import (
    ApprovalPolicy,
    evaluate_gate_policy,
    load_approval_policy,
    write_default_approvals_policy,
)


def test_load_approval_policy_opt_in_and_fallback(tmp_path):
    """Without .factory/approvals.yml, returns None unless allow_default_fallback=True."""
    policy, src = load_approval_policy(tmp_path, allow_default_fallback=False)
    assert policy is None
    assert src == "none"

    fallback, src2 = load_approval_policy(tmp_path, allow_default_fallback=True)
    assert fallback is not None
    assert src2 == "default"

    write_default_approvals_policy(tmp_path)
    loaded, src3 = load_approval_policy(tmp_path, allow_default_fallback=False)
    assert loaded is not None
    assert src3 == ".factory/approvals.yml"
    assert loaded.auto_approve_low_risk is True


def test_evaluate_gate_policy_auto_approves_low_risk():
    """Low-risk static/UI/CRUD changes with 0 triggers are auto-approved deterministically."""
    policy = ApprovalPolicy()
    res = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="design_review",
        prompt="Build a lightweight personal notes web app with dark theme",
        changed_paths=["frontend/index.html", "frontend/styles.css", "app/main.py"],
        design_text="Simple FastAPI + SQLite CRUD endpoints with vanilla JS.",
    )
    assert res.auto_approved is True
    assert res.matched_sensitive_paths == []
    assert res.matched_sensitive_keywords == []


def test_evaluate_gate_policy_blocks_sensitive_paths_keywords_and_findings():
    """Auth paths, migrations, sensitive keywords, excess files, and verified blockers require human approval."""
    policy = ApprovalPolicy(max_auto_approve_files=5)

    # 1. Sensitive path trigger
    res_path = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="design_review",
        prompt="Update helper",
        changed_paths=["app/auth/jwt.py", "alembic/versions/001_init.py"],
    )
    assert res_path.auto_approved is False
    assert "app/auth/jwt.py" in res_path.matched_sensitive_paths
    assert "alembic/versions/001_init.py" in res_path.matched_sensitive_paths

    # 2. Sensitive keyword trigger
    res_kw = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="design_review",
        prompt="Add OAuth2 authentication and Stripe billing checkout",
        changed_paths=["app/main.py"],
    )
    assert res_kw.auto_approved is False
    assert any(k in ("authentication", "billing", "stripe") for k in res_kw.matched_sensitive_keywords)

    # 3. Verified CRITICAL/HIGH finding in security_review.md
    res_sec = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="release_review",
        prompt="Simple calculator app",
        changed_paths=["app/main.py"],
        security_review_text="### 1. [CRITICAL | SECURITY | VERIFIED] SQL Injection",
    )
    assert res_sec.auto_approved is False
    assert any("CRITICAL/HIGH" in r for r in res_sec.reasons)

    # 4. File count limit trigger
    res_count = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="design_review",
        prompt="Simple static site",
        changed_paths=[f"frontend/page_{i}.html" for i in range(6)],
    )
    assert res_count.auto_approved is False
    assert any("max_auto_approve_files" in r for r in res_count.reasons)


@pytest.mark.asyncio
async def test_orchestrator_smart_gate_auto_approves_low_risk_run(db_session, tmp_path):
    """End-to-end: with .factory/approvals.yml in workspace, a low-risk run auto-approves design_review."""
    run = Run(
        project_name="QuickCalc",
        prompt="Build a simple static calculator page with dark mode",
        mode=RunMode.BUILD_NEW.value,
        status=RunStatus.PENDING.value,
    )
    db_session.add(run)
    await db_session.commit()

    ws_dir = tmp_path / run.id
    ws_dir.mkdir(parents=True, exist_ok=True)
    write_default_approvals_policy(ws_dir)

    steps = [
        TaskStep(
            agent_role=AgentRole.PRODUCT_MANAGER,
            title="Write PRD",
            description="Write PRD",
        ),
        TaskStep(
            agent_role=AgentRole.ARCHITECT,
            title="Design architecture",
            description="Design architecture",
            gate_after=DESIGN_REVIEW_GATE,
        ),
        TaskStep(
            agent_role=AgentRole.TECH_LEAD,
            title="Plan tasks",
            description="Plan tasks",
        ),
    ]

    orch = FactoryOrchestrator(
        db_session,
        build_registry(FakeLLMClient(fallback=demo_responder)),
        tmp_path,
        git_commits=False,
    )
    final_state = await orch.start_run(run.id, steps)

    # Low-risk run should auto-approve design_review and finish COMPLETED without pausing!
    assert final_state["status"] == RunStatus.COMPLETED.value

    decisions = (
        await db_session.execute(
            select(GateDecision).where(GateDecision.run_id == run.id)
        )
    ).scalars().all()
    assert len(decisions) == 1
    assert decisions[0].gate_name == DESIGN_REVIEW_GATE
    assert decisions[0].decision == GateDecisionType.APPROVED.value
    assert decisions[0].decided_by == "policy:.factory/approvals.yml"


@pytest.mark.asyncio
async def test_orchestrator_smart_gate_pauses_on_sensitive_prompt(db_session, tmp_path):
    """End-to-end: with .factory/approvals.yml, a high-risk prompt (auth/billing) MUST pause for human approval."""
    run = Run(
        project_name="PayAuth",
        prompt="Build a SaaS app with JWT authentication and Stripe billing",
        mode=RunMode.BUILD_NEW.value,
        status=RunStatus.PENDING.value,
    )
    db_session.add(run)
    await db_session.commit()

    ws_dir = tmp_path / run.id
    ws_dir.mkdir(parents=True, exist_ok=True)
    write_default_approvals_policy(ws_dir)

    steps = [
        TaskStep(
            agent_role=AgentRole.PRODUCT_MANAGER,
            title="Write PRD",
            description="Write PRD",
        ),
        TaskStep(
            agent_role=AgentRole.ARCHITECT,
            title="Design architecture",
            description="Design architecture",
            gate_after=DESIGN_REVIEW_GATE,
        ),
        TaskStep(
            agent_role=AgentRole.TECH_LEAD,
            title="Plan tasks",
            description="Plan tasks",
        ),
    ]

    orch = FactoryOrchestrator(
        db_session,
        build_registry(FakeLLMClient(fallback=demo_responder)),
        tmp_path,
        git_commits=False,
    )
    state = await orch.start_run(run.id, steps)

    assert state["status"] == RunStatus.AWAITING_APPROVAL.value
    assert state["pending_gate_name"] == DESIGN_REVIEW_GATE
