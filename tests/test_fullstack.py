"""Tests for Phase 7A: FrontendAgent, multi-language test runner, and Java/PHP scanning."""

import shutil

import pytest

from factory.agents import AgentContext, FrontendAgent
from factory.agents.backend import GeneratedFile
from factory.agents.frontend import FrontendOutput
from factory.config import Settings
from factory.ingestion import scan_repository
from factory.llm import FakeLLMClient, LLMUsage, create_llm_client
from factory.tools import WorkspaceTool, run_workspace_tests


async def test_frontend_agent_renders_ui_and_notes():
    llm = create_llm_client(Settings(llm_provider="fake"))
    ctx = AgentContext(
        run_id="r1",
        task_id="t5",
        project_name="todo-app",
        prompt="Build a full-stack todo app",
        task_title="Implement frontend",
        prior_artifacts={"backend_notes": "# Backend\nPOST /todos, GET /todos"},
    )
    res = await FrontendAgent(llm).run(ctx)
    paths = {a.path for a in res.artifacts}
    assert {
        "frontend/index.html",
        "frontend/styles.css",
        "frontend/app.js",
        "docs/frontend.md",
    } <= paths
    assert "POST /todos" in llm.calls[0][1].content


def test_frontend_agent_rejects_reserved_or_duplicate_paths():
    agent = FrontendAgent(FakeLLMClient())
    with pytest.raises(ValueError):
        agent.to_result(
            FrontendOutput(
                summary="s",
                files=[GeneratedFile(path="docs/evil.md", content="x")],
                run_instructions="open",
            ),
            LLMUsage(),
        )
    with pytest.raises(ValueError):
        agent.to_result(
            FrontendOutput(
                summary="s",
                files=[
                    GeneratedFile(path="frontend/app.js", content="x"),
                    GeneratedFile(path="./frontend/APP.js", content="y"),
                ],
                run_instructions="open",
            ),
            LLMUsage(),
        )


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_multilang_runner_checks_python_and_javascript(tmp_path):
    ws = WorkspaceTool(tmp_path / "fullstack-ok")
    ws.write_text("tests/test_ok.py", "def test_one():\n    assert 1 + 1 == 2\n")
    ws.write_text("frontend/app.js", "const x = 42;\nconsole.log(x);\n")

    res = run_workspace_tests(ws.root, runner_mode="local_disposable")
    assert res.passed is True
    assert res.verdict == "passed"
    assert "pytest" in res.command
    assert "node --check" in res.command

    # Introduce a JS syntax error and verify the runner catches it.
    ws.write_text("frontend/app.js", "function broken( {\n")
    bad = run_workspace_tests(ws.root, runner_mode="local_disposable")
    assert bad.passed is False
    assert bad.verdict == "failed"
    assert "node --check" in bad.stderr


def test_scanner_detects_java_and_php_and_manifests(tmp_path):
    repo = tmp_path / "polyglot"
    (repo / "src").mkdir(parents=True)
    (repo / "pom.xml").write_text("<project><artifactId>demo</artifactId></project>\n")
    (repo / "src" / "OrderService.java").write_text(
        "public class OrderService {\n    public void process() {}\n}\n"
    )
    (repo / "src" / "index.php").write_text(
        "<?php\nclass UserController {}\nfunction handleRequest() {}\n"
    )

    scan = scan_repository(repo)
    assert scan.language_files.get("Java") == 1
    assert scan.language_files.get("PHP") == 1
    assert "pom.xml" in scan.key_configs
    by_path = {f.path: f for f in scan.files}
    assert "OrderService" in by_path["src/OrderService.java"].classes
    assert "UserController" in by_path["src/index.php"].classes
    assert "handleRequest" in by_path["src/index.php"].functions
