"""Stage E1 tests: AgentToolGateway security, 5 workspace tools & BaseAgent.run_with_tools()."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.llm.base import LLMClient, LLMMessage, LLMResponse, LLMUsage
from factory.schemas.common import AgentRole
from factory.tools.agent_tools import MAX_WRITE_BYTES, AgentToolGateway, ToolLoopTurn
from factory.tools.workspace import WorkspaceTool


def test_gateway_five_tools_happy_path(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    ws.write_text("backend/app.py", "def greet():\n    return 'hello'\n")
    ws.write_text("frontend/index.html", "<h1>App</h1>\n")
    # Secret file placed on disk should NEVER appear in list_files, grep, or read_file
    (ws.root / ".env").write_text("GEMINI_API_KEY=super_secret_123\n", encoding="utf-8")

    gw = AgentToolGateway(ws, allowed_write_prefixes=["backend/"])

    # 1. list_files hides .env
    listed = gw.list_files()
    assert listed.ok is True
    assert "backend/app.py" in listed.output
    assert ".env" not in listed.output

    # 2. read_file returns numbered lines
    rd = gw.read_file("backend/app.py", start_line=1, end_line=10)
    assert rd.ok is True
    assert "1: def greet():" in rd.output
    assert "2:     return 'hello'" in rd.output

    # 3. grep_files finds symbol & ignores .env
    gr = gw.grep_files("greet|super_secret")
    assert gr.ok is True
    assert "backend/app.py:1:" in gr.output
    assert "super_secret" not in gr.output

    # 4. patch_file applies surgical exact edit
    patched = gw.patch_file("backend/app.py", "return 'hello'", "return 'hello world'")
    assert patched.ok is True
    assert ws.read_text("backend/app.py") == "def greet():\n    return 'hello world'\n"
    assert "backend/app.py" in gw.modified_files

    # 5. write_file creates new file within allowed prefix
    wr = gw.write_file("backend/utils.py", "VERSION = '1.0'\n")
    assert wr.ok is True
    assert ws.read_text("backend/utils.py") == "VERSION = '1.0'\n"


def test_gateway_security_and_boundary_guards(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    ws.write_text("backend/app.py", "x = 1\nx = 1\n")
    ws.write_text("frontend/index.html", "<h1>UI</h1>\n")
    (ws.root / ".env").write_text("SECRET=1\n", encoding="utf-8")

    gw = AgentToolGateway(ws, allowed_write_prefixes=["backend/"])

    # Secret read blocked
    r_env = gw.execute_turn(
        1, ToolLoopTurn(action="tool_call", tool_name="read_file", path=".env")
    )
    assert r_env.ok is False
    assert "secret" in (r_env.error or "").lower()

    # Path traversal blocked
    r_trav = gw.execute_turn(
        2, ToolLoopTurn(action="tool_call", tool_name="read_file", path="../outside.txt")
    )
    assert r_trav.ok is False

    # Out-of-scope write prefix blocked (backend gateway cannot touch frontend/)
    r_scope = gw.execute_turn(
        3,
        ToolLoopTurn(
            action="tool_call",
            tool_name="write_file",
            path="frontend/index.html",
            content="<h1>Hacked</h1>",
        ),
    )
    assert r_scope.ok is False
    assert "Write denied" in (r_scope.error or "")

    # Ambiguous patch target (matches twice) rejected cleanly
    r_amb = gw.execute_turn(
        4,
        ToolLoopTurn(
            action="tool_call",
            tool_name="patch_file",
            path="backend/app.py",
            target="x = 1",
            replacement="x = 2",
        ),
    )
    assert r_amb.ok is False
    assert "matched 2 times" in (r_amb.error or "")

    # Oversized write rejected
    r_big = gw.execute_turn(
        5,
        ToolLoopTurn(
            action="tool_call",
            tool_name="write_file",
            path="backend/huge.py",
            content="a" * (MAX_WRITE_BYTES + 10),
        ),
    )
    assert r_big.ok is False
    assert "limit" in (r_big.error or "").lower()

    # Read-only gateway blocks all writes
    ro_gw = AgentToolGateway(ws, read_only=True)
    r_ro = ro_gw.execute_turn(
        1,
        ToolLoopTurn(
            action="tool_call", tool_name="write_file", path="backend/new.py", content="pass"
        ),
    )
    assert r_ro.ok is False
    assert "read-only" in (r_ro.error or "").lower()


class _ScriptedLLM(LLMClient):
    """Deterministic mock LLMClient returning a fixed sequence of ToolLoopTurn objects."""

    def __init__(self, turns: list[ToolLoopTurn]) -> None:
        self._turns = list(turns)
        self._idx = 0

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[Any]:
        turn = self._turns[min(self._idx, len(self._turns) - 1)]
        self._idx += 1
        return LLMResponse(
            content=turn.model_dump_json(),
            parsed=turn,
            usage=LLMUsage(
                prompt_tokens=100,
                completion_tokens=40,
                estimated_cost_usd=Decimal("0.000500"),
            ),
            provider="fake",
            model="scripted-test",
        )


class _DummyOut(BaseModel):
    ok: bool = True


class _ToolTestAgent(BaseAgent[_DummyOut]):
    role = AgentRole.BACKEND
    system_prompt = "You are a backend engineer."
    output_schema = _DummyOut

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="single-shot", usage=usage)


async def test_base_agent_run_with_tools_executes_multi_turn_read_and_patch(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    ws.write_text("backend/calc.py", "def add(a, b):\n    return a - b\n")
    gw = AgentToolGateway(ws, allowed_write_prefixes=["backend/"])

    llm = _ScriptedLLM(
        [
            ToolLoopTurn(action="tool_call", tool_name="list_files", prefix="backend/"),
            ToolLoopTurn(action="tool_call", tool_name="read_file", path="backend/calc.py"),
            ToolLoopTurn(
                action="tool_call",
                tool_name="patch_file",
                path="backend/calc.py",
                target="return a - b",
                replacement="return a + b",
            ),
            ToolLoopTurn(
                action="final_answer",
                summary="Fixed subtraction bug in backend/calc.py.",
            ),
        ]
    )

    agent = _ToolTestAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="calc-api",
        prompt="Fix the bug in add()",
        task_title="Fix add()",
        workspace_root=str(ws.root),
    )

    result = await agent.run_with_tools(ctx, gw, max_turns=6)

    assert result.summary == "Fixed subtraction bug in backend/calc.py."
    assert ws.read_text("backend/calc.py") == "def add(a, b):\n    return a + b\n"
    assert len(result.artifacts) == 1
    assert result.artifacts[0].path == "backend/calc.py"
    assert result.usage.prompt_tokens == 400
    assert result.usage.completion_tokens == 160
    assert result.usage.estimated_cost_usd == Decimal("0.002000")
    assert result.raw_output["turns_used"] == 4
    assert result.raw_output["terminated_by_budget"] is False
    assert len(result.raw_output["tool_audit"]) == 3


async def test_base_agent_run_with_tools_enforces_hard_max_turns_budget(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    ws.write_text("backend/a.py", "x = 1\n")
    gw = AgentToolGateway(ws)

    # Scripted LLM never returns final_answer -> must stop cleanly at max_turns=3
    llm = _ScriptedLLM([ToolLoopTurn(action="tool_call", tool_name="list_files")])
    agent = _ToolTestAgent(llm)
    ctx = AgentContext(
        run_id="r2", task_id="t2", project_name="loop", prompt="loop", task_title="loop"
    )

    result = await agent.run_with_tools(ctx, gw, max_turns=3)
    assert result.raw_output["turns_used"] == 3
    assert result.raw_output["terminated_by_budget"] is True
    assert len(result.raw_output["tool_audit"]) == 3
