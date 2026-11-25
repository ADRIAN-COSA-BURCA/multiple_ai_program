"""Tests for Part 1: Adversarial Code + Security Review with Depth Modes and Auto-Fix."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec
from factory.agents.security import SecurityFinding, SecurityReviewerAgent, SecurityReviewOutput
from factory.llm.base import LLMClient, LLMMessage, LLMResponse, LLMUsage
from factory.schemas.common import ArtifactType


class _ScriptedReviewLLM(LLMClient):
    """Returns a scripted SecurityReviewOutput for deterministic unit testing."""

    provider = "fake"

    def __init__(self, output: SecurityReviewOutput) -> None:
        self.model = "fake-review"
        self._output = output
        self.last_messages: list[LLMMessage] = []

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema=None,
        temperature: float = 0.2,
        max_tokens=None,
    ) -> LLMResponse:
        self.last_messages = messages
        return LLMResponse(
            content=self._output.model_dump_json(),
            parsed=self._output,
            usage=LLMUsage(prompt_tokens=100, completion_tokens=50, estimated_cost_usd=0.001),
            model=self.model,
            provider=self.provider,
        )


def _ctx(ws_root: str) -> AgentContext:
    return AgentContext(
        run_id="run-review-1",
        task_id="task-sec-1",
        task_title="Run adversarial code & security review",
        project_name="DemoApp",
        prompt="Build a full-stack task manager",
        workspace_root=ws_root,
    )


def test_review_depth_prompts_configure_lenses(tmp_path):
    """Quick, standard, and deep modes inject distinct depth instructions into the system prompt."""
    dummy_out = SecurityReviewOutput(
        summary="Clean codebase.",
        overall_risk="low",
        findings=[],
        passed_checks=["No SQL injection"],
    )
    llm = _ScriptedReviewLLM(dummy_out)
    ctx = _ctx(str(tmp_path))

    quick_prompt = SecurityReviewerAgent(llm, review_depth="quick").get_system_prompt(ctx)
    std_prompt = SecurityReviewerAgent(llm, review_depth="standard").get_system_prompt(ctx)
    deep_prompt = SecurityReviewerAgent(llm, review_depth="deep").get_system_prompt(ctx)

    assert "REVIEW DEPTH: QUICK" in quick_prompt
    assert "REVIEW DEPTH: STANDARD" in std_prompt
    assert "Frontend<->Backend Contract Alignment" in std_prompt
    assert "REVIEW DEPTH: DEEP (ADVERSARIAL VERIFICATION)" in deep_prompt
    assert "DISPROVE" in deep_prompt


@pytest.mark.asyncio
async def test_low_and_unverified_findings_skip_autofix(tmp_path):
    """Low/info findings and unverified critical findings must NOT trigger any repair pass (0 extra tokens)."""
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("print('ok')\n", encoding="utf-8")

    output = SecurityReviewOutput(
        summary="Minor info note and one disproven speculative issue.",
        overall_risk="low",
        findings=[
            SecurityFinding(
                title="Add rate limiting before public launch",
                severity="info",
                category="security",
                file_path="app/main.py",
                description="No rate limiter configured.",
                remediation="Add slowapi middleware.",
                verified=True,
            ),
            SecurityFinding(
                title="Speculative SQL injection",
                severity="critical",
                category="security",
                file_path="app/main.py",
                description="Could not confirm raw SQL usage.",
                remediation="None needed.",
                verified=False,
            ),
        ],
        passed_checks=["ORM parameterized queries"],
    )
    backend = AsyncMock()
    frontend = AsyncMock()
    agent = SecurityReviewerAgent(
        _ScriptedReviewLLM(output),
        backend_agent=backend,
        frontend_agent=frontend,
        review_depth="deep",
        autofix_enabled=True,
    )

    res = await agent.run(_ctx(str(tmp_path)))

    backend.repair.assert_not_awaited()
    frontend.repair.assert_not_awaited()
    assert res.raw_output["autofix_triggered"] is False
    assert res.raw_output["verified_blocker_count"] == 0
    assert res.raw_output["repaired_files"] == []


@pytest.mark.asyncio
async def test_strict_separation_of_duties_autofix_routes_by_layer(tmp_path):
    """Verified critical/high findings route backend issues to BackendAgent and frontend/ issues to FrontendAgent."""
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "main.py").write_text("def bad(): pass\n", encoding="utf-8")
    (tmp_path / "frontend").mkdir()
    (tmp_path / "frontend" / "app.js").write_text("fetch('/api/wrong');\n", encoding="utf-8")

    output = SecurityReviewOutput(
        summary="Found one SQL injection in backend and one broken API URL in frontend.",
        overall_risk="high",
        findings=[
            SecurityFinding(
                title="Raw SQL string interpolation",
                severity="critical",
                category="security",
                file_path="app/main.py",
                description="User input concatenated into SQL query.",
                remediation="Use SQLAlchemy parameterized bindings.",
                verified=True,
            ),
            SecurityFinding(
                title="Frontend calls /api/wrong instead of /api/tasks",
                severity="high",
                category="contract",
                file_path="frontend/app.js",
                description="Mismatch between frontend fetch URL and backend route.",
                remediation="Change fetch URL to /api/tasks.",
                verified=True,
            ),
        ],
        passed_checks=[],
    )

    backend = AsyncMock()
    backend.repair.return_value = AgentResult(
        summary="Fixed SQL parameterization.",
        artifacts=[
            ArtifactSpec(
                name="app/main.py",
                path="app/main.py",
                artifact_type=ArtifactType.CODE,
                content="def fixed(): return True\n",
            )
        ],
        usage=LLMUsage(prompt_tokens=50, completion_tokens=30, estimated_cost_usd=0.0005),
    )

    frontend = AsyncMock()
    frontend.repair.return_value = AgentResult(
        summary="Fixed API endpoint path.",
        artifacts=[
            ArtifactSpec(
                name="frontend/app.js",
                path="frontend/app.js",
                artifact_type=ArtifactType.CODE,
                content="fetch('/api/tasks');\n",
            )
        ],
        usage=LLMUsage(prompt_tokens=40, completion_tokens=20, estimated_cost_usd=0.0004),
    )

    agent = SecurityReviewerAgent(
        _ScriptedReviewLLM(output),
        backend_agent=backend,
        frontend_agent=frontend,
        review_depth="standard",
        autofix_enabled=True,
    )

    res = await agent.run(_ctx(str(tmp_path)))

    backend.repair.assert_awaited_once()
    frontend.repair.assert_awaited_once()
    assert res.raw_output["autofix_triggered"] is True
    assert res.raw_output["critical_count"] == 1
    assert res.raw_output["high_count"] == 1
    assert res.raw_output["repaired_files"] == ["app/main.py", "frontend/app.js"]
    assert (tmp_path / "app" / "main.py").read_text(encoding="utf-8") == "def fixed(): return True\n"
    assert (tmp_path / "frontend" / "app.js").read_text(encoding="utf-8") == "fetch('/api/tasks');\n"

    # Verify docs/security_review.md records the auto-fix pass
    report_artifact = next(a for a in res.artifacts if a.path == "docs/security_review.md")
    assert "Adversarial Auto-Fix Pass" in report_artifact.content
    assert "`app/main.py`" in report_artifact.content
    assert "`frontend/app.js`" in report_artifact.content
