"""Tests for the 3-Tier Visual Media & Asset System (Vault SVGs, Frontend Rules, On-Demand Imagen)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from factory.agents.base import AgentContext
from factory.agents.frontend import FrontendAgent
from factory.llm.fake import FakeLLMClient
from factory.tools.media import MediaAssetTool, detect_media_requests
from factory.tools.vault import VaultTool, seed_builtin_vault_packs


@pytest.mark.asyncio
async def test_tier1_vault_svg_media_pack_injection(db_session, tmp_path):
    """Tier 1: Universal SVG media pack is seeded, matched on web prompts, and injected at 0 tokens."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    matched = await tool.select_relevant_entries("Build a responsive coffee shop landing page")
    slugs = [m.slug for m in matched]
    assert "universal-svg-media-pack" in slugs

    ws_dir = tmp_path / "tier1_ws"
    ws_dir.mkdir(parents=True)
    summary = tool.inject_entries_into_workspace(ws_dir, matched)

    assert (ws_dir / "frontend" / "assets" / "images" / "icons.svg").is_file()
    assert (ws_dir / "frontend" / "assets" / "images" / "hero-mesh.svg").is_file()
    assert (ws_dir / "frontend" / "assets" / "images" / "placeholder-card.svg").is_file()
    assert (ws_dir / "frontend" / "assets" / "js" / "media-helpers.js").is_file()
    assert any("Vector Media Pack" in c for c in summary.prompt_contracts)


def test_tier2_frontend_agent_media_rules_and_manifest_injection():
    """Tier 2: FrontendAgent includes 3-tier media rules and injects media_manifest into user prompt."""
    agent = FrontendAgent(FakeLLMClient())
    ctx = AgentContext(
        run_id="run-media-test",
        task_id="task-media-test",
        task_title="Implement the frontend",
        project_name="ArtisanBakery",
        prompt="Build a bakery website and generate a custom hero image",
        prior_artifacts={
            "media_manifest": "# Generated Media Assets\n- **hero**: `assets/images/generated_hero.png`",
        },
    )

    sys_prompt = agent.get_system_prompt(ctx)
    assert "3-TIER VISUAL MEDIA & ASSET RULES" in sys_prompt
    assert "assets/images/icons.svg" in sys_prompt
    assert "images.unsplash.com" in sys_prompt
    assert "Generated Media Assets" in sys_prompt

    user_prompt = agent.build_user_prompt(ctx)
    assert "Generated Media Assets" in user_prompt
    assert "assets/images/generated_hero.png" in user_prompt


def test_tier3_detect_media_requests_is_strictly_on_demand():
    """Tier 3: Normal API/dashboard prompts return 0 requests; explicit generation prompts trigger."""
    # Normal builds must NOT trigger Tier 3 (0ms, $0)
    assert detect_media_requests("Build a FastAPI REST API for inventory tracking") == []
    assert detect_media_requests("Create a responsive photo gallery web dashboard") == []

    # Explicit AI generation prompts trigger cleanly
    reqs = detect_media_requests(
        "Build a specialty coffee website and generate a custom brand logo and a hero banner image",
        max_images=3,
    )
    slots = [r.slot for r in reqs]
    assert "logo" in slots
    assert "hero" in slots
    assert len(reqs) <= 3


@pytest.mark.asyncio
async def test_tier3_media_asset_tool_offline_svg_fallback(tmp_path):
    """Tier 3: Offline / fake-provider mode gracefully generates valid local SVG files and manifest."""
    reqs = detect_media_requests("Create a fitness website and generate a custom logo and hero image")
    tool = MediaAssetTool(api_key=None, enable_remote=False)

    summary = await tool.generate_assets(tmp_path, reqs)
    assert summary.triggered is True
    assert len(summary.assets) == len(reqs)
    assert "# Generated Media Assets (Tier 3)" in summary.manifest_markdown

    for asset in summary.assets:
        disk_file = tmp_path / asset.rel_path
        assert disk_file.is_file()
        assert asset.provider == "svg-fallback"
        content = disk_file.read_text(encoding="utf-8")
        assert "<svg" in content


@pytest.mark.asyncio
async def test_tier3_media_asset_tool_remote_imagen_bytes(tmp_path):
    """Tier 3: When Imagen returns PNG bytes, writes exact PNG files and records provider."""
    fake_png = b"\x89PNG\r\n\x1a\nfake-imagen-payload"

    class _FakeModels:
        async def generate_images(self, **kwargs):
            return SimpleNamespace(
                generated_images=[
                    SimpleNamespace(image=SimpleNamespace(image_bytes=fake_png))
                ]
            )

    fake_client = SimpleNamespace(aio=SimpleNamespace(models=_FakeModels()))
    reqs = detect_media_requests("Build a travel site and generate an AI hero image", max_images=1)

    tool = MediaAssetTool(
        api_key="test-key",
        model="imagen-3.0-generate-002",
        enable_remote=True,
        genai_client=fake_client,
    )
    summary = await tool.generate_assets(tmp_path, reqs)

    assert summary.triggered is True
    assert len(summary.assets) == 1
    asset = summary.assets[0]
    assert asset.rel_path.endswith(".png")
    assert asset.provider == "imagen:imagen-3.0-generate-002"
    assert (tmp_path / asset.rel_path).read_bytes() == fake_png
