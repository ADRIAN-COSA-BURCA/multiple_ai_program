"""Tests for Phase 6A: isolated pytest runner and self-healing QA loop."""

from factory.agents import AgentContext, BackendAgent, QAVerifierAgent
from factory.llm import FakeLLMClient
from factory.tools import WorkspaceTool, run_workspace_tests


def test_runner_passes_and_strips_sensitive_env(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-key")
    monkeypatch.setenv("MYSQL_PASSWORD", "super-secret-db")

    ws = WorkspaceTool(tmp_path / "run-ok")
    ws.write_text(
        "tests/test_env.py",
        "import os\n\n"
        "def test_secrets_stripped():\n"
        "    assert 'GEMINI_API_KEY' not in os.environ\n"
        "    assert 'MYSQL_PASSWORD' not in os.environ\n",
    )

    res = run_workspace_tests(ws.root, runner_mode="local_disposable")
    assert res.passed is True
    assert res.verdict == "passed"
    assert res.passed_count == 1
    assert res.failed_count == 0
    assert res.exit_code == 0
    assert res.skipped is False


def test_runner_enforces_timeout(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-slow")
    ws.write_text(
        "tests/test_slow.py",
        "import time\n\ndef test_hang():\n    time.sleep(5)\n",
    )

    res = run_workspace_tests(ws.root, timeout_seconds=1, runner_mode="local_disposable")
    assert res.passed is False
    assert res.verdict == "failed"
    assert res.timed_out is True
    assert res.exit_code == 124


def test_runner_skips_when_no_tests_present(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-empty")
    ws.write_text("app/main.py", "x = 1\n")

    res = run_workspace_tests(ws.root, runner_mode="local_disposable")
    assert res.passed is False
    assert res.verdict == "not_run"
    assert res.skipped is True


def test_runner_fails_closed_when_remote_unavailable(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-unavail")
    ws.write_text("tests/test_one.py", "def test_one():\n    assert 1 == 1\n")

    res = run_workspace_tests(
        ws.root,
        runner_mode="remote",
        runner_url="http://127.0.0.1:9",
        timeout_seconds=2,
    )
    assert res.passed is False
    assert res.verdict == "not_run"
    assert res.skipped is True
    assert "Isolated runner unavailable" in (res.not_run_reason or "")


async def test_qa_self_healing_fixes_bug_and_writes_report(tmp_path, monkeypatch):
    monkeypatch.setenv("RUNNER_MODE", "local_disposable")
    from factory.config import get_settings

    get_settings.cache_clear()
    ws = WorkspaceTool(tmp_path / "run-heal")
    # Deliberate bug in app/calc.py so attempt 1 fails.
    ws.write_text("app/__init__.py", "")
    ws.write_text("app/calc.py", "def add(a: int, b: int) -> int:\n    return a - b\n")
    ws.write_text(
        "tests/test_calc.py",
        "from app.calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    )

    fixed_response = {
        "summary": "Fixed add() to use addition instead of subtraction.",
        "files": [
            {
                "path": "app/calc.py",
                "content": "def add(a: int, b: int) -> int:\n    return a + b\n",
            }
        ],
        "run_instructions": "pytest",
    }
    llm = FakeLLMClient(responses=[fixed_response])
    backend = BackendAgent(llm)
    qa = QAVerifierAgent(llm, backend, max_repair_attempts=2)

    ctx = AgentContext(
        run_id="r1",
        task_id="t5",
        project_name="calc-api",
        prompt="Build a calculator",
        task_title="Verify & self-heal",
        workspace_root=str(ws.root),
    )
    result = await qa.run(ctx)

    assert "PASS (self-healed)" in result.summary
    assert len(llm.calls) == 1
    assert "assert -1 == 5" in llm.calls[0][1].content
    assert ".pytest_cache" not in llm.calls[0][1].content
    assert result.raw_output["passed"] is True
    assert result.raw_output["attempts"] == 2
    assert result.raw_output["repaired_files"] == ["app/calc.py"]

    by_path = {a.path: a for a in result.artifacts}
    assert "app/calc.py" in by_path
    assert "docs/test_report.md" in by_path
    report = by_path["docs/test_report.md"].content
    assert "PASSED (SELF-HEALED)" in report
    assert "## Attempt 1 — FAILED" in report
    assert "## Attempt 2 — PASSED" in report
