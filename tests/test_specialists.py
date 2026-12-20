"""Tests for Option A: Dynamic Specialist Expert System."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext
from factory.agents.code_inspector import CodeInspectionOutput, CodeInspectorAgent
from factory.agents.frontend import FrontendAgent
from factory.agents.specialists import (
    DATABASE_SQL_SPECIALIST,
    DEVOPS_CLOUD_SPECIALIST,
    GENERAL_SPECIALIST,
    JAVA_BACKEND_SPECIALIST,
    MOBILE_SPECIALIST,
    NODE_TS_BACKEND_SPECIALIST,
    PHP_BACKEND_SPECIALIST,
    PYTHON_BACKEND_SPECIALIST,
    REACT_NEXTJS_SPECIALIST,
    WEB_UI_SPECIALIST,
    format_specialist_prompt,
    get_specialist_for_language,
    list_specialists,
    select_specialists_for_context,
)
from factory.api.deps import get_llm_client
from factory.api.main import app
from factory.llm.fake import FakeLLMClient


def test_list_specialists_returns_all_thirteen_packs() -> None:
    specs = list_specialists()
    assert len(specs) == 13
    ids = {s.id for s in specs}
    assert {
        "python_backend",
        "php_backend",
        "node_ts_backend",
        "java_backend",
        "web_ui",
        "react_nextjs",
        "mobile",
        "database_sql",
        "devops_cloud",
        "rag_pgvector",
        "python_analytics_pandas",
        "react_vite_bi",
        "general",
    } == ids


@pytest.mark.parametrize(
    ("lang", "filename", "code_hint", "expected"),
    [
        ("python", "app.py", "", PYTHON_BACKEND_SPECIALIST),
        ("php", "UserSecurityService.php", "", PHP_BACKEND_SPECIALIST),
        ("java", "WalletTransferService.java", "", JAVA_BACKEND_SPECIALIST),
        ("html", "index.html", "", WEB_UI_SPECIALIST),
        ("css", "styles.css", "", WEB_UI_SPECIALIST),
        ("javascript", "app.js", "document.querySelector('#btn')", WEB_UI_SPECIALIST),
        ("javascript", "server.js", "const app = express();", NODE_TS_BACKEND_SPECIALIST),
        ("typescript", "server.ts", "import Fastify from 'fastify';", NODE_TS_BACKEND_SPECIALIST),
        (
            "typescript",
            "Button.tsx",
            "export function Button() { useState(0); }",
            REACT_NEXTJS_SPECIALIST,
        ),
        ("tsx", "Page.tsx", "", REACT_NEXTJS_SPECIALIST),
        ("kotlin", "MainActivity.kt", "", MOBILE_SPECIALIST),
        ("dart", "main.dart", "", MOBILE_SPECIALIST),
        ("swift", "ContentView.swift", "", MOBILE_SPECIALIST),
        ("sql", "schema.sql", "", DATABASE_SQL_SPECIALIST),
        ("dockerfile", "Dockerfile", "", DEVOPS_CLOUD_SPECIALIST),
        ("text", "notes.txt", "", GENERAL_SPECIALIST),
    ],
)
def test_get_specialist_for_language(
    lang: str, filename: str, code_hint: str, expected: object
) -> None:
    assert get_specialist_for_language(lang, code_hint=code_hint, filename=filename) == expected


def test_select_specialists_for_php_mysql_backend() -> None:
    selected = select_specialists_for_context(
        "Build a PHP 8.3 and MySQL e-commerce API with PDO prepared statements.",
        role_scope="backend",
    )
    ids = [s.id for s in selected]
    assert "php_backend" in ids
    assert "database_sql" in ids


def test_select_specialists_for_frontend_keeps_web_ui_or_react() -> None:
    react_specs = select_specialists_for_context(
        "Build a Next.js + React + TypeScript dashboard with Tailwind.",
        role_scope="frontend",
    )
    assert react_specs[0].id == "react_nextjs"

    static_specs = select_specialists_for_context(
        "Build a responsive HTML5, CSS3, and vanilla JS portfolio landing page.",
        role_scope="frontend",
    )
    assert static_specs[0].id == "web_ui"


def test_agents_inject_dynamic_specialist_into_system_prompt() -> None:
    llm = FakeLLMClient()
    backend = BackendAgent(llm)
    php_ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="shop",
        prompt="Build a PHP 8.3 Laravel backend with MySQL.",
        task_title="Backend",
    )
    backend_sys = backend.get_system_prompt(php_ctx)
    assert "Active Specialist: PHP Backend Specialist" in backend_sys
    assert "hash_equals" in backend_sys

    frontend = FrontendAgent(llm)
    react_ctx = AgentContext(
        run_id="r1",
        task_id="t2",
        project_name="shop",
        prompt="Build a Next.js React TypeScript frontend.",
        task_title="Frontend",
    )
    frontend_sys = frontend.get_system_prompt(react_ctx)
    assert "Active Specialist: React / Next.js / TypeScript Specialist" in frontend_sys
    assert "dangerouslySetInnerHTML" in frontend_sys

    inspector = CodeInspectorAgent(llm)
    java_spec = inspector.resolve_specialist(
        language="java", code="public class A {}", filename="A.java"
    )
    assert java_spec.id == "java_backend"
    prompt_block = format_specialist_prompt([java_spec], mode="inspect")
    assert "JAVA INSPECTION CHECKLIST" in prompt_block
    assert "synchronized" in prompt_block
    build_block = format_specialist_prompt([java_spec], mode="build")
    assert "BigDecimal" in build_block


@pytest.mark.asyncio
async def test_inspect_endpoints_return_specialist_metadata() -> None:
    fake_llm = FakeLLMClient(
        [
            CodeInspectionOutput(
                detected_language="php",
                health_score=90,
                summary="Clean PHP snippet.",
                findings=[],
                upgrade_suggestions=[],
                improved_code="<?php\ndeclare(strict_types=1);\n$x = 1;\necho $x;\n",
                rewrite_notes="Added strict_types.",
            )
        ]
    )
    app.dependency_overrides[get_llm_client] = lambda: fake_llm
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            catalog_res = await client.get("/inspect/specialists")
            assert catalog_res.status_code == 200
            catalog = catalog_res.json()
            assert len(catalog) == 13
            assert any(item["id"] == "php_backend" for item in catalog)

            inspect_res = await client.post(
                "/inspect",
                json={
                    "code": "<?php\n$x = 1;\necho $x;\n",
                    "filename": "index.php",
                    "language": "auto",
                    "scope": "full_file",
                },
            )
            assert inspect_res.status_code == 200
            body = inspect_res.json()
            assert body["detected_language"] == "php"
            assert body["specialist_id"] == "php_backend"
            assert body["specialist_name"] == "PHP Backend Specialist"
            assert "Active Specialist: PHP Backend Specialist" in fake_llm.calls[0][0].content
    finally:
        app.dependency_overrides.pop(get_llm_client, None)
