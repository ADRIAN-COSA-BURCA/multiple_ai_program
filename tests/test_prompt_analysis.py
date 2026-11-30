"""Tests for pre-flight prompt analysis gate, engineering blueprint, and folder pickers."""

from __future__ import annotations

from factory.agents import ENGINEERING_BLUEPRINT, STATIC_SITE_BLUEPRINT, ArchitectAgent


def test_blueprints_are_included_in_build_agent_prompts():
    from factory.agents.base import AgentContext
    from factory.agents.blueprint import select_blueprint
    from factory.llm.fake import FakeLLMClient

    assert "3-Tier / 4-Tier" in ENGINEERING_BLUEPRINT
    assert "Static Website Blueprint" in STATIC_SITE_BLUEPRINT
    arch_prompt = ArchitectAgent(FakeLLMClient()).build_user_prompt(
        AgentContext(
            run_id="r1",
            task_id="t1",
            project_name="demo",
            prompt="Build a FastAPI app",
            task_title="Design architecture",
        )
    )
    assert "Engineering Blueprint (Clean Architecture)" in arch_prompt
    assert "PHP 8.3+ / MySQL Blueprint" in select_blueprint("web_app", "PHP + MySQL", "local")
    assert "Python / FastAPI Blueprint" in select_blueprint("web_app", "FastAPI + MySQL", "azure")
    assert "Android Mobile Blueprint" in select_blueprint(
        "mobile", "Kotlin Jetpack Compose", "local"
    )


async def test_analyze_build_new_vague_then_clarified(client):
    # 1. Vague prompt -> is_sufficient=False with clarifying questions
    r1 = await client.post(
        "/runs/analyze",
        json={
            "project_name": "bakery-site",
            "prompt": "Build a static website for a bakery",
            "mode": "build_new",
        },
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["is_sufficient"] is False
    assert body1["readiness_score"] < 80
    assert body1["stack"]["app_type"] == "static_website"
    assert len(body1["questions"]) >= 2

    # 2. Submit answers -> is_sufficient=True
    r2 = await client.post(
        "/runs/analyze",
        json={
            "project_name": "bakery-site",
            "prompt": "Build a static website for a bakery",
            "mode": "build_new",
            "answers": {
                "app_type": "Static Website (HTML/CSS/JS, no backend)",
                "frontend": "Modern HTML5 + Responsive CSS + Vanilla JS",
                "backend_db": "None (Pure Static Site)",
            },
        },
    )
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["is_sufficient"] is True
    assert body2["readiness_score"] >= 85
    assert body2["questions"] == []


async def test_analyze_ingest_existing_scans_repo_and_checks_sufficiency(client, tmp_path):
    repo = tmp_path / "sample_app"
    (repo / "app").mkdir(parents=True)
    (repo / "app" / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")

    r1 = await client.post(
        "/runs/analyze",
        json={
            "project_name": "sample-fix",
            "prompt": "fix bugs",
            "mode": "ingest_existing",
            "source_path": str(repo),
        },
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["repo_scanned"] is True
    assert b1["is_sufficient"] is False
    assert len(b1["questions"]) >= 1

    r2 = await client.post(
        "/runs/analyze",
        json={
            "project_name": "sample-fix",
            "prompt": "fix bugs",
            "mode": "ingest_existing",
            "source_path": str(repo),
            "answers": {"fix_scope": "Fix specific bug / failing tests"},
        },
    )
    assert r2.status_code == 200
    assert r2.json()["is_sufficient"] is True


async def test_upload_source_browse_sources_and_list_run_files(client):
    # Upload local folder files (ignoring .env and node_modules)
    up = await client.post(
        "/runs/upload-source",
        json={
            "folder_name": "my-site",
            "files": [
                {"path": "index.html", "content": "<h1>Hello</h1>"},
                {"path": "styles.css", "content": "body { margin: 0; }"},
                {"path": ".env", "content": "SECRET=123"},
                {"path": "node_modules/pkg/a.js", "content": "x"},
                {"path": "../escape.txt", "content": "bad"},
            ],
        },
    )
    assert up.status_code == 200
    up_body = up.json()
    assert up_body["file_count"] == 2
    assert up_body["skipped_count"] == 3
    assert "_uploads" in up_body["source_path"]

    # Browse container sources includes the uploaded folder
    browse = await client.get("/runs/browse-sources")
    assert browse.status_code == 200
    assert any(item["name"].startswith("uploaded/") for item in browse.json())

    # Create + start a build_new run and list its workspace files for Save to Folder
    created = await client.post(
        "/runs",
        json={"project_name": "export-demo", "prompt": "Build a todo API"},
    )
    run_id = created.json()["id"]
    await client.post(f"/runs/{run_id}/start")
    files_resp = await client.get(f"/runs/{run_id}/files")
    assert files_resp.status_code == 200
    files_body = files_resp.json()
    assert files_body["workspace_path"] == f"workspaces/{run_id}"
    assert any(f["path"] == "docs/prd.md" for f in files_body["files"])


async def test_analyze_and_create_accepts_uploaded_large_markdown_prompt(client):
    # Simulates uploading a comprehensive 50,000+ character markdown requirements file
    sections = [
        f"## Module {i}: Service\nDetailed spec for service {i} with endpoints & validation."
        for i in range(1, 1000)
    ]
    markdown_requirements = "# Comprehensive Project Specification\n\n" + "\n\n".join(sections)
    assert len(markdown_requirements) > 50_000

    # Analyze large markdown requirements
    r = await client.post(
        "/runs/analyze",
        json={
            "project_name": "enterprise-spec",
            "prompt": markdown_requirements,
            "mode": "build_new",
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert data["readiness_score"] >= 0

    # Create run with large markdown requirements
    created = await client.post(
        "/runs",
        json={
            "project_name": "enterprise-spec",
            "prompt": markdown_requirements,
            "mode": "build_new",
        },
    )
    assert created.status_code == 201
    run_id = created.json()["id"]

    # Verify run persisted prompt accurately
    run_resp = await client.get(f"/runs/{run_id}")
    assert run_resp.status_code == 200
    assert len(run_resp.json()["prompt"]) == len(markdown_requirements)
