"""Regression tests for P0 security, boundary, ownership, and LLM adapter hardening."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from factory.agents.auth import _is_fastapi_backend, _load_template
from factory.agents.auth_modes import parse_auth_directive
from factory.agents.backend import GeneratedFile
from factory.agents.code_inspector import _SQL_DANGER_RE, _safe_subprocess_env
from factory.agents.devops import DevOpsAgent, DevOpsOutput
from factory.agents.security import (
    SecurityFinding,
    SecurityReviewerAgent,
    SecurityReviewOutput,
    _should_skip_workspace_file,
)
from factory.llm.anthropic_client import AnthropicLLMClient
from factory.llm.base import LLMError, LLMImage, LLMMessage, LLMUsage
from factory.llm.fake import FakeLLMClient
from factory.llm.ollama_client import OllamaLLMClient
from factory.llm.openai_client import OpenAILLMClient
from factory.schemas.vault import VaultEntryCreate
import yaml

from factory.tools.approvals import (
    DEFAULT_APPROVALS_YAML,
    ApprovalPolicy,
    evaluate_gate_policy,
)
from factory.tools.db_verifier import _verify_mysql_live, _verify_static_linter
from factory.tools.workspace import WorkspaceBoundaryError, resolve_run_workspace_path


class _TinyOut(BaseModel):
    ok: bool


def test_p0_1_db_verifier_mysql_least_privilege_and_no_argv_password():
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))

        class _Proc:
            returncode = 0
            stdout = "users\n" if "SHOW TABLES" in kwargs.get("input", "") else "2\n"
            stderr = ""

        return _Proc()

    with patch("factory.tools.db_verifier.subprocess.run", side_effect=fake_run):
        res = _verify_mysql_live(
            "mysql",
            "CREATE TABLE users (id INT PRIMARY KEY);",
            "INSERT INTO users VALUES (1), (2);",
            "DROP TABLE users;",
            "super_secret_root_pw",
            container_name="custom-mysql",
        )

    assert res is not None
    assert len(calls) >= 4
    # Password must never appear as -p... in argv
    for cmd in calls:
        assert not any(arg.startswith("-p") for arg in cmd), f"Password leaked in argv: {cmd}"
        assert "custom-mysql" in cmd
    # Setup and teardown use root; untrusted schema/seed/down use _vusr_*
    assert calls[0][calls[0].index("-u") + 1] == "root"
    assert calls[1][calls[1].index("-u") + 1].startswith("_vusr_")
    assert calls[-1][calls[-1].index("-u") + 1] == "root"


def test_p0_1_static_linter_handles_comments_and_escaped_quotes():
    sql = """
    -- Comment with stray ( paren
    /* Block comment with ) paren */
    CREATE TABLE items (
        id INT PRIMARY KEY,
        note TEXT DEFAULT 'it''s (fine)'
    );
    """
    res = _verify_static_linter("postgresql", sql, "", "")
    assert res.passed is True
    assert res.tables_created == 1


def test_p0_2_auth_templates_and_detection_hardened():
    api_key_cfg = _load_template("api_key_config.py")
    assert "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918" not in api_key_cfg

    builtin_router = _load_template("builtin_router.py")
    logout_idx = builtin_router.index('@router.post("/logout")')
    assert "Depends(verify_csrf)" in builtin_router[logout_idx : logout_idx + 260]

    admin_cfg = _load_template("admin_config.py")
    assert 'APP_ENV == "production" and not COOKIE_SECURE' in admin_cfg

    admin_router = _load_template("admin_router.py")
    assert "_check_login_rate_limit" in admin_router
    assert "X-CSRF-Token" in admin_router

    # Prose mention of Python in a Node.js architecture must not trigger FastAPI auth
    node_arch = "## Tech Stack\n- Node.js + Express + PostgreSQL\n\n## Notes\nWe migrated away from Python."
    assert _is_fastapi_backend(node_arch) is False
    assert _is_fastapi_backend("## Tech Stack\n- Python 3.12 + FastAPI") is True

    # Unbolded Auth mode directive is parsed cleanly
    assert parse_auth_directive("Auth mode: builtin\nAuth provider: local") == ("builtin", "local")


def test_p0_3_security_skips_secrets_and_aligns_with_approvals():
    assert _should_skip_workspace_file(".env") is True
    assert _should_skip_workspace_file("backend/.env.production") is True
    assert _should_skip_workspace_file("certs/server.key") is True
    assert _should_skip_workspace_file("id_rsa") is True
    assert _should_skip_workspace_file(".env.example") is False
    assert _should_skip_workspace_file("app/main.py") is False

    # DEFAULT_APPROVALS_YAML includes all restored sensitive patterns
    policy = ApprovalPolicy.model_validate(yaml.safe_load(DEFAULT_APPROVALS_YAML))
    assert ".env" in policy.require_human_paths
    assert "**/Dockerfile" in policy.require_human_paths
    assert "migrations/**" in policy.require_human_paths
    assert "production deploy" in policy.require_human_keywords

    # Auto-fixed finding renders FIXED (AUTO-REPAIRED) and does not falsely block approvals
    agent = SecurityReviewerAgent(FakeLLMClient())
    out = SecurityReviewOutput(
        overall_risk="low",
        summary="Fixed SQLi",
        findings=[
            SecurityFinding(
                title="SQL Injection",
                severity="critical",
                file_path="app/db.py",
                description="Raw SQL",
                remediation="Use params",
                verified=True,
            )
        ],
        passed_checks=[],
    )
    md = agent._render_markdown(
        out,
        depth="standard",
        repaired_files=["app/db.py"],
        fixed_finding_indices={1},
        post_fix_test_summary="PASS",
    )
    assert "FIXED (AUTO-REPAIRED)" in md
    decision = evaluate_gate_policy(
        policy,
        policy_source=".factory/approvals.yml",
        gate_name="release_review",
        prompt="Simple static landing page",
        changed_paths=["app/db.py"],
        security_review_text=md,
    )
    assert decision.auto_approved is True


def test_p0_4_path_traversal_and_devops_boundary_guards(tmp_path: Path):
    with pytest.raises(ValidationError):
        VaultEntryCreate(
            name="Bad Vault",
            slug="bad-vault",
            category="frontend_ui",
            language="css",
            description="Traversal attempt",
            interface_contract="n/a",
            files={"../../etc/passwd": "boom"},
        )

    with pytest.raises(WorkspaceBoundaryError):
        resolve_run_workspace_path(tmp_path, "run-1", target_dir=".")

    devops = DevOpsAgent(FakeLLMClient())
    with pytest.raises(ValueError, match="container/infra"):
        devops.to_result(
            DevOpsOutput(
                summary="s",
                stack_detected="python",
                files=[GeneratedFile(path="app/main.py", content="print('hijacked')")],
            ),
            LLMUsage(),
        )


def test_p0_5_code_inspector_sql_regex_and_env_stripping(monkeypatch: pytest.MonkeyPatch):
    sql = "DELETE FROM users;\nSELECT * FROM items WHERE id = 1;"
    assert _SQL_DANGER_RE.search(sql) is not None

    monkeypatch.setenv("GEMINI_API_KEY", "secret-key-123")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-456")
    env = _safe_subprocess_env()
    assert "GEMINI_API_KEY" not in env
    assert "OPENAI_API_KEY" not in env


async def test_p0_6_llm_vision_and_openai_reasoning_clamping():
    captured: dict[str, dict] = {}

    def anthropic_handler(request: httpx.Request) -> httpx.Response:
        captured["anthropic"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "content": [{"type": "tool_use", "name": "emit_structured_output", "input": {"ok": True}}],
                "stop_reason": "tool_use",
                "usage": {"input_tokens": 10, "output_tokens": 5},
            },
        )

    anth = AnthropicLLMClient(
        api_key="test",
        model="claude-3-5-sonnet",
        transport=httpx.MockTransport(anthropic_handler),
    )
    await anth.generate(
        [
            LLMMessage(
                role="user",
                content="Check UI",
                images=[LLMImage(mime_type="image/png", data_base64="AAAA")],
            )
        ],
        response_schema=_TinyOut,
        max_tokens=32768,
    )
    assert captured["anthropic"]["max_tokens"] == 8192
    blocks = captured["anthropic"]["messages"][0]["content"]
    assert any(b.get("type") == "image" for b in blocks)

    def ollama_handler(request: httpx.Request) -> httpx.Response:
        captured["ollama"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={"message": {"content": '{"ok": true}'}, "done_reason": "stop"},
        )

    oll = OllamaLLMClient(model="llava", transport=httpx.MockTransport(ollama_handler))
    await oll.generate(
        [
            LLMMessage(
                role="user",
                content="Check UI",
                images=[LLMImage(mime_type="image/png", data_base64="data:image/png;base64,BBBB")],
            )
        ],
        response_schema=_TinyOut,
    )
    assert captured["ollama"]["messages"][0]["images"] == ["BBBB"]

    def openai_handler(request: httpx.Request) -> httpx.Response:
        captured["openai"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": None, "refusal": "Policy refusal"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 1},
            },
        )

    oai = OpenAILLMClient(api_key="test", model="o3-mini", transport=httpx.MockTransport(openai_handler))
    with pytest.raises(LLMError, match="refused"):
        await oai.generate(
            [LLMMessage(role="user", content="Hi")],
            response_schema=_TinyOut,
            max_tokens=4000,
        )
    assert "max_completion_tokens" in captured["openai"]
    assert "temperature" not in captured["openai"]
