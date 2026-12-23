"""Stage E3 tests: Multi-Stage Programme Mode parser, 5-gate enforcement, shared workspace."""

from __future__ import annotations

from pathlib import Path

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import Artifact, Run, Task
from factory.schemas.common import AgentRole, ArtifactType, RunStatus, TaskStatus
from factory.tools.git import GitTool

SAMPLE_STAGES_MD = """# NEXUS AI Delivery Stages

## Stage 1: Foundation & Docker Scaffold
Bootstrap FastAPI, Postgres + pgvector, and health endpoints.
- docker-compose.yml
- backend/app/main.py

## Stage 2: Authentication & RBAC
Implement Argon2id passwords and JWT roles.
- backend/app/auth/security.py
- tests/test_auth.py
"""


async def test_parse_stages_plan_endpoint(client: AsyncClient):
    resp = await client.post("/programmes/parse-plan", json={"markdown": SAMPLE_STAGES_MD})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["stages"]) == 2
    assert data["stages"][0]["stage_number"] == 1
    assert data["stages"][0]["title"] == "Foundation & Docker Scaffold"
    assert "docker-compose.yml" in data["stages"][0]["expected_outputs"]
    assert data["stages"][1]["stage_number"] == 2
    assert data["stages"][1]["title"] == "Authentication & RBAC"


async def test_programme_lifecycle_gates_and_shared_workspace(
    client: AsyncClient,
    db_session: AsyncSession,
):
    parsed = (
        await client.post("/programmes/parse-plan", json={"markdown": SAMPLE_STAGES_MD})
    ).json()["stages"]

    # 1. Create programme
    create_resp = await client.post(
        "/programmes",
        json={
            "name": "NEXUS AI Platform",
            "description": "Enterprise AI workspace",
            "master_plan_md": "# Master Plan\nFastAPI + React + pgvector",
            "stages": parsed,
        },
    )
    assert create_resp.status_code == 201
    prog = create_resp.json()
    prog_id = prog["id"]
    assert prog["total_stages"] == 2
    assert prog["approved_stages"] == 0
    stage1_id = prog["stages"][0]["id"]
    stage2_id = prog["stages"][1]["id"]

    # 2. Attempting to launch Stage 2 before Stage 1 is approved MUST fail with 409
    blocked = await client.post(f"/programmes/{prog_id}/stages/{stage2_id}/launch", json={})
    assert blocked.status_code == 409
    assert "Stage 1" in blocked.json()["detail"]

    # 3. Launch Stage 1 -> creates build_new Run in shared programmes/<slug> workspace
    launch1 = await client.post(f"/programmes/{prog_id}/stages/{stage1_id}/launch", json={})
    assert launch1.status_code == 200
    l1 = launch1.json()
    assert l1["mode"] == "build_new"
    assert l1["target_dir"] == f"programmes/{prog['workspace_slug']}"

    # 4. Approve Stage 1 with 5-gate checklist + summary
    approve1 = await client.post(
        f"/programmes/{prog_id}/stages/{stage1_id}/approve",
        json={
            "gate_checks": {
                "artifacts_verified": True,
                "tests_passed": True,
                "contracts_synced": True,
                "security_reviewed": True,
            },
            "summary": "FastAPI + Postgres scaffold verified with 12 passing tests.",
        },
    )
    assert approve1.status_code == 200
    a1 = approve1.json()
    assert a1["approved_stages"] == 1
    assert a1["status"] == "in_progress"
    assert a1["stages"][0]["gate_checks"]["human_approved"] is True

    # 5. Launch Stage 2 -> shares same target_dir, ingest_existing, carries Stage 1 context
    launch2 = await client.post(f"/programmes/{prog_id}/stages/{stage2_id}/launch", json={})
    assert launch2.status_code == 200
    l2 = launch2.json()
    assert l2["mode"] == "ingest_existing"
    assert l2["target_dir"] == l1["target_dir"]

    run2 = await db_session.get(Run, l2["run_id"])
    assert run2 is not None
    assert "FastAPI + Postgres scaffold verified" in run2.prompt
    assert "Master Architecture Plan" in run2.prompt

    # 6. Approve Stage 2 -> Programme transitions to completed
    approve2 = await client.post(
        f"/programmes/{prog_id}/stages/{stage2_id}/approve",
        json={"gate_checks": {"tests_passed": True}, "summary": "Auth & RBAC complete."},
    )
    assert approve2.status_code == 200
    assert approve2.json()["status"] == "completed"
    assert approve2.json()["approved_stages"] == 2

    # 7. List & delete
    listed = (await client.get("/programmes")).json()
    assert any(p["id"] == prog_id for p in listed)
    del_resp = await client.delete(f"/programmes/{prog_id}")
    assert del_resp.status_code == 204


async def test_k1_auto_gate_sync_git_tag_and_rollback(
    client: AsyncClient,
    db_session: AsyncSession,
    workspaces_dir: Path,
):
    parsed = (
        await client.post("/programmes/parse-plan", json={"markdown": SAMPLE_STAGES_MD})
    ).json()["stages"]
    prog = (
        await client.post(
            "/programmes",
            json={"name": "NEXUS K1", "description": "K1 test", "stages": parsed},
        )
    ).json()
    prog_id = prog["id"]
    stage1_id = prog["stages"][0]["id"]
    stage2_id = prog["stages"][1]["id"]

    # 1. Launch Stage 1 and simulate completed Run with QA, Security & Contract Sync artifacts
    l1 = (await client.post(f"/programmes/{prog_id}/stages/{stage1_id}/launch", json={})).json()
    run1 = await db_session.get(Run, l1["run_id"])
    assert run1 is not None
    run1.status = RunStatus.COMPLETED.value
    db_session.add_all(
        [
            Task(
                run_id=run1.id,
                agent_role=AgentRole.QA.value,
                title="QA",
                status=TaskStatus.COMPLETED.value,
                result_summary="14 tests passed",
            ),
            Task(
                run_id=run1.id,
                agent_role=AgentRole.SECURITY.value,
                title="Security",
                status=TaskStatus.COMPLETED.value,
                result_summary="0 critical findings",
            ),
            Artifact(
                run_id=run1.id,
                name="api_contract_ts",
                artifact_type=ArtifactType.CODE.value,
                path="frontend/src/api/generated-types.ts",
                content_sha256="a" * 64,
                size_bytes=120,
            ),
        ]
    )
    await db_session.commit()

    # Write Stage 1 file into shared programme workspace
    ws_path = workspaces_dir / "programmes" / prog["workspace_slug"]
    ws_path.mkdir(parents=True, exist_ok=True)
    (ws_path / "stage1.txt").write_text("v1-stage1\n", encoding="utf-8")

    # 2. GET /programmes/{id} auto-syncs stage -> awaiting_approval & 4/5 gates with evidence
    synced = (await client.get(f"/programmes/{prog_id}")).json()
    s1 = synced["stages"][0]
    assert s1["status"] == "awaiting_approval"
    assert s1["gate_checks"]["artifacts_verified"] is True
    assert s1["gate_checks"]["tests_passed"] is True
    assert s1["gate_checks"]["contracts_synced"] is True
    assert s1["gate_checks"]["security_reviewed"] is True
    assert s1["gate_checks"]["human_approved"] is False
    assert "14 tests passed" in s1["auto_gate_evidence"]["tests_passed"]

    # 3. Approve Stage 1 -> creates git tag `stage-01`
    approved = (
        await client.post(
            f"/programmes/{prog_id}/stages/{stage1_id}/approve",
            json={"gate_checks": {}, "summary": "Stage 1 verified"},
        )
    ).json()
    assert approved["stages"][0]["git_tag"] == "stage-01"
    assert "stage-01" in GitTool(ws_path).list_tags()

    # 4. Launch Stage 2 and mutate shared workspace
    l2 = (await client.post(f"/programmes/{prog_id}/stages/{stage2_id}/launch", json={})).json()
    assert l2["mode"] == "ingest_existing"
    (ws_path / "stage2_broken.txt").write_text("bad change\n", encoding="utf-8")
    (ws_path / "stage1.txt").write_text("corrupted\n", encoding="utf-8")
    GitTool(ws_path).commit_all("stage 2 bad commit")

    # 5. Rollback to Stage 1 -> restores Git files & resets Stage 2 to pending
    rb = (await client.post(f"/programmes/{prog_id}/stages/{stage1_id}/rollback")).json()
    assert rb["rolled_back_to_stage"] == 1
    assert rb["git_tag"] == "stage-01"
    assert rb["reset_stage_numbers"] == [2]
    assert rb["programme"]["stages"][1]["status"] == "pending"
    assert rb["programme"]["stages"][1]["run_id"] is None
    assert (ws_path / "stage1.txt").read_text(encoding="utf-8") == "v1-stage1\n"
    assert not (ws_path / "stage2_broken.txt").exists()


async def test_k4_cross_stage_regression_guard_and_dossier_export(
    client: AsyncClient,
    db_session: AsyncSession,
):
    parsed = (
        await client.post("/programmes/parse-plan", json={"markdown": SAMPLE_STAGES_MD})
    ).json()["stages"]
    prog = (
        await client.post(
            "/programmes",
            json={"name": "NEXUS K4", "description": "Regression & Dossier", "stages": parsed},
        )
    ).json()
    prog_id = prog["id"]
    stage1_id = prog["stages"][0]["id"]
    stage2_id = prog["stages"][1]["id"]

    # Stage 1 passes 14 tests and is approved -> establishes baseline = 14
    l1 = (await client.post(f"/programmes/{prog_id}/stages/{stage1_id}/launch", json={})).json()
    run1 = await db_session.get(Run, l1["run_id"])
    assert run1 is not None
    run1.status = RunStatus.COMPLETED.value
    run1.prompt_tokens = 1000
    run1.completion_tokens = 500
    db_session.add(
        Task(
            run_id=run1.id,
            agent_role=AgentRole.QA.value,
            title="QA Stage 1",
            status=TaskStatus.COMPLETED.value,
            result_summary="All checks passed (pytest) — 14 passed, 0 failed",
        )
    )
    await db_session.commit()
    await client.post(
        f"/programmes/{prog_id}/stages/{stage1_id}/approve",
        json={"gate_checks": {}, "summary": "Stage 1 baseline 14 tests"},
    )

    # Stage 2 drops to 10 passing tests -> MUST flag regression and block auto tests_passed
    l2 = (await client.post(f"/programmes/{prog_id}/stages/{stage2_id}/launch", json={})).json()
    run2 = await db_session.get(Run, l2["run_id"])
    assert run2 is not None
    run2.status = RunStatus.COMPLETED.value
    run2.prompt_tokens = 800
    run2.completion_tokens = 400
    db_session.add(
        Task(
            run_id=run2.id,
            agent_role=AgentRole.QA.value,
            title="QA Stage 2",
            status=TaskStatus.COMPLETED.value,
            result_summary="All checks passed (pytest) — 10 passed, 0 failed",
        )
    )
    await db_session.commit()

    detail = (await client.get(f"/programmes/{prog_id}")).json()
    s2 = detail["stages"][1]
    assert s2["tests_passed_count"] == 10
    assert s2["baseline_tests_expected"] == 14
    assert s2["regression_detected"] is True
    assert "Regression detected: 10" in (s2["regression_warning"] or "")
    assert s2["gate_checks"]["tests_passed"] is False

    # Export Executive Delivery Dossier
    dossier = (await client.get(f"/programmes/{prog_id}/dossier")).json()
    assert dossier["filename"].endswith("-delivery-dossier.md")
    assert dossier["total_prompt_tokens"] == 1800
    assert dossier["total_completion_tokens"] == 900
    assert "# Executive Delivery Dossier — NEXUS K4" in dossier["markdown"]
    assert "⚠ REGRESSION" in dossier["markdown"]
