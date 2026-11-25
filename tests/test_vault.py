"""Tests for the Universal Code & Asset Vault and zero-token injection."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from factory.db.models import VaultEntry
from factory.tools.vault import VaultTool, seed_builtin_vault_packs


@pytest.mark.asyncio
async def test_seed_builtin_vault_packs(db_session):
    seeded = await seed_builtin_vault_packs(db_session)
    assert seeded >= 3

    # Idempotent re-seed does not duplicate
    reseeded = await seed_builtin_vault_packs(db_session)
    assert reseeded == 0


@pytest.mark.asyncio
async def test_vault_tool_select_and_inject(db_session, tmp_path):
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    # 1. Select relevant entries for a web frontend prompt
    matched = await tool.select_relevant_entries("Build a personal notes web dashboard with vanilla javascript")
    slugs = [m.slug for m in matched]
    assert any(s in slugs for s in ("master-universal-design-system", "modern-css-design-system"))
    assert "vanilla-api-toast-suite" in slugs

    # 2. Inject into workspace
    ws_dir = tmp_path / "test_workspace"
    ws_dir.mkdir(parents=True)
    summary = tool.inject_entries_into_workspace(ws_dir, matched)

    assert summary.injected_count >= 3
    assert (ws_dir / "frontend" / "css" / "styles.css").is_file()
    assert (ws_dir / "frontend" / "js" / "api.js").is_file()
    assert (ws_dir / "frontend" / "js" / "toast.js").is_file()
    assert summary.tokens_saved_estimate > 500
    assert len(summary.prompt_contracts) >= 2

    # 3. Test glowing hamburger menu selection and injection
    nav_matched = await tool.select_relevant_entries("Create a PHP web portal with responsive hamburger menu and dark theme")
    nav_slugs = [m.slug for m in nav_matched]
    assert "glowing-hamburger-navbar" in nav_slugs

    nav_ws = tmp_path / "nav_workspace"
    nav_ws.mkdir(parents=True)
    nav_summary = tool.inject_entries_into_workspace(nav_ws, nav_matched)
    assert (nav_ws / "config" / "nav_config.php").is_file()
    assert (nav_ws / "partials" / "navbar.php").is_file()
    assert (nav_ws / "public" / "assets" / "css" / "glow-menu.css").is_file()
    assert (nav_ws / "public" / "assets" / "js" / "glow-menu.js").is_file()
    assert any("glowing hamburger" in c.lower() for c in nav_summary.prompt_contracts)


@pytest.mark.asyncio
async def test_vault_api_crud_flow(client: AsyncClient):
    # 1. List catalog
    res = await client.get("/vault")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 3

    # 2. Create custom vault asset
    new_payload = {
        "name": "Custom Auth Helper",
        "slug": "custom-auth-helper",
        "category": "auth_security",
        "language": "python",
        "tags": ["auth", "jwt", "tokens"],
        "description": "JWT authentication helper utilities",
        "interface_contract": "from app.auth import verify_token",
        "files": {
            "app/auth.py": "def verify_token(token: str): return True\n",
        },
        "is_active": True,
    }
    create_res = await client.post("/vault", json=new_payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["slug"] == "custom-auth-helper"
    assert created["file_count"] == 1

    # 3. Get single item details
    get_res = await client.get(f"/vault/{created['id']}")
    assert get_res.status_code == 200
    assert "app/auth.py" in get_res.json()["files"]

    # 4. Patch active status
    patch_res = await client.patch(f"/vault/{created['id']}", json={"is_active": False})
    assert patch_res.status_code == 200
    assert patch_res.json()["is_active"] is False

    # 5. Delete custom entry
    del_res = await client.delete(f"/vault/{created['id']}")
    assert del_res.status_code == 204

    # Verify deleted
    verify_res = await client.get(f"/vault/{created['id']}")
    assert verify_res.status_code == 404
