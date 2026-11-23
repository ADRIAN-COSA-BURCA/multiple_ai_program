"""Tests for Phase 7B: isolated runner, ingest-to-refactor workflow, bounded repair,
scope/test-tampering protection, failure paths, Git diff API, and Todo API acceptance test.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from factory.config import get_settings
from factory.db.models import GateDecision, Run
from factory.llm import FakeLLMClient
from factory.llm.demo import demo_responder
from factory.pipelines import (
    GAP_REVIEW_GATE,
    RefactorPreconditionError,
    RefactorScopeError,
    compute_tree_digest,
    execute_apply_fixes,
    execute_run,
)
from factory.runner_service import create_runner_app, parse_pytest_counts
from factory.schemas import GateDecisionType, RunMode, RunStatus
from factory.tools import GitTool

TODO_FIXTURE_DIR = (
    Path(__file__).resolve().parent.parent
    / "workspaces"
    / "cf9cad33-72ef-4f8f-8609-9ffacde89056"
)


@pytest.fixture
def todo_validation_repo(tmp_path: Path) -> Path:
    """Use the authentic generated Todo API fixture (read-only) if present, or an exact mirror."""
    if TODO_FIXTURE_DIR.is_dir() and (TODO_FIXTURE_DIR / "app" / "main.py").is_file():
        return TODO_FIXTURE_DIR.resolve()

    # Self-contained fallback mirror matching the 14-test Todo API validation-error fixture
    repo = tmp_path / "todo_fixture"
    (repo / "app").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "README.md").write_text("# Todo API\n")
    (repo / "requirements.txt").write_text(
        "fastapi>=0.110.0\nuvicorn\nsqlalchemy>=2.0.0\npydantic>=2.0.0\npytest>=8.0.0\n"
    )
    (repo / "app" / "__init__.py").write_text("")
    (repo / "app" / "database.py").write_text(
        "from sqlalchemy import create_engine\n"
        "from sqlalchemy.orm import declarative_base, sessionmaker\n"
        "engine = create_engine(\n"
        "    'sqlite:///./todos.db', connect_args={'check_same_thread': False}\n"
        ")\n"
        "SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)\n"
        "Base = declarative_base()\n"
        "def get_db():\n"
        "    db = SessionLocal()\n"
        "    try:\n        yield db\n"
        "    finally:\n        db.close()\n"
    )
    (repo / "app" / "models.py").write_text(
        "from datetime import datetime, timezone\n"
        "from sqlalchemy import Boolean, Column, DateTime, Integer, String\n"
        "from app.database import Base\n"
        "def _now(): return datetime.now(timezone.utc)\n"
        "class Todo(Base):\n"
        "    __tablename__ = 'todos'\n"
        "    id = Column(Integer, primary_key=True, autoincrement=True)\n"
        "    title = Column(String, nullable=False)\n"
        "    description = Column(String, nullable=True)\n"
        "    completed = Column(Boolean, default=False, nullable=False)\n"
        "    created_at = Column(DateTime(timezone=True), default=_now)\n"
        "    updated_at = Column(DateTime(timezone=True), default=_now)\n"
    )
    (repo / "app" / "schemas.py").write_text(
        "from datetime import datetime\n"
        "from typing import Optional\n"
        "from pydantic import BaseModel, ConfigDict, field_validator\n"
        "class TodoCreate(BaseModel):\n"
        "    title: str\n"
        "    description: Optional[str] = None\n"
        "    @field_validator('title')\n"
        "    @classmethod\n"
        "    def validate_title(cls, value: str) -> str:\n"
        "        if not isinstance(value, str) or not value.strip():\n"
        "            raise ValueError('Title must be a non-empty string')\n"
        "        return value.strip()\n"
        "class TodoUpdate(BaseModel):\n"
        "    title: Optional[str] = None\n"
        "    description: Optional[str] = None\n"
        "    completed: Optional[bool] = None\n"
        "    @field_validator('title')\n"
        "    @classmethod\n"
        "    def validate_title_if_provided(cls, value: Optional[str]) -> Optional[str]:\n"
        "        if value is not None and (not isinstance(value, str) or not value.strip()):\n"
        "            raise ValueError('Title must be a non-empty string')\n"
        "        return value.strip() if value is not None else value\n"
        "class TodoResponse(BaseModel):\n"
        "    id: int\n    title: str\n    description: Optional[str] = None\n    completed: bool\n"
        "    created_at: datetime\n    updated_at: datetime\n"
        "    model_config = ConfigDict(from_attributes=True)\n"
    )
    (repo / "app" / "crud.py").write_text(
        "from sqlalchemy.orm import Session\n"
        "from app.models import Todo\n"
        "from app.schemas import TodoCreate, TodoUpdate\n"
        "def get_todos(db: Session):\n"
        "    return db.query(Todo).order_by(Todo.id.asc()).all()\n"
        "def get_todo(db: Session, todo_id: int):\n"
        "    return db.query(Todo).filter(Todo.id == todo_id).first()\n"
        "def create_todo(db: Session, todo_in: TodoCreate):\n"
        "    t = Todo(title=todo_in.title, description=todo_in.description)\n"
        "    db.add(t); db.commit(); db.refresh(t); return t\n"
        "def update_todo(db: Session, db_todo: Todo, todo_in: TodoUpdate):\n"
        "    for k, v in todo_in.model_dump(exclude_unset=True).items():\n"
        "        setattr(db_todo, k, v)\n"
        "    db.commit(); db.refresh(db_todo); return db_todo\n"
        "def delete_todo(db: Session, db_todo: Todo):\n"
        "    db.delete(db_todo); db.commit()\n"
    )
    (repo / "app" / "main.py").write_text(
        "from fastapi import Depends, FastAPI, HTTPException, Request, Response, status\n"
        "from fastapi.exceptions import RequestValidationError\n"
        "from fastapi.responses import JSONResponse\n"
        "from sqlalchemy.orm import Session\n"
        "from app import crud\n"
        "from app.database import get_db\n"
        "from app.schemas import TodoCreate, TodoResponse, TodoUpdate\n"
        "app = FastAPI(title='Todo API')\n"
        "@app.exception_handler(RequestValidationError)\n"
        "async def validation_exception_handler(request: Request, exc: RequestValidationError):\n"
        "    return JSONResponse(\n"
        "        status_code=status.HTTP_400_BAD_REQUEST,\n"
        '        content={"detail": exc.errors()},\n'
        "    )\n"
        "@app.post('/todos', response_model=TodoResponse, status_code=201)\n"
        "def create_todo(todo_in: TodoCreate, db: Session = Depends(get_db)):\n"
        "    return crud.create_todo(db, todo_in)\n"
        "@app.get('/todos', response_model=list[TodoResponse])\n"
        "def list_todos(db: Session = Depends(get_db)):\n"
        "    return crud.get_todos(db)\n"
        "@app.get('/todos/{id}', response_model=TodoResponse)\n"
        "def get_todo(id: int, db: Session = Depends(get_db)):\n"
        "    t = crud.get_todo(db, id)\n"
        "    if not t: raise HTTPException(404, 'Todo not found')\n"
        "    return t\n"
        "@app.patch('/todos/{id}', response_model=TodoResponse)\n"
        "def update_todo(id: int, todo_in: TodoUpdate, db: Session = Depends(get_db)):\n"
        "    t = crud.get_todo(db, id)\n"
        "    if not t: raise HTTPException(404, 'Todo not found')\n"
        "    return crud.update_todo(db, t, todo_in)\n"
        "@app.delete('/todos/{id}', status_code=204)\n"
        "def delete_todo(id: int, db: Session = Depends(get_db)):\n"
        "    t = crud.get_todo(db, id)\n"
        "    if not t: raise HTTPException(404, 'Todo not found')\n"
        "    crud.delete_todo(db, t); return Response(status_code=204)\n"
    )
    (repo / "tests" / "__init__.py").write_text("")
    (repo / "tests" / "conftest.py").write_text(
        "import pytest\nfrom fastapi.testclient import TestClient\n"
        "from sqlalchemy import create_engine\nfrom sqlalchemy.orm import sessionmaker\n"
        "from sqlalchemy.pool import StaticPool\n"
        "from app.database import Base, get_db\nfrom app.main import app\n"
        "eng = create_engine(\n"
        "    'sqlite:///:memory:',\n"
        "    connect_args={'check_same_thread': False},\n"
        "    poolclass=StaticPool,\n"
        ")\n"
        "SL = sessionmaker(autocommit=False, autoflush=False, bind=eng)\n"
        "@pytest.fixture\ndef client():\n"
        "    Base.metadata.create_all(bind=eng)\n    db = SL()\n"
        "    app.dependency_overrides[get_db] = lambda: db\n"
        "    with TestClient(app) as c: yield c\n"
        "    app.dependency_overrides.clear(); db.close(); Base.metadata.drop_all(bind=eng)\n"
    )
    (repo / "tests" / "test_todos.py").write_text(
        "def test_1(c):\n    pass\n"
        if False
        else (
            "def test_1(client):\n"
            "    assert client.post('/todos', json={'title': 'A'}).status_code == 201\n"
            "def test_2(client):\n"
            "    r = client.post('/todos', json={'title': 'B', 'description': 'd'})\n"
            "    assert r.status_code == 201\n"
            "def test_3_empty(client):\n"
            "    assert client.post('/todos', json={'title': ''}).status_code == 400\n"
            "def test_4_ws(client):\n"
            "    assert client.post('/todos', json={'title': '   '}).status_code == 400\n"
            "def test_5_missing(client):\n"
            "    assert client.post('/todos', json={}).status_code == 400\n"
            "def test_6(client):\n"
            "    assert client.get('/todos').status_code == 200\n"
            "def test_7(client):\n"
            "    client.post('/todos', json={'title': 'X'})\n"
            "    assert len(client.get('/todos').json()) == 1\n"
            "def test_8(client):\n"
            "    i = client.post('/todos', json={'title': 'X'}).json()['id']\n"
            "    assert client.get(f'/todos/{i}').status_code == 200\n"
            "def test_9(client):\n"
            "    assert client.get('/todos/999').status_code == 404\n"
            "def test_10(client):\n"
            "    i = client.post('/todos', json={'title': 'X'}).json()['id']\n"
            "    assert client.patch(f'/todos/{i}', json={'title': 'Y'}).status_code == 200\n"
            "def test_11_patch_ws(client):\n"
            "    i = client.post('/todos', json={'title': 'X'}).json()['id']\n"
            "    assert client.patch(f'/todos/{i}', json={'title': '   '}).status_code == 400\n"
            "def test_12(client):\n"
            "    assert client.patch('/todos/999', json={'title': 'Y'}).status_code == 404\n"
            "def test_13(client):\n"
            "    i = client.post('/todos', json={'title': 'X'}).json()['id']\n"
            "    assert client.delete(f'/todos/{i}').status_code == 204\n"
            "def test_14(client):\n"
            "    assert client.delete('/todos/999').status_code == 404\n"
        )
    )
    return repo


def test_parse_pytest_counts():
    assert parse_pytest_counts("3 failed, 11 passed in 1.24s") == (11, 3, 0, 0)
    assert parse_pytest_counts("14 passed in 0.85s") == (14, 0, 0, 0)
    assert parse_pytest_counts("1 failed, 2 passed, 1 skipped, 1 error in 0.40s") == (2, 1, 1, 1)


def test_runner_service_endpoints():
    from fastapi.testclient import TestClient

    client = TestClient(create_runner_app())
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["runner"] == "isolated"

    ok = client.post(
        "/execute",
        json={
            "files": {"tests/test_math.py": "def test_two():\n    assert 2 + 2 == 4\n"},
            "timeout_seconds": 15,
        },
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["verdict"] == "passed"
    assert body["passed"] is True
    assert body["passed_count"] == 1
    assert body["failed_count"] == 0

    bad = client.post(
        "/execute",
        json={"files": {"../escape.py": "x = 1"}},
    )
    assert bad.status_code == 400


def test_remote_isolated_runner_executes_todo_fixture(todo_validation_repo):
    """Verify the live isolated `runner` container over HTTP (`http://runner:8090`) if reachable."""
    import httpx

    from factory.tools import run_workspace_tests

    try:
        r = httpx.get("http://runner:8090/health", timeout=2.0)
        if r.status_code != 200:
            pytest.skip("remote runner container not reachable")
    except httpx.HTTPError:
        pytest.skip("remote runner container not reachable")

    res = run_workspace_tests(
        todo_validation_repo,
        runner_mode="remote",
        runner_url="http://runner:8090",
    )
    assert res.isolated is True
    assert res.verdict == "failed"
    assert res.passed_count == 11
    assert res.failed_count == 3


@pytest.mark.skipif(not GitTool.is_available(), reason="git is not installed")
async def test_phase7b_todo_api_acceptance_end_to_end(todo_validation_repo, tmp_path, db_session):
    """First end-to-end acceptance test:
    1. Ingest the Todo API fixture read-only (audit-only by default).
    2. Record original source tree digest.
    3. Approve gap_review and complete audit planning.
    4. Run baseline suite (11 passed, 3 failed) in the isolated runner.
    5. Apply scoped validation-response fix (`jsonable_encoder(exc.errors())`) to working copy.
    6. Rerun unchanged test suite -> 14 passed, 0 failed.
    7. Verify original fixture directory and ingested source/ snapshot are completely untouched.
    """
    orig_digest_before, orig_count_before = compute_tree_digest(todo_validation_repo)
    assert orig_count_before >= 10

    llm = FakeLLMClient(fallback=demo_responder)
    ws_dir = tmp_path / "workspaces"
    run = Run(
        project_name="todo-validation-fix",
        prompt="Fix RequestValidationError JSON serialization in app/main.py",
        mode=RunMode.INGEST_EXISTING.value,
        source_path=str(todo_validation_repo),
    )
    db_session.add(run)
    await db_session.commit()

    # Step A: Intake + scan + CodeAnalyst -> pauses at gap_review (audit-only, no working copy)
    s1 = await execute_run(db_session, run.id, llm, ws_dir)
    assert s1["status"] == RunStatus.AWAITING_APPROVAL.value
    assert not (ws_dir / run.id / "work").exists()

    # Calling apply before approval is rejected
    with pytest.raises(RefactorPreconditionError, match="gap_review"):
        await execute_apply_fixes(db_session, run.id, llm, ws_dir)

    # Step B: Approve gap_review and finish audit-only ingestion (TechLead + SecurityReview)
    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name=GAP_REVIEW_GATE,
            decision=GateDecisionType.APPROVED.value,
            comment="Approve validation handler fix in app/main.py",
        )
    )
    await db_session.commit()

    s2 = await execute_run(db_session, run.id, llm, ws_dir)
    assert s2["status"] == RunStatus.COMPLETED.value
    # Audit-only ingestion still leaves work/ absent by default
    assert not (ws_dir / run.id / "work").exists()

    # Step C: Explicitly apply the approved fix plan (scoped to app/main.py)
    ver = await execute_apply_fixes(
        db_session,
        run.id,
        llm,
        ws_dir,
        scope_override=["app/main.py"],
    )

    assert ver["status"] == "passed"
    assert ver["original_unchanged"] is True
    assert ver["baseline"]["verdict"] == "failed"
    assert ver["baseline"]["passed_count"] == 11
    assert ver["baseline"]["failed_count"] == 3
    assert ver["final"]["verdict"] == "passed"
    assert ver["final"]["passed_count"] == 14
    assert ver["final"]["failed_count"] == 0
    assert ver["repair_attempts"] == 0
    assert ver["patched_files"] == ["app/main.py"]

    # Confirm original fixture files and source/ snapshot were never modified
    orig_digest_after, orig_count_after = compute_tree_digest(todo_validation_repo)
    assert orig_digest_after == orig_digest_before
    assert orig_count_after == orig_count_before
    assert "jsonable_encoder" not in (todo_validation_repo / "app" / "main.py").read_text()
    assert "jsonable_encoder" not in (ws_dir / run.id / "source" / "app" / "main.py").read_text()
    assert "jsonable_encoder" in (ws_dir / run.id / "work" / "app" / "main.py").read_text()


@pytest.mark.skipif(not GitTool.is_available(), reason="git is not installed")
async def test_phase7b_http_flow_and_diff_api(client, todo_validation_repo):
    """Verify HTTP apply and diff endpoints before and after applying fixes."""
    created = await client.post(
        "/runs",
        json={
            "project_name": "todo-http-fix",
            "prompt": "Fix RequestValidationError serialization in app/main.py",
            "mode": "ingest_existing",
            "source_path": str(todo_validation_repo),
        },
    )
    assert created.status_code == 201
    run_id = created.json()["id"]

    await client.post(f"/runs/{run_id}/start")

    # 1. Before approval: diff endpoint shows has_working_copy=False, apply returns 409
    diff_before = (await client.get(f"/runs/{run_id}/diff")).json()
    assert diff_before["has_working_copy"] is False
    assert diff_before["verification_status"] == "not_applied"
    assert diff_before["files"] == []

    unapproved_apply = await client.post(f"/runs/{run_id}/apply")
    assert unapproved_apply.status_code == 409
    assert "gap_review" in unapproved_apply.json()["detail"]

    # 2. Approve gap_review and resume audit run
    await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "gap_review", "decision": "approved"},
    )
    await client.post(f"/runs/{run_id}/resume")
    assert (await client.get(f"/runs/{run_id}")).json()["status"] == "completed"

    # 3. Trigger POST /runs/{run_id}/apply
    apply_resp = await client.post(
        f"/runs/{run_id}/apply",
        json={"scope_files": ["app/main.py"]},
    )
    assert apply_resp.status_code == 202

    # 4. Inspect GET /runs/{run_id}/diff
    diff_after = (await client.get(f"/runs/{run_id}/diff")).json()
    assert diff_after["has_working_copy"] is True
    assert diff_after["original_unchanged"] is True
    assert diff_after["verification_status"] == "passed"
    assert diff_after["baseline_test"]["passed_count"] == 11
    assert diff_after["baseline_test"]["failed_count"] == 3
    assert diff_after["final_test"]["passed_count"] == 14
    assert diff_after["final_test"]["failed_count"] == 0
    assert diff_after["any_test_files_changed"] is False
    assert len(diff_after["files"]) == 1
    file_entry = diff_after["files"][0]
    assert file_entry["path"] == "app/main.py"
    assert file_entry["status"] == "modified"
    assert file_entry["is_test"] is False
    assert file_entry["additions"] >= 1
    assert file_entry["deletions"] >= 1
    assert "jsonable_encoder" in diff_after["patch"]
    assert len(file_entry["hunks"]) >= 1


@pytest.mark.skipif(not GitTool.is_available(), reason="git is not installed")
async def test_phase7b_failure_paths_unavailable_runner_exhausted_repair_and_scope_guard(
    tmp_path, db_session, monkeypatch
):
    """Exercise mandatory failure paths:
    1. Out-of-scope file edit or test tampering is rejected.
    2. Unavailable isolated runner reports NOT RUN without falling back to in-API execution.
    3. Exhausted repair attempts (2 attempts) marks verification FAILED while keeping patch.
    """
    repo = tmp_path / "mini_app"
    (repo / "app").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "app" / "__init__.py").write_text("")
    (repo / "app" / "calc.py").write_text("def mul(a: int, b: int) -> int:\n    return a + b\n")
    (repo / "tests" / "test_calc.py").write_text(
        "from app.calc import mul\n\ndef test_mul():\n    assert mul(3, 4) == 12\n"
    )

    async def _create_approved_ingest_run(slug: str, llm_client: FakeLLMClient) -> str:
        r = Run(
            project_name=slug,
            prompt="Fix mul() in app/calc.py",
            mode=RunMode.INGEST_EXISTING.value,
            source_path=str(repo),
        )
        db_session.add(r)
        await db_session.commit()
        await execute_run(db_session, r.id, llm_client, tmp_path / "ws")
        db_session.add(
            GateDecision(
                run_id=r.id,
                gate_name=GAP_REVIEW_GATE,
                decision=GateDecisionType.APPROVED.value,
            )
        )
        await db_session.commit()
        await execute_run(db_session, r.id, llm_client, tmp_path / "ws")
        return r.id

    # Path 1: Out-of-scope edit rejected
    out_of_scope_llm = FakeLLMClient(
        responses=[
            demo_responder([], None),  # unused
        ],
        fallback=demo_responder,
    )
    out_of_scope_llm._responses.clear()
    run1_id = await _create_approved_ingest_run("scope-reject", out_of_scope_llm)
    out_of_scope_llm.enqueue(
        {
            "summary": "Edited unauthorized file",
            "files": [{"path": "app/unauthorized.py", "content": "x = 1\n"}],
            "run_instructions": "pytest",
        }
    )
    with pytest.raises(RefactorScopeError, match="outside the approved fix plan scope"):
        await execute_apply_fixes(
            db_session,
            run1_id,
            out_of_scope_llm,
            tmp_path / "ws",
            scope_override=["app/calc.py"],
        )

    # Path 2: Unavailable isolated runner -> NOT RUN (no silent fallback)
    monkeypatch.setenv("RUNNER_MODE", "remote")
    monkeypatch.setenv("RUNNER_URL", "http://127.0.0.1:9")
    get_settings.cache_clear()

    unavail_llm = FakeLLMClient(fallback=demo_responder)
    run2_id = await _create_approved_ingest_run("runner-unavail", unavail_llm)
    unavail_llm.enqueue(
        {
            "summary": "Fixed mul()",
            "files": [
                {
                    "path": "app/calc.py",
                    "content": "def mul(a: int, b: int) -> int:\n    return a * b\n",
                }
            ],
            "run_instructions": "pytest",
        }
    )
    ver_unavail = await execute_apply_fixes(
        db_session,
        run2_id,
        unavail_llm,
        tmp_path / "ws",
        scope_override=["app/calc.py"],
    )
    assert ver_unavail["status"] == "not_run"
    assert ver_unavail["baseline"]["verdict"] == "not_run"
    assert ver_unavail["final"]["verdict"] == "not_run"
    assert "Isolated runner unavailable" in (ver_unavail["final"]["not_run_reason"] or "")

    # Restore local_disposable runner mode for Path 3
    monkeypatch.setenv("RUNNER_MODE", "local_disposable")
    get_settings.cache_clear()

    # Path 3: Exhausted repair attempts (initial patch + 2 repair attempts still broken)
    bad_patch = {
        "summary": "Still broken mul()",
        "files": [
            {
                "path": "app/calc.py",
                "content": "def mul(a: int, b: int) -> int:\n    return a - b\n",
            }
        ],
        "run_instructions": "pytest",
    }
    exhaust_llm = FakeLLMClient(fallback=demo_responder)
    run3_id = await _create_approved_ingest_run("exhaust-repair", exhaust_llm)
    exhaust_llm.enqueue(bad_patch, bad_patch, bad_patch)

    ver_failed = await execute_apply_fixes(
        db_session,
        run3_id,
        exhaust_llm,
        tmp_path / "ws",
        max_repair_attempts=2,
        scope_override=["app/calc.py"],
    )
    assert ver_failed["status"] == "failed"
    assert ver_failed["repair_attempts"] == 2
    assert ver_failed["final"]["verdict"] == "failed"
    assert ver_failed["final"]["failed_count"] == 1
    # Working copy patch is still preserved and reviewable
    assert (tmp_path / "ws" / run3_id / "work" / "app" / "calc.py").exists()
    # Original repo is still untouched
    assert "return a + b" in (repo / "app" / "calc.py").read_text()
