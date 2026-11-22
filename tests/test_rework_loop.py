"""Tests for Phase 6B: reviewer feedback rework loop on changes_requested."""

from sqlalchemy import select

from factory.db.models import Artifact, GateDecision, Run
from factory.llm import FakeLLMClient
from factory.llm.demo import demo_responder
from factory.pipelines import DESIGN_REVIEW_GATE, execute_run
from factory.schemas import GateDecisionType, RunStatus


async def test_changes_requested_reworks_gated_task_and_creates_v2(tmp_path, db_session):
    llm = FakeLLMClient(fallback=demo_responder)
    run = Run(project_name="rework-api", prompt="Build a todo API")
    db_session.add(run)
    await db_session.commit()

    # Step 1: PM + Architect run, then pause at design_review with architecture v1.
    s1 = await execute_run(db_session, run.id, llm, tmp_path)
    assert s1["status"] == RunStatus.AWAITING_APPROVAL.value
    assert len(llm.calls) == 2

    # Reviewer requests changes with specific feedback.
    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name=DESIGN_REVIEW_GATE,
            decision=GateDecisionType.CHANGES_REQUESTED.value,
            comment="Switch storage from in-memory to PostgreSQL and add pagination.",
        )
    )
    await db_session.commit()

    # Step 2: Resuming re-runs ONLY Architect with the reviewer's feedback, producing v2,
    # and pauses again at design_review for the human to inspect v2.
    s2 = await execute_run(db_session, run.id, llm, tmp_path)
    assert s2["status"] == RunStatus.AWAITING_APPROVAL.value
    assert len(llm.calls) == 3
    assert "Switch storage from in-memory to PostgreSQL" in llm.calls[2][1].content

    arch_versions = list(
        (
            await db_session.execute(
                select(Artifact)
                .where(Artifact.run_id == run.id, Artifact.name == "architecture")
                .order_by(Artifact.version.asc())
            )
        ).scalars()
    )
    assert [a.version for a in arch_versions] == [1, 2]

    # Step 3: Reviewer approves v2 -> remaining steps run to completion.
    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name=DESIGN_REVIEW_GATE,
            decision=GateDecisionType.APPROVED.value,
            comment="Looks great now.",
        )
    )
    await db_session.commit()

    s3 = await execute_run(db_session, run.id, llm, tmp_path)
    assert s3["status"] == RunStatus.COMPLETED.value
    assert len(llm.calls) == 5  # PM + Arch v1 + Arch v2 + Tech Lead + Backend (QA passes on try 1)


async def test_changes_requested_over_http(client):
    run_id = (
        await client.post(
            "/runs", json={"project_name": "rework-http", "prompt": "Build a todo API"}
        )
    ).json()["id"]

    await client.post(f"/runs/{run_id}/start")
    assert (await client.get(f"/runs/{run_id}")).json()["status"] == "awaiting_approval"

    gate = await client.post(
        f"/runs/{run_id}/gates",
        json={
            "gate_name": "design_review",
            "decision": "changes_requested",
            "comment": "Add rate limiting section",
        },
    )
    assert gate.status_code == 201
    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 202

    detail = (await client.get(f"/runs/{run_id}")).json()
    assert detail["status"] == "awaiting_approval"
    arch_arts = [a for a in detail["artifacts"] if a["name"] == "architecture"]
    assert sorted(a["version"] for a in arch_arts) == [1, 2]
