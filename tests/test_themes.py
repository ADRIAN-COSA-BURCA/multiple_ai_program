"""Tests for the Zero-Token Theme & Style Preset Engine and API."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from factory.tools.themes import (
    THEME_CSS_REL_PATH,
    ThemeConfig,
    infer_theme_preset_from_prompt,
    inject_theme_preset,
    list_theme_presets,
    load_run_theme_config,
    save_run_theme_config,
)


def test_list_theme_presets_has_8_distinct_wcag_presets():
    presets = list_theme_presets()
    assert len(presets) == 8
    ids = {p.id for p in presets}
    assert {
        "nebula-glass",
        "arctic-saas",
        "warm-editorial",
        "emerald-studio",
        "sunset-coral",
        "ocean-enterprise",
        "cyber-neon",
        "minimal-mono",
    } == ids
    for p in presets:
        assert len(p.swatches) == 5
        assert p.default_mode in ("dark", "light")


def test_infer_theme_preset_from_prompt():
    assert infer_theme_preset_from_prompt("Build a cozy artisanal bakery and coffee shop website") == "warm-editorial"
    assert infer_theme_preset_from_prompt("Build a healthcare patient portal for a clinic") == "ocean-enterprise"
    assert infer_theme_preset_from_prompt("Build a minimalist architecture portfolio") == "minimal-mono"
    assert infer_theme_preset_from_prompt("Build a gaming esports tournament site with cyber neon style") == "cyber-neon"
    assert infer_theme_preset_from_prompt("Build a sustainability fintech dashboard") == "emerald-studio"


def test_inject_theme_preset_generates_css_and_syncs_theme_switcher(tmp_path):
    """Injecting a light preset writes theme-preset.css and syncs Batch 1 theme-init.js DEFAULT_THEME."""
    # Pre-create Batch 1 theme-init.js & theme-switcher.js
    js_dir = tmp_path / "frontend" / "assets" / "js"
    js_dir.mkdir(parents=True)
    (js_dir / "theme-init.js").write_text("var DEFAULT_THEME = 'system';\n", encoding="utf-8")
    (js_dir / "theme-switcher.js").write_text("const CONFIG = { defaultTheme: 'system' };\n", encoding="utf-8")

    cfg = ThemeConfig(
        preset="warm-editorial",
        surface_style="bordered",
        corner_style="sharp",
        primary_color="#9a3412",
        accent_color="#0f766e",
    )
    save_run_theme_config(tmp_path, cfg)
    reloaded = load_run_theme_config(tmp_path)
    assert reloaded == cfg

    css_path, info, manifest = inject_theme_preset(tmp_path, cfg)
    assert css_path == tmp_path / THEME_CSS_REL_PATH
    assert css_path.is_file()
    assert info.id == "warm-editorial"

    css = css_path.read_text(encoding="utf-8")
    assert "color-scheme: light;" in css
    assert "--primary: #9a3412;" in css
    assert "--accent: #0f766e;" in css
    assert "--radius-lg: 8px;" in css
    assert "Surface Style: Crisp Bordered" in css

    # Verify Batch 1 theme-switcher scripts synced to 'light'
    assert "var DEFAULT_THEME = 'light';" in (js_dir / "theme-init.js").read_text(encoding="utf-8")
    assert "defaultTheme: 'light'" in (js_dir / "theme-switcher.js").read_text(encoding="utf-8")
    assert "assets/css/theme-preset.css" in manifest


@pytest.mark.asyncio
async def test_vault_themes_api_and_run_creation_with_theme_config(client: AsyncClient):
    res = await client.get("/vault/themes")
    assert res.status_code == 200
    themes = res.json()
    assert len(themes) == 8
    assert any(t["id"] == "warm-editorial" for t in themes)

    run_res = await client.post(
        "/runs",
        json={
            "project_name": "bistro-site",
            "prompt": "Build an artisanal bistro landing page",
            "mode": "build_new",
            "theme_config": {
                "preset": "warm-editorial",
                "surface_style": "bordered",
                "corner_style": "balanced",
                "primary_color": "#b45309",
            },
        },
    )
    assert run_res.status_code == 201
