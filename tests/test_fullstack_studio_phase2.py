"""Phase FS-2 tests: Full-Stack Vault packs, AuthAgent <-> db_contract reconciliation, API contracts."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from factory.agents.auth import AuthAgent
from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext
from factory.agents.frontend import FrontendAgent
from factory.llm.fake import FakeLLMClient
from factory.tools.vault import _score_entry, infer_prompt_stacks, parse_entry_metadata
from factory.tools.vault_builtins import BUILTIN_VAULT_PACKS


def test_fullstack_vault_packs_are_loaded_and_valid():
    by_slug = {p["slug"]: p for p in BUILTIN_VAULT_PACKS}
    for slug, expected_file in (
        ("js-api-client", "frontend/assets/js/api-client.js"),
        ("ui-auth-portal", "frontend/assets/js/auth-portal.js"),
        ("ui-admin-dashboard", "frontend/assets/js/admin-dashboard.js"),
    ):
        assert slug in by_slug, f"Missing builtin Vault pack: {slug}"
        pack = by_slug[slug]
        assert pack["metadata"]["tier"] == "fullstack"
        assert expected_file in pack["files"]
        js_code = pack["files"][expected_file]
        assert len(js_code.strip()) > 200

        # Syntax check every JS asset with node --check when available
        if shutil.which("node"):
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tmp:
                tmp.write(js_code)
                tmp_path = tmp.name
            try:
                proc = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True, check=False)
                assert proc.returncode == 0, f"{expected_file} syntax error: {proc.stderr}"
            finally:
                Path(tmp_path).unlink(missing_ok=True)


def test_fullstack_vault_scoring_prefers_dynamic_apps_over_static():
    class _StubEntry:
        def __init__(self, pack: dict):
            self.slug = pack["slug"]
            self.name = pack["name"]
            self.language = pack["language"]
            self.tags = pack["tags"]
            self.description = pack["description"]
            self.metadata_json = pack["metadata"]

    by_slug = {p["slug"]: _StubEntry(p) for p in BUILTIN_VAULT_PACKS}
    fs_prompt = "Build a full-stack FastAPI + MySQL web app with RBAC auth login and admin CRUD dashboard"
    fs_stacks = infer_prompt_stacks(fs_prompt)

    for slug in ("js-api-client", "ui-auth-portal", "ui-admin-dashboard"):
        entry = by_slug[slug]
        score = _score_entry(entry, parse_entry_metadata(entry), fs_prompt.lower(), fs_stacks)
        assert score >= 40, f"Expected high score for {slug} on fullstack prompt, got {score}"

    static_prompt = "Build a static website for a local bakery (Backend: none, Database: none)"
    static_stacks = infer_prompt_stacks(static_prompt)
    for slug in ("js-api-client", "ui-auth-portal", "ui-admin-dashboard"):
        entry = by_slug[slug]
        score = _score_entry(entry, parse_entry_metadata(entry), static_prompt.lower(), static_stacks)
        assert score < 25, f"Did not expect high score for {slug} on static prompt, got {score}"


async def test_auth_agent_reconciles_db_contract_for_fastapi_and_php():
    contract = json.dumps(
        {
            "engine": "mysql",
            "primary_key": "bigint_auto",
            "auth_mode": "rbac_full",
            "auth_tables": ["users", "roles", "user_sessions"],
        }
    )
    agent = AuthAgent(FakeLLMClient())

    # FastAPI builtin
    ctx_py = AgentContext(
        run_id="r1",
        task_id="t3",
        project_name="car-portal",
        prompt="Build full-stack car dealership",
        task_title="Auth",
        prior_artifacts={
            "architecture": "## Tech Stack\n- Python 3.12 + FastAPI\n\n**Auth mode:** `builtin`",
            "db_contract": contract,
        },
    )
    res_py = await agent.run(ctx_py)
    spec_py = next(a.content for a in res_py.artifacts if a.path == "docs/auth_spec.md")
    assert "Database Contract Reconciliation" in spec_py
    assert "`users`, `roles`, `user_sessions`" in spec_py
    assert "`mysql`" in spec_py

    # PHP spec_only
    ctx_php = AgentContext(
        run_id="r2",
        task_id="t3",
        project_name="car-portal-php",
        prompt="Build PHP car dealership",
        task_title="Auth",
        prior_artifacts={
            "architecture": "## Tech Stack\n- PHP 8.3 + MySQL PDO\n\n**Auth mode:** `builtin`",
            "db_contract": contract,
        },
    )
    res_php = await agent.run(ctx_php)
    spec_php = next(a.content for a in res_php.artifacts if a.path == "docs/auth_spec.md")
    assert "Database Contract Reconciliation" in spec_php
    assert "`users`, `roles`, `user_sessions`" in spec_php


def test_backend_and_frontend_inject_fullstack_rest_and_ui_contracts():
    ctx = AgentContext(
        run_id="r1",
        task_id="t5",
        project_name="car-portal",
        prompt="# Full-Stack Studio Specification\nBuild a FastAPI + MySQL car dealership app.",
        task_title="Implement",
        prior_artifacts={
            "architecture": "## Tech Stack\n- Python 3.12 + FastAPI + MySQL",
            "db_contract": '{"engine": "mysql", "tables": [{"name": "vehicles"}]}',
        },
    )
    llm = FakeLLMClient()
    be_prompt = BackendAgent(llm).build_user_prompt(ctx)
    assert "FULL-STACK REST CONTRACT" in be_prompt
    assert '{"items": [...], "total": int, "limit": int, "offset": int}' in be_prompt

    fe_prompt = FrontendAgent(llm).build_user_prompt(ctx)
    assert "FULL-STACK DYNAMIC UI CONTRACT" in fe_prompt
    assert "window.FSApi" in fe_prompt
    assert "window.FS_ADMIN_ENTITIES" in fe_prompt
