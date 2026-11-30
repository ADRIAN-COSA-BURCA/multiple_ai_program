"""Tests for Phase 4: repository intake, scanner/AST mapper, CodeAnalyst, and ingest pipeline."""

import pytest
import sqlalchemy as sa
from sqlalchemy import select

from factory.agents import AgentContext, CodeAnalystAgent
from factory.cli import main as cli_main
from factory.config import Settings, get_settings
from factory.db import models  # noqa: F401
from factory.db.base import Base
from factory.db.models import Artifact, GateDecision, Run, Task
from factory.db.session import get_engine, get_sessionmaker
from factory.ingestion import IntakeError, intake_repository, render_repo_map, scan_repository
from factory.llm import FakeLLMClient, create_llm_client
from factory.llm.demo import demo_responder
from factory.pipelines import GAP_REVIEW_GATE, execute_run
from factory.schemas import GateDecisionType, RunMode, RunStatus, TaskStatus
from factory.tools import GitTool


@pytest.fixture
def sample_repo(tmp_path):
    repo = tmp_path / "legacy_app"
    (repo / "app").mkdir(parents=True)
    (repo / "node_modules" / "pkg").mkdir(parents=True)
    (repo / ".git").mkdir()

    (repo / "README.md").write_text("# Legacy App\nSimple Flask/FastAPI service.\n")
    (repo / "requirements.txt").write_text("fastapi>=0.115\n")
    (repo / "app" / "main.py").write_text(
        "import os\n"
        "from fastapi import FastAPI\n\n"
        "app = FastAPI()\n\n"
        "class ItemService:\n"
        "    def get_all(self):\n"
        "        return []\n\n"
        "async def health_check(verbose: bool = False):\n"
        "    return {'ok': True}\n"
    )
    (repo / "app" / "broken.py").write_text("def oops(:\n    pass\n")
    (repo / "app" / "frontend.ts").write_text(
        "export class Dashboard {}\nexport async function loadItems() {}\n"
    )
    (repo / "app" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00")
    (repo / "node_modules" / "pkg" / "index.js").write_text("function ignored() {}\n")
    (repo / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    return repo


def test_scanner_extracts_python_ast_ts_symbols_and_ignores_junk(sample_repo):
    scan = scan_repository(sample_repo)
    paths = {f.path for f in scan.files}

    assert "app/main.py" in paths
    assert "app/broken.py" in paths
    assert "app/frontend.ts" in paths
    assert "README.md" in paths
    assert "requirements.txt" in paths

    # Junk directories and binary files are excluded.
    assert not any("node_modules" in p or ".git" in p for p in paths)
    assert "app/logo.png" not in paths
    assert scan.skipped_files >= 1

    by_path = {f.path: f for f in scan.files}
    main_py = by_path["app/main.py"]
    assert main_py.language == "Python"
    assert "fastapi" in main_py.imports
    assert "ItemService(get_all)" in main_py.classes
    assert "async health_check(verbose)" in main_py.functions

    assert by_path["app/broken.py"].parse_error is not None
    assert "Dashboard" in by_path["app/frontend.ts"].classes
    assert "loadItems" in by_path["app/frontend.ts"].functions

    md = render_repo_map(scan)
    assert "# Repository Map" in md
    assert "ItemService(get_all)" in md
    assert "requirements.txt" in md


def test_intake_copies_local_repo_and_rejects_bad_source(sample_repo, tmp_path):
    ws = tmp_path / "ws" / "run-1"
    dest = intake_repository(str(sample_repo), ws)
    assert (dest / "app" / "main.py").exists()
    assert not (dest / "node_modules").exists()
    assert not (dest / ".git").exists()

    with pytest.raises(IntakeError):
        intake_repository(str(tmp_path / "does_not_exist"), tmp_path / "ws" / "run-2")


async def test_code_analyst_renders_gap_analysis():
    llm = create_llm_client(Settings(llm_provider="fake"))
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="legacy-app",
        prompt="Add tests and harden validation",
        task_title="Gap analysis",
        prior_artifacts={"repo_map": "# Repository Map\n- app/main.py"},
    )
    result = await CodeAnalystAgent(llm).run(ctx)
    assert [a.path for a in result.artifacts] == ["docs/gap_analysis.md"]
    assert "# Gap Analysis" in result.artifacts[0].content
    assert "[HIGH] Automated Test Coverage" in result.artifacts[0].content


async def test_ingest_existing_pipeline_end_to_end(sample_repo, tmp_path, db_session):
    llm = FakeLLMClient(fallback=demo_responder)
    run = Run(
        project_name="legacy-app",
        prompt="Add comprehensive pytest coverage and fix validation errors",
        mode=RunMode.INGEST_EXISTING.value,
        source_path=str(sample_repo),
    )
    db_session.add(run)
    await db_session.commit()

    # Phase A: intake + scan -> repo_map -> CodeAnalyst -> pauses at gap_review.
    state1 = await execute_run(db_session, run.id, llm, tmp_path)
    assert state1["status"] == RunStatus.AWAITING_APPROVAL.value
    assert state1["pending_gate_name"] == GAP_REVIEW_GATE
    assert len(llm.calls) == 1
    assert "ItemService(get_all)" in llm.calls[0][1].content

    ws = tmp_path / run.id
    assert (ws / "docs" / "repo_map.md").exists()
    assert (ws / "docs" / "gap_analysis.md").exists()
    assert not (ws / "docs" / "tasks.md").exists()

    # Approve gap_review gate -> TechLead produces docs/tasks.md -> completed.
    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name=GAP_REVIEW_GATE,
            decision=GateDecisionType.APPROVED.value,
        )
    )
    await db_session.commit()

    state2 = await execute_run(db_session, run.id, llm, tmp_path)
    assert state2["status"] == RunStatus.COMPLETED.value
    assert len(llm.calls) == 3
    assert "# Gap Analysis" in llm.calls[1][1].content

    tasks = list(
        (
            await db_session.execute(
                select(Task).where(Task.run_id == run.id).order_by(Task.sequence)
            )
        ).scalars()
    )
    assert [t.status for t in tasks] == [TaskStatus.COMPLETED.value] * 3

    arts = list(
        (await db_session.execute(select(Artifact).where(Artifact.run_id == run.id))).scalars()
    )
    assert {"repo_map", "gap_analysis", "tasks", "security_review"} <= {a.name for a in arts}

    if GitTool.is_available():
        log = GitTool(ws).log()
        assert log[0] == "00 intake: scan existing repository"
        assert len(log) == 4


async def test_ingest_over_http(client, sample_repo, workspaces_dir):
    created = await client.post(
        "/runs",
        json={
            "project_name": "legacy-app",
            "prompt": "Improve test coverage",
            "mode": "ingest_existing",
            "source_path": str(sample_repo),
        },
    )
    assert created.status_code == 201
    run_id = created.json()["id"]

    assert (await client.post(f"/runs/{run_id}/start")).status_code == 202
    paused = (await client.get(f"/runs/{run_id}")).json()
    assert paused["status"] == "awaiting_approval"
    assert {a["name"] for a in paused["artifacts"]} == {"repo_map", "gap_analysis"}

    assert (
        await client.post(
            f"/runs/{run_id}/gates",
            json={"gate_name": "gap_review", "decision": "approved"},
        )
    ).status_code == 201
    assert (await client.post(f"/runs/{run_id}/resume")).status_code == 202

    done = (await client.get(f"/runs/{run_id}")).json()
    assert done["status"] == "completed"
    assert {a["name"] for a in done["artifacts"]} == {
        "repo_map",
        "gap_analysis",
        "tasks",
        "security_review",
    }


def test_cli_ingest_offline(sample_repo, tmp_path, monkeypatch, capsys):
    db_file = tmp_path / "cli_ingest.db"
    engine = sa.create_engine(f"sqlite:///{db_file}")
    Base.metadata.create_all(engine)
    engine.dispose()

    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    monkeypatch.setenv("WORKSPACES_DIR", str(tmp_path / "ws"))
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()
    try:
        code = cli_main(
            [
                "ingest",
                "--project",
                "legacy-app",
                "--source",
                str(sample_repo),
                "--prompt",
                "Add tests",
                "--provider",
                "fake",
                "--yes",
            ]
        )
        out = capsys.readouterr().out
        assert code == 0
        assert "Paused at gate 'gap_review'" in out
        assert "docs/repo_map.md" in out
        assert "docs/gap_analysis.md" in out
        assert "docs/tasks.md" in out
        assert "status: completed" in out
    finally:
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_sessionmaker.cache_clear()
