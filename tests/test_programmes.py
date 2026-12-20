"""Stage E3 tests: Multi-Stage Programme Mode parser, 5-gate enforcement, shared workspace."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import Run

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
