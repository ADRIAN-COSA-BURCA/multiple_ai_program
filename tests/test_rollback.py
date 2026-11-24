from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from factory.db.models import Artifact, Run, Task
from factory.tools.git import GitError, GitTool


def test_git_tool_log_entries_and_rollback(tmp_path: Path):
    ws_dir = tmp_path / "ws_rollback"
    ws_dir.mkdir()

    tool = GitTool(ws_dir)
    tool.ensure_repo()

    (ws_dir / "docs").mkdir()
    (ws_dir / "docs" / "prd.md").write_text("# PRD\n")
    c1 = tool.commit_all("01 product_manager: Product Requirements")
    assert c1 is not None

    (ws_dir / "docs" / "architecture.md").write_text("# Architecture\n")
    c2 = tool.commit_all("02 architect: System Architecture")
    assert c2 is not None

    (ws_dir / "app.py").write_text("print('backend')\n")
    c3 = tool.commit_all("03 backend: Backend Implementation")
    assert c3 is not None

    entries = tool.log_entries()
    assert len(entries) == 3
    assert entries[0].subject.startswith("01 product_manager")
    assert entries[1].subject.startswith("02 architect")
    assert entries[2].subject.startswith("03 backend")

    # Find commit for task sequence 1 (architect)
    arch_commit = tool.find_commit_for_task(1)
    assert arch_commit == entries[1].hash

    # Rollback to architect commit
    tool.rollback_to(arch_commit)

    # Verify app.py is gone and docs/architecture.md is present
    assert not (ws_dir / "app.py").exists()
    assert (ws_dir / "docs" / "architecture.md").exists()
    assert (ws_dir / "docs" / "prd.md").exists()
    assert tool.head_sha(short=True) == entries[1].short_hash


def test_git_rollback_invalid_commit(tmp_path: Path):
    ws_dir = tmp_path / "ws_invalid"
    ws_dir.mkdir()
    tool = GitTool(ws_dir)
    tool.ensure_repo()
    (ws_dir / "README.md").write_text("# Hi\n")
    tool.commit_all("Initial")

    with pytest.raises(GitError, match="does not exist"):
        tool.rollback_to("deadbeef12345678")


async def test_api_checkpoints_and_rollback_endpoint(client, db_session, workspaces_dir: Path):
    # 1. Create a run via API
    resp = await client.post(
        "/runs",
        json={"project_name": "rollback-test", "prompt": "Test rollback flow"},
    )
    assert resp.status_code == 201
    run_id = resp.json()["id"]

    ws_dir = workspaces_dir / run_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    tool = GitTool(ws_dir)
    tool.ensure_repo()

    # Create 3 task records in DB
    t1 = Task(
        run_id=run_id,
        sequence=0,
        title="Write PRD",
        agent_role="product_manager",
        status="completed",
    )
    t2 = Task(
        run_id=run_id,
        sequence=1,
        title="Architecture",
        agent_role="architect",
        status="completed",
    )
    t3 = Task(
        run_id=run_id,
        sequence=2,
        title="Backend Code",
        agent_role="backend",
        status="completed",
    )
    db_session.add_all([t1, t2, t3])
    await db_session.flush()

    # Commit workspace files corresponding to each task
    (ws_dir / "docs").mkdir(exist_ok=True)
    (ws_dir / "docs" / "prd.md").write_text("# PRD\n")
    tool.commit_all("01 product_manager: Write PRD")

    (ws_dir / "docs" / "arch.md").write_text("# Arch\n")
    tool.commit_all("02 architect: Architecture")

    (ws_dir / "main.py").write_text("print('hello')\n")
    tool.commit_all("03 backend: Backend Code")

    # Add an artifact for task 3
    art3 = Artifact(
        run_id=run_id,
        task_id=t3.id,
        name="backend_file",
        artifact_type="code",
        version=1,
        path="main.py",
        content_sha256="abc",
        size_bytes=14,
    )
    db_session.add(art3)
    await db_session.commit()

    # 2. Test GET /runs/{run_id}/checkpoints
    chk_resp = await client.get(f"/runs/{run_id}/checkpoints")
    assert chk_resp.status_code == 200
    chk_data = chk_resp.json()
    assert len(chk_data["checkpoints"]) == 3
    assert chk_data["checkpoints"][-1]["is_current"] is True

    # 3. Test POST /runs/{run_id}/rollback to task 2 (Architecture, sequence 1)
    rb_resp = await client.post(
        f"/runs/{run_id}/rollback",
        json={"task_id": t2.id},
    )
    assert rb_resp.status_code == 200, rb_resp.text
    rb_data = rb_resp.json()
    assert rb_data["success"] is True
    assert rb_data["rolled_back_tasks_count"] == 1
    assert "Successfully rolled back" in rb_data["message"]

    # Verify task 3 is reset to pending
    await db_session.refresh(t3)
    assert t3.status == "pending"

    # Verify task 3 artifact was removed from DB
    art_count = (
        await db_session.execute(select(Artifact).where(Artifact.task_id == t3.id))
    ).scalars().all()
    assert len(art_count) == 0

    # Verify file on disk is removed by git clean / reset
    assert not (ws_dir / "main.py").exists()
    assert (ws_dir / "docs" / "arch.md").exists()

    # 4. Verify run status is pending (ready to be resumed)
    run_obj = await db_session.get(Run, run_id)
    assert run_obj.status == "pending"
