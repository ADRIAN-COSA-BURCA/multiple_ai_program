"""Tests for Vault v2: YAML frontmatter parser, stack-aware scored selection, and vault_manifest handoff."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from factory.agents.architect import ArchitectAgent
from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext
from factory.agents.frontend import FrontendAgent
from factory.llm.fake import FakeLLMClient
from factory.tools.vault import VaultTool, infer_prompt_stacks, seed_builtin_vault_packs
from factory.tools.vault_parser import parse_blueprint_markdown

_SAMPLE_BLUEPRINT_MD = """---
id: ui-pricing-table-01
name: Responsive Pricing Table
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg-surface, --accent-glow, --text-primary]
adaptable_slots: [currency_symbol, billing_toggle_discount, plan_array]
tags: [pricing, plans, billing, saas, cards]
---

# Responsive Pricing Table

A zero-dependency responsive pricing table with monthly/annual billing toggle.

## Styles (`frontend/assets/css/pricing.css`)
```css
.pricing-grid { display: grid; gap: 1.5rem; }
```

## Controller (`frontend/assets/js/pricing.js`)
```js
export function initPricing(plans) { return plans.length; }
```
"""


def test_parse_blueprint_markdown_extracts_frontmatter_and_files():
    """YAML frontmatter + fenced code blocks are parsed into VaultEntryCreate with slot contract."""
    entry = parse_blueprint_markdown(_SAMPLE_BLUEPRINT_MD)
    assert entry.slug == "ui-pricing-table-01"
    assert entry.name == "Responsive Pricing Table"
    assert entry.category == "frontend_ui"
    assert entry.metadata.tier == "static"
    assert entry.metadata.stack == ["html5", "css3", "vanilla-js"]
    assert entry.metadata.dependencies == []
    assert entry.metadata.tokens_used == ["--bg-surface", "--accent-glow", "--text-primary"]
    assert entry.metadata.adaptable_slots == [
        "currency_symbol",
        "billing_toggle_discount",
        "plan_array",
    ]
    assert "frontend/assets/css/pricing.css" in entry.files
    assert "frontend/assets/js/pricing.js" in entry.files
    assert "currency_symbol" in entry.interface_contract
    assert "--accent-glow" in entry.interface_contract


@pytest.mark.asyncio
async def test_stack_aware_selection_prevents_cross_stack_pollution(db_session):
    """PHP navbar must NOT be injected into a Python FastAPI app even if 'menu' is mentioned."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    # Python FastAPI restaurant menu app -> should get FastAPI repo + Master CSS, NOT PHP navbar!
    py_matched = await tool.select_relevant_entries(
        "Build a Python FastAPI restaurant menu web app with SQLite"
    )
    py_slugs = [e.slug for e in py_matched]
    assert "fastapi-async-base-repository" in py_slugs
    assert "master-universal-design-system" in py_slugs
    assert "glowing-hamburger-navbar" not in py_slugs

    # PHP portal with hamburger menu -> should get PHP navbar, NOT FastAPI repository!
    php_matched = await tool.select_relevant_entries(
        "Build a PHP web portal with a glowing hamburger menu"
    )
    php_slugs = [e.slug for e in php_matched]
    assert "glowing-hamburger-navbar" in php_slugs
    assert "fastapi-async-base-repository" not in php_slugs

    # React / Next.js app -> should NOT inject vanilla-api-toast-suite (excluded for react)
    react_matched = await tool.select_relevant_entries(
        "Build a Next.js React dashboard UI"
    )
    react_slugs = [e.slug for e in react_matched]
    assert "vanilla-api-toast-suite" not in react_slugs


@pytest.mark.asyncio
async def test_vault_manifest_markdown_and_agent_handoff(db_session, tmp_path):
    """Injection produces docs/vault_manifest.md with slots/tokens, and Builder Agents include it."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    matched = await tool.select_relevant_entries("Build a Python FastAPI web dashboard with vanilla JS")
    summary = tool.inject_entries_into_workspace(tmp_path, matched)

    assert summary.manifest_markdown
    assert "# Pre-Built Vault Assets & Adaptable Slots" in summary.manifest_markdown
    assert "Adaptable Slots" in summary.manifest_markdown
    assert "Tokens Used" in summary.manifest_markdown

    ctx = AgentContext(
        run_id="run-v2",
        task_id="task-v2",
        task_title="Build app",
        project_name="Demo",
        prompt="Build a web dashboard",
        prior_artifacts={"vault_manifest": summary.manifest_markdown},
    )
    llm = FakeLLMClient()
    for agent_cls in (ArchitectAgent, BackendAgent, FrontendAgent):
        prompt = agent_cls(llm).build_user_prompt(ctx)
        assert "Pre-Built Vault Assets & Adaptable Slots" in prompt
        assert "master-universal-design-system" in prompt


@pytest.mark.asyncio
async def test_vault_api_ingest_blueprint_endpoint(client: AsyncClient):
    """POST /vault/ingest-blueprint parses YAML frontmatter and persists metadata + files."""
    res = await client.post(
        "/vault/ingest-blueprint",
        json={"markdown": _SAMPLE_BLUEPRINT_MD, "overwrite": True},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["slug"] == "ui-pricing-table-01"
    assert data["metadata"]["tier"] == "static"
    assert "currency_symbol" in data["metadata"]["adaptable_slots"]
    assert "frontend/assets/css/pricing.css" in data["files"]

    # Clean up custom entry
    del_res = await client.delete(f"/vault/{data['id']}")
    assert del_res.status_code == 204


@pytest.mark.asyncio
async def test_batch1_static_blueprints_seeded_and_selectable(db_session, tmp_path):
    """All 5 Batch 1 static blueprints auto-load from blueprints/*.md, seed into DB, and inject cleanly."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    active = {e.slug: e for e in await tool.list_active_entries()}
    expected_batch1 = {
        "ui-theme-switcher",
        "ui-modal-drawer",
        "ui-bento-hero-pack",
        "ui-pricing-toggle",
        "ui-filterable-grid",
    }
    assert expected_batch1.issubset(active.keys())

    # Verify targeted selection for a SaaS landing page with pricing, bento hero, dark/light theme & modal
    matched = await tool.select_relevant_entries(
        "Build a static SaaS landing page with a split hero, bento grid, pricing table toggle, dark/light theme switcher, modal drawer, and filterable catalog",
        max_packs=10,
    )
    slugs = {e.slug for e in matched}
    assert expected_batch1.issubset(slugs)

    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert (tmp_path / "frontend/assets/css/theme-switcher.css").is_file()
    assert (tmp_path / "frontend/assets/js/theme-init.js").is_file()
    assert (tmp_path / "frontend/assets/js/modal-drawer.js").is_file()
    assert (tmp_path / "frontend/assets/css/bento-hero-pack.css").is_file()
    assert (tmp_path / "frontend/assets/js/pricing-toggle.js").is_file()
    assert (tmp_path / "frontend/assets/js/filterable-grid.js").is_file()
    assert "ui-theme-switcher" in summary.manifest_markdown
    assert "ui-pricing-toggle" in summary.manifest_markdown


@pytest.mark.asyncio
async def test_batch2_static_blueprints_seeded_and_selectable(db_session, tmp_path):
    """All 5 Batch 2 static blueprints auto-load, seed into DB, and inject cleanly."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    active = {e.slug: e for e in await tool.list_active_entries()}
    expected_batch2 = {
        "ui-faq-accordion",
        "ui-aria-tabs",
        "ui-validated-contact-form",
        "ui-lightbox-carousel",
        "ui-logo-marquee",
    }
    assert expected_batch2.issubset(active.keys())

    matched = await tool.select_relevant_entries(
        "Build a static marketing website with an FAQ accordion, accessible tabs, validated contact form, image lightbox carousel, and testimonials logo marquee",
        max_packs=12,
    )
    slugs = {e.slug for e in matched}
    assert expected_batch2.issubset(slugs)

    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert (tmp_path / "frontend/assets/js/faq-accordion.js").is_file()
    assert (tmp_path / "frontend/assets/js/aria-tabs.js").is_file()
    assert (tmp_path / "frontend/assets/js/validated-contact-form.js").is_file()
    assert (tmp_path / "frontend/assets/js/lightbox-carousel.js").is_file()
    assert (tmp_path / "frontend/assets/js/logo-marquee.js").is_file()
    assert "ui-faq-accordion" in summary.manifest_markdown
    assert "ui-validated-contact-form" in summary.manifest_markdown


@pytest.mark.asyncio
async def test_batch3_static_blueprints_seeded_and_selectable(db_session, tmp_path):
    """All 5 Batch 3 static blueprints auto-load, seed into DB, and inject cleanly."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    active = {e.slug: e for e in await tool.list_active_entries()}
    expected_batch3 = {
        "ui-static-header-footer",
        "ui-timeline-process",
        "ui-stats-counter",
        "ui-scroll-utilities",
        "ui-cookie-consent",
    }
    assert expected_batch3.issubset(active.keys())

    matched = await tool.select_relevant_entries(
        "Build a static company website with a sticky header and footer shell, how-it-works process timeline, animated KPI stats counter, reading scroll progress bar, and GDPR cookie consent banner",
        max_packs=14,
    )
    slugs = {e.slug for e in matched}
    assert expected_batch3.issubset(slugs)

    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert (tmp_path / "frontend/assets/js/static-header-footer.js").is_file()
    assert (tmp_path / "frontend/partials/static-header.html").is_file()
    assert (tmp_path / "frontend/partials/static-footer.html").is_file()
    assert (tmp_path / "frontend/assets/js/timeline-process.js").is_file()
    assert (tmp_path / "frontend/assets/js/stats-counter.js").is_file()
    assert (tmp_path / "frontend/assets/js/scroll-utilities.js").is_file()
    assert (tmp_path / "frontend/assets/js/cookie-consent.js").is_file()
    assert "ui-static-header-footer" in summary.manifest_markdown
    assert "ui-cookie-consent" in summary.manifest_markdown


@pytest.mark.asyncio
async def test_batch4_static_blueprints_seeded_and_selectable(db_session, tmp_path):
    """All 5 Batch 4 static blueprints auto-load, seed into DB, and inject cleanly."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    active = {e.slug: e for e in await tool.list_active_entries()}
    expected_batch4 = {
        "ui-article-toc",
        "ui-comparison-table",
        "ui-countdown-waitlist",
        "ui-location-hours",
        "ui-service-menu-list",
    }
    assert expected_batch4.issubset(active.keys())

    matched = await tool.select_relevant_entries(
        "Build a static local restaurant and blog website with a long-form article reader with table of contents, sticky feature comparison matrix, launch countdown waitlist announcement bar, live business opening hours and map location card, and editorial service menu directory",
        max_packs=16,
    )
    slugs = {e.slug for e in matched}
    assert expected_batch4.issubset(slugs)

    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert (tmp_path / "frontend/assets/js/article-toc.js").is_file()
    assert (tmp_path / "frontend/assets/js/comparison-table.js").is_file()
    assert (tmp_path / "frontend/assets/js/countdown-waitlist.js").is_file()
    assert (tmp_path / "frontend/partials/announcement-bar.html").is_file()
    assert (tmp_path / "frontend/assets/js/location-hours.js").is_file()
    assert (tmp_path / "frontend/assets/js/service-menu-list.js").is_file()
    assert "ui-article-toc" in summary.manifest_markdown
    assert "ui-service-menu-list" in summary.manifest_markdown


@pytest.mark.asyncio
async def test_batch5_core_pages_blueprints_seeded_and_selectable(db_session, tmp_path):
    """All 5 Batch 5 core page blueprints auto-load, seed into DB, and inject cleanly."""
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    active = {e.slug: e for e in await tool.list_active_entries()}
    expected_batch5 = {
        "page-contact-hub",
        "page-about-team",
        "page-legal-docs",
        "page-article-detail",
        "page-status-fallback",
    }
    assert expected_batch5.issubset(active.keys())

    matched = await tool.select_relevant_entries(
        "Build a static company website with a dedicated contact hub page, an about and team page with department filter, legal compliance privacy policy terms and disclaimer page, blog article detail page, and 404 maintenance fallback page",
        max_packs=18,
    )
    slugs = {e.slug for e in matched}
    assert expected_batch5.issubset(slugs)

    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert (tmp_path / "frontend/pages/contact.html").is_file()
    assert (tmp_path / "frontend/pages/about.html").is_file()
    assert (tmp_path / "frontend/pages/legal-docs.html").is_file()
    assert (tmp_path / "frontend/pages/article.html").is_file()
    assert (tmp_path / "frontend/pages/status-fallback.html").is_file()
    assert (tmp_path / "frontend/assets/js/page-contact-hub.js").is_file()
    assert (tmp_path / "frontend/assets/js/page-legal-docs.js").is_file()
    assert "page-contact-hub" in summary.manifest_markdown
    assert "page-legal-docs" in summary.manifest_markdown
