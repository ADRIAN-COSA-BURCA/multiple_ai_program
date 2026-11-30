from __future__ import annotations

from pathlib import Path


async def test_preview_status_available_and_unavailable(client, workspaces_dir: Path):
    # 1. Create a run with HTML
    resp = await client.post(
        "/runs", json={"project_name": "web-site", "prompt": "Create a portfolio"}
    )
    assert resp.status_code == 201
    run_id = resp.json()["id"]

    ws_dir = workspaces_dir / run_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    fe_dir = ws_dir / "frontend"
    fe_dir.mkdir(parents=True, exist_ok=True)
    (fe_dir / "index.html").write_text(
        "<!DOCTYPE html><html><body><h1>Portfolio</h1></body></html>"
    )
    (fe_dir / "styles.css").write_text("body { background: #000; }")

    # Check preview status
    status_resp = await client.get(f"/runs/{run_id}/preview-status")
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["available"] is True
    assert data["entry_path"] == "frontend/index.html"

    # 2. Check preview status on run without HTML
    resp2 = await client.post(
        "/runs", json={"project_name": "backend-api", "prompt": "Create an API"}
    )
    run_id2 = resp2.json()["id"]
    ws_dir2 = workspaces_dir / run_id2
    ws_dir2.mkdir(parents=True, exist_ok=True)
    (ws_dir2 / "main.py").write_text("print('hello')")

    status_resp2 = await client.get(f"/runs/{run_id2}/preview-status")
    assert status_resp2.status_code == 200
    assert status_resp2.json()["available"] is False
    assert status_resp2.json()["entry_path"] is None


async def test_preview_serves_html_and_assets(client, workspaces_dir: Path):
    resp = await client.post("/runs", json={"project_name": "preview-test", "prompt": "Test site"})
    run_id = resp.json()["id"]

    ws_dir = workspaces_dir / run_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    (ws_dir / "index.html").write_text(
        "<!DOCTYPE html><html><body><h1>Test Page</h1></body></html>"
    )
    (ws_dir / "app.js").write_text("console.log('preview loaded');")


    # Serve main entry (follows 307 redirect to /preview/index.html)
    entry_resp = await client.get(f"/runs/{run_id}/preview", follow_redirects=True)
    assert entry_resp.status_code == 200
    assert "text/html" in entry_resp.headers["content-type"]
    assert "Test Page" in entry_resp.text
    assert "Content-Security-Policy" in entry_resp.headers
    assert "nosniff" in entry_resp.headers.get("x-content-type-options", "")

    # Serve JS asset
    asset_resp = await client.get(f"/runs/{run_id}/preview/app.js")
    assert asset_resp.status_code == 200
    assert "javascript" in asset_resp.headers["content-type"]
    assert "preview loaded" in asset_resp.text


async def test_preview_security_and_missing_assets(client, workspaces_dir: Path):
    resp = await client.post("/runs", json={"project_name": "sec-test", "prompt": "Sec test"})
    run_id = resp.json()["id"]

    ws_dir = workspaces_dir / run_id
    ws_dir.mkdir(parents=True, exist_ok=True)
    (ws_dir / ".secret_env").write_text("SECRET=12345")

    # Path traversal and hidden files must return 404
    dot_resp = await client.get(f"/runs/{run_id}/preview/.secret_env")
    assert dot_resp.status_code == 404

    missing_resp = await client.get(f"/runs/{run_id}/preview/non_existent.css")
    assert missing_resp.status_code == 404


async def test_preview_prioritizes_work_over_source_for_refactored_sites(
    client, workspaces_dir: Path
):
    resp = await client.post(
        "/runs", json={"project_name": "refactored-site", "prompt": "Upgrade site"}
    )
    run_id = resp.json()["id"]

    ws_dir = workspaces_dir / run_id
    (ws_dir / "source").mkdir(parents=True, exist_ok=True)
    (ws_dir / "work").mkdir(parents=True, exist_ok=True)
    (ws_dir / "source" / "index.html").write_text("<h1>Old Source</h1>")
    (ws_dir / "work" / "index.html").write_text("<h1>New Refactored Work</h1>")
    (ws_dir / "source" / "app.js").write_text("console.log('old');")
    (ws_dir / "work" / "app.js").write_text("console.log('new');")

    status_resp = await client.get(f"/runs/{run_id}/preview-status")
    assert status_resp.status_code == 200
    assert status_resp.json()["entry_path"] == "work/index.html"

    html_resp = await client.get(f"/runs/{run_id}/preview", follow_redirects=True)
    assert html_resp.status_code == 200
    assert "New Refactored Work" in html_resp.text

    js_resp = await client.get(f"/runs/{run_id}/preview/app.js")
    assert js_resp.status_code == 200
    assert "console.log('new');" in js_resp.text
