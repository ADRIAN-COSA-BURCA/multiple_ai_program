"""Phase B tests: polyglot repository scanner, surgical patch editing, and iterate workflow."""

from __future__ import annotations

from pathlib import Path

import pytest

from factory.agents.backend import (
    BackendAgent,
    FilePatch,
    SearchReplaceEdit,
    apply_file_patches,
)
from factory.agents.base import AgentContext
from factory.db.models import Run
from factory.ingestion.scanner import render_repo_map, scan_repository
from factory.llm import FakeLLMClient
from factory.pipelines import execute_iterate_run
from factory.schemas import RunMode, RunStatus


def test_polyglot_scanner_extracts_web_and_mobile_symbols(tmp_path: Path):
    # TypeScript / Next.js + Express
    (tmp_path / "web" / "app" / "api" / "items").mkdir(parents=True)
    (tmp_path / "web" / "app" / "api" / "items" / "route.ts").write_text(
        "import { NextResponse } from 'next/server';\n"
        "export const formatItem = (x: string) => x.trim();\n"
        "export async function GET() { return NextResponse.json([]); }\n",
        encoding="utf-8",
    )
    (tmp_path / "web" / "next.config.ts").write_text("export default {};\n", encoding="utf-8")

    # PHP / Laravel
    (tmp_path / "php").mkdir()
    (tmp_path / "php" / "routes.php").write_text(
        "<?php\nuse App\\Controllers\\HomeController;\n"
        "class HomeController { public function index() {} }\n"
        "Route::get('/dashboard', [HomeController::class, 'index']);\n",
        encoding="utf-8",
    )

    # Android / Kotlin
    (tmp_path / "android" / "app" / "src" / "main").mkdir(parents=True)
    (tmp_path / "android" / "build.gradle.kts").write_text("plugins {}\n", encoding="utf-8")
    (tmp_path / "android" / "app" / "src" / "main" / "AndroidManifest.xml").write_text(
        "<manifest package='com.demo.app'/>\n", encoding="utf-8"
    )
    (tmp_path / "android" / "app" / "src" / "main" / "HomeScreen.kt").write_text(
        "import androidx.compose.runtime.Composable\n"
        "data class UiState(val loading: Boolean)\n"
        "@Composable\nfun HomeScreen() {}\n",
        encoding="utf-8",
    )

    # Flutter / Dart
    (tmp_path / "flutter" / "lib").mkdir(parents=True)
    (tmp_path / "flutter" / "pubspec.yaml").write_text("name: demo_mobile\n", encoding="utf-8")
    (tmp_path / "flutter" / "lib" / "main.dart").write_text(
        "import 'package:flutter/material.dart';\n"
        "class DemoApp extends StatelessWidget {\n"
        "  Widget build(BuildContext context) { return Container(); }\n"
        "}\n",
        encoding="utf-8",
    )

    # Swift / iOS
    (tmp_path / "ios").mkdir()
    (tmp_path / "ios" / "ContentView.swift").write_text(
        "import SwiftUI\nstruct ContentView: View {\n  func loadData() {}\n}\n",
        encoding="utf-8",
    )

    # HTML website
    (tmp_path / "index.html").write_text(
        "<!doctype html><html><head><title>Acme Studio</title>"
        "<link rel='stylesheet' href='styles.css'></head>"
        "<body><form action='/contact'></form><script src='app.js'></script></body></html>\n",
        encoding="utf-8",
    )

    scan = scan_repository(tmp_path)
    assert {"TypeScript", "PHP", "Kotlin", "Dart", "Swift", "HTML"} <= set(scan.language_files)
    assert "android/build.gradle.kts" in scan.key_configs
    assert "android/app/src/main/AndroidManifest.xml" in scan.key_configs
    assert "flutter/pubspec.yaml" in scan.key_configs
    assert "web/next.config.ts" in scan.key_configs

    rendered = render_repo_map(scan)
    assert "formatItem" in rendered
    assert "GET (web/app/api/items/route.ts)" in rendered
    assert "GET /dashboard" in rendered
    assert "HomeScreen" in rendered
    assert "DemoApp" in rendered
    assert "ContentView" in rendered
    assert "title:Acme Studio" in rendered
    assert "FORM /contact" in rendered


def test_apply_file_patches_handles_large_files_and_rejects_bad_targets():
    # Build a >12 KB file (far larger than the old 6 KB truncation wall)
    padding = "\n".join(f"# line {i}" for i in range(1200))
    large_file = f"{padding}\ndef greet():\n    return 'hello'\n"
    assert len(large_file) > 10_000

    result = apply_file_patches(
        {"app/greet.py": large_file},
        [
            FilePatch(
                path="app/greet.py",
                edits=[
                    SearchReplaceEdit(
                        old_text="def greet():\n    return 'hello'",
                        new_text="def greet(name: str = 'world'):\n    return f'hello {name}'",
                    )
                ],
            )
        ],
    )
    assert len(result) == 1
    assert "def greet(name: str = 'world'):" in result[0].content
    assert "# line 0" in result[0].content

    # Missing target raises ValueError
    with pytest.raises(ValueError, match="did not match existing content"):
        apply_file_patches(
            {"app/greet.py": large_file},
            [
                FilePatch(
                    path="app/greet.py",
                    edits=[SearchReplaceEdit(old_text="nonexistent()", new_text="x()")],
                )
            ],
        )

    # Ambiguous target raises ValueError
    with pytest.raises(ValueError, match="matched 2 locations"):
        apply_file_patches(
            {"a.py": "x = 1\nx = 1\n"},
            [FilePatch(path="a.py", edits=[SearchReplaceEdit(old_text="x = 1", new_text="x = 2")])],
        )


async def test_backend_iterate_workspace_uses_surgical_patches():
    llm = FakeLLMClient(
        responses=[
            {
                "summary": "Added dark mode class to body",
                "files": [],
                "patches": [
                    {
                        "path": "frontend/index.html",
                        "edits": [
                            {
                                "old_text": "<body>",
                                "new_text": '<body class="dark-mode">',
                            }
                        ],
                    }
                ],
                "run_instructions": "Open frontend/index.html",
            }
        ]
    )
    agent = BackendAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="site",
        prompt="Portfolio site",
        task_title="Iterate",
    )
    res = await agent.iterate_workspace(
        ctx,
        existing_files={"frontend/index.html": "<html><body><h1>Hi</h1></body></html>"},
        instruction="Add dark mode class to body",
    )
    by_path = {a.path: a.content for a in res.artifacts}
    assert '<body class="dark-mode">' in by_path["frontend/index.html"]


async def test_execute_iterate_run_and_http_endpoint(client, tmp_path, db_session, workspaces_dir):
    # 1. Direct pipeline test on a completed build_new workspace with pytest
    run = Run(
        project_name="calc-app",
        prompt="Build a calculator",
        mode=RunMode.BUILD_NEW.value,
        status=RunStatus.COMPLETED.value,
    )
    db_session.add(run)
    await db_session.commit()

    ws = tmp_path / run.id
    (ws / "app").mkdir(parents=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "app" / "__init__.py").write_text("")
    (ws / "app" / "math_ops.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n")
    (ws / "tests" / "test_math.py").write_text(
        "from app.math_ops import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
    )

    llm = FakeLLMClient(
        responses=[
            {
                "summary": "Added subtract function and test",
                "files": [],
                "patches": [
                    {
                        "path": "app/math_ops.py",
                        "edits": [
                            {
                                "old_text": "    return a + b\n",
                                "new_text": (
                                    "    return a + b\n\n\n"
                                    "def sub(a: int, b: int) -> int:\n"
                                    "    return a - b\n"
                                ),
                            }
                        ],
                    },
                    {
                        "path": "tests/test_math.py",
                        "edits": [
                            {
                                "old_text": "from app.math_ops import add",
                                "new_text": "from app.math_ops import add, sub",
                            },
                            {
                                "old_text": "    assert add(2, 3) == 5\n",
                                "new_text": (
                                    "    assert add(2, 3) == 5\n\n\n"
                                    "def test_sub():\n"
                                    "    assert sub(5, 2) == 3\n"
                                ),
                            },
                        ],
                    },
                ],
                "run_instructions": "pytest",
            }
        ]
    )

    outcome = await execute_iterate_run(
        db_session,
        run.id,
        llm,
        tmp_path,
        instruction="Add a subtract function and unit test",
    )
    assert outcome["status"] == "passed"
    assert set(outcome["updated_files"]) == {"app/math_ops.py", "tests/test_math.py"}
    assert "def sub(" in (ws / "app" / "math_ops.py").read_text()

    # 2. HTTP endpoint rejects pending run with 409
    created = await client.post(
        "/runs", json={"project_name": "pending-site", "prompt": "Build a site"}
    )
    pending_id = created.json()["id"]
    resp = await client.post(
        f"/runs/{pending_id}/iterate",
        json={"instruction": "Add a pricing section"},
    )
    assert resp.status_code == 409
