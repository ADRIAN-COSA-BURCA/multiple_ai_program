"""Tests for Phase 1 Static Website Optimization Suite (fast-track, Vault selection, iterate pruning)."""

from __future__ import annotations

import pytest

from factory.agents.base import AgentContext
from factory.agents.frontend import FrontendAgent
from factory.llm.fake import FakeLLMClient
from factory.pipelines.build_new import BUILD_NEW_STEPS, STATIC_BUILD_STEPS
from factory.pipelines.iterate import _prune_vault_library_files
from factory.pipelines.runner import steps_for
from factory.tools.vault import (
    VaultTool,
    is_static_website_prompt,
    seed_builtin_vault_packs,
)


def test_is_static_website_prompt_detection():
    # Pure static websites -> True
    assert is_static_website_prompt(
        "Build a static company website for a dental clinic with About, Services, FAQ, and Contact pages"
    )
    assert is_static_website_prompt(
        "Create a responsive HTML5/CSS3 portfolio website with light/dark theme and gallery"
    )
    assert is_static_website_prompt(
        "Build a landing page for an artisan bakery with opening hours and menu"
    )
    # Prompt Analyst enriched prompt mentioning Docker Nginx static hosting + "No backend" + "No login" + "Static Web Application"
    assert is_static_website_prompt(
        "## Architecture Tier Static client-side architecture (no server runtime or backend required). "
        "## Tech Stack Backend: none Database: none. "
        "## Hosting Target Azure Static Web Application / Local folder. "
        "## Data & Auth Auth mode: No login (public site)."
    )

    # Full-stack, SPA, backend, auth, mobile -> False
    assert not is_static_website_prompt(
        "Build a full-stack SaaS web application with FastAPI, MySQL, and user login"
    )
    assert not is_static_website_prompt(
        "Create a Next.js e-commerce store with Stripe checkout"
    )
    assert not is_static_website_prompt(
        "Build a PHP Laravel portal with PostgreSQL database"
    )
    assert not is_static_website_prompt(
        "Build an Android Kotlin Compose mobile app"
    )


def test_steps_for_selects_static_fast_track_vs_full_pipeline():
    static_steps = steps_for(
        "build_new",
        prompt="Build a static restaurant website with menu, location hours, and contact page",
    )
    assert static_steps == STATIC_BUILD_STEPS
    assert len(static_steps) == 4

    full_steps = steps_for(
        "build_new",
        prompt="Build a FastAPI and React SaaS web application with authentication",
    )
    assert full_steps == BUILD_NEW_STEPS
    assert len(full_steps) == 8

    # Backwards-compatible default (no prompt) returns full pipeline
    assert steps_for("build_new") == BUILD_NEW_STEPS


@pytest.mark.asyncio
async def test_static_vault_selection_raises_cap_and_deduplicates_legacy_css(db_session):
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)

    matched = await tool.select_relevant_entries(
        "Build a static agency website with a hero, bento features, pricing table, FAQ accordion, "
        "about team page, contact hub page, legal privacy disclaimer page, and cookie consent banner"
    )
    slugs = [e.slug for e in matched]

    # Expanded cap (up to 14) lets all core static packs + requested pages load at 0 tokens
    assert len(slugs) > 6
    assert len(slugs) <= 14
    assert "master-universal-design-system" in slugs
    assert "modern-css-design-system" not in slugs  # deduplicated
    assert "ui-static-header-footer" in slugs
    assert "ui-theme-switcher" in slugs
    assert "page-contact-hub" in slugs
    assert "page-about-team" in slugs
    assert "page-legal-docs" in slugs


def test_frontend_agent_enforces_vault_first_composition_prompt():
    agent = FrontendAgent(FakeLLMClient())
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="dental-clinic",
        prompt="Build a static dental clinic website",
        task_title="Assemble static site",
        task_description="Compose HTML pages",
        prior_artifacts={"vault_manifest": "# Pre-Built Vault Assets\n- master.css\n"},
    )
    user_prompt = agent.build_user_prompt(ctx)
    assert "VAULT-FIRST COMPOSITION" in user_prompt
    assert "do NOT rewrite, duplicate, or re-emit" in agent.system_prompt
    assert 'type="module"' in agent.system_prompt
    assert "align-items: stretch" in agent.system_prompt


def test_theme_preset_overrides_legacy_purple_btn_primary_and_aligns_grids():
    from factory.tools.themes import ThemeConfig, render_theme_preset_css

    css, info = render_theme_preset_css(ThemeConfig(preset="warm-editorial"))
    assert info.id == "warm-editorial"
    assert ".btn-primary {" in css
    assert "background: var(--primary) !important;" in css
    assert "align-items: stretch;" in css
    assert "#7c3aed" not in css


@pytest.mark.asyncio
async def test_vault_manifest_exposes_required_html_hooks(db_session, tmp_path):
    await seed_builtin_vault_packs(db_session)
    tool = VaultTool(db_session)
    matched = await tool.select_relevant_entries(
        "Build a static restaurant website with bento hero, menu, opening hours, FAQ, contact hub, and cookie consent"
    )
    summary = tool.inject_entries_into_workspace(tmp_path, matched)
    assert "Required HTML Structure (copy exact classes & `data-*` attributes):" in summary.manifest_markdown
    assert "shf-header-inner" in summary.manifest_markdown
    assert "data-bh-span=" in summary.manifest_markdown
    assert "data-cc-accept" in summary.manifest_markdown
    assert "data-sm-item" in summary.manifest_markdown
    assert "data-lh-day=" in summary.manifest_markdown
    assert "pch-channel-body" in summary.manifest_markdown
    assert "NEVER `type='module'`" in summary.manifest_markdown


def test_frontend_agent_deduplicates_duplicate_file_paths():
    from factory.agents.backend import GeneratedFile
    from factory.agents.frontend import FrontendOutput
    from factory.llm.base import LLMUsage

    agent = FrontendAgent(FakeLLMClient())
    parsed = FrontendOutput(
        summary="Built static site",
        files=[
            GeneratedFile(path="frontend/index.html", content="<html>short</html>"),
            GeneratedFile(path="frontend/about.html", content="<html>about</html>"),
            GeneratedFile(path="frontend/index.html", content="<html>full complete homepage</html>"),
        ],
        run_instructions="Open frontend/index.html",
    )
    res = agent.to_result(parsed, LLMUsage())
    html_paths = [a.path for a in res.artifacts if a.path.endswith(".html")]
    assert html_paths == ["frontend/index.html", "frontend/about.html"]
    index_art = next(a for a in res.artifacts if a.path == "frontend/index.html")
    assert index_art.content == "<html>full complete homepage</html>"


def test_static_verifier_catches_vault_hook_and_file_protocol_bugs(tmp_path):
    from factory.tools.static_verifier import verify_static_site

    fe = tmp_path / "frontend"
    (fe / "assets/css").mkdir(parents=True)
    (fe / "assets/js").mkdir(parents=True)
    (fe / "assets/css/static-header-footer.css").write_text("", encoding="utf-8")
    (fe / "assets/js/cookie-consent.js").write_text("", encoding="utf-8")

    # Broken site with all common regressions
    (fe / "index.html").write_text(
        '<link rel="stylesheet" href="assets/css/static-header-footer.css">'
        '<div class="shf-inner"></div>'
        '<article class="bh-card" data-bh-span="col-2"></article>'
        '<div data-cc-root><button data-cc-accept>Accept</button></div>'
        '<div data-sm-root><div class="sm-card">Item</div></div>'
        '<div data-lh-root><li data-day="1">Mon</li></div>'
        '<script type="module" src="assets/js/cookie-consent.js"></script>',
        encoding="utf-8",
    )
    (fe / "about.html").write_text(
        '<main><button data-pat-filter="all">All</button></main>',
        encoding="utf-8",
    )

    bad = verify_static_site(tmp_path)
    assert not bad.passed
    joined = "\n".join(bad.issues)
    assert 'type="module"' in joined
    assert ".shf-header-inner" in joined
    assert 'data-bh-span="2x2"' in joined
    assert "data-cc-accept-all" in joined
    assert "data-sm-item" in joined
    assert "data-lh-day=" in joined
    assert "data-pat-root" in joined
    assert "missing a link back to 'index.html'" in joined

    # Clean site passes with 0 issues
    (fe / "index.html").write_text(
        '<!doctype html><html><head><link rel="stylesheet" href="assets/css/static-header-footer.css"></head><body>'
        '<header class="shf-header"><div class="shf-header-inner"></div></header>'
        '<article class="bh-card" data-bh-span="2x2"></article>'
        '<div data-cc-root><button data-cc-accept-all>Accept</button></div>'
        '<div data-sm-root><li data-sm-item data-sm-tags="vegan">Item</li></div>'
        '<div data-lh-root><li data-lh-day="1" data-lh-open="09:00" data-lh-close="18:00">Mon</li></div>'
        '<script src="assets/js/cookie-consent.js" defer></script></body></html>',
        encoding="utf-8",
    )
    (fe / "about.html").write_text(
        '<!doctype html><html><body><header><a href="index.html">Home</a></header>'
        '<main data-pat-root><a href="index.html">Back to Home</a><button data-pat-filter="all">All</button></main>'
        '</body></html>',
        encoding="utf-8",
    )

    good = verify_static_site(tmp_path)
    assert good.passed
    assert good.issues == []


def test_iterate_preconditions_respects_custom_target_dir(tmp_path):
    from types import SimpleNamespace

    from factory.pipelines.iterate import (
        IteratePreconditionError,
        check_iterate_preconditions,
    )

    custom_ws = tmp_path / "discover_romania"
    custom_ws.mkdir(parents=True)
    run = SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        mode="build_new",
        status="completed",
        target_dir="discover_romania",
    )
    target_dir, prefix = check_iterate_preconditions(run, tmp_path)
    assert target_dir == custom_ws.resolve()
    assert prefix == ""

    running_run = SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        mode="build_new",
        status="running",
        target_dir="discover_romania",
    )
    with pytest.raises(IteratePreconditionError):
        check_iterate_preconditions(running_run, tmp_path)
    target_dir2, prefix2 = check_iterate_preconditions(
        running_run, tmp_path, allow_running=True
    )
    assert target_dir2 == custom_ws.resolve()
    assert prefix2 == ""


@pytest.mark.asyncio
async def test_visual_rework_agent_processes_screenshots_and_patches_files():
    from factory.agents.backend import GeneratedFile
    from factory.agents.visual_rework import VisualReworkAgent, VisualReworkOutput
    from factory.llm.base import LLMClient, LLMImage, LLMMessage, LLMResponse, LLMUsage

    captured_messages: list[LLMMessage] = []

    class _MockVisionLLM(LLMClient):
        provider = "mock"
        model = "mock-vision"

        async def generate(self, messages, *, response_schema=None, temperature=0.2, max_tokens=None):
            captured_messages.extend(messages)
            return LLMResponse(
                content="{}",
                parsed=VisualReworkOutput(
                    diagnosis="cf-container max-width 44rem squeezed the 2-column grid",
                    summary="Widened contact container and fixed destination filter bindings.",
                    files=[
                        GeneratedFile(
                            path="frontend/assets/css/site-overrides.css",
                            content=".cf-container { max-width: 72rem; }\n",
                        )
                    ],
                ),
                usage=LLMUsage(prompt_tokens=120, completion_tokens=45),
                model=self.model,
                provider=self.provider,
            )

    agent = VisualReworkAgent(_MockVisionLLM())
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="discover-romania",
        prompt="Build static Romania site",
        task_title="Visual Rework",
        task_description="Fix contact form width",
        prior_artifacts={"vault_manifest": "# Vault"},
    )
    shot = LLMImage(
        data_base64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=",
        mime_type="image/png",
        filename="contact-bug.png",
    )
    res, diagnosis = await agent.rework(
        ctx,
        existing_files={"frontend/contact.html": "<main></main>"},
        instruction="Contact form is too narrow",
        screenshots=[shot],
    )
    assert "44rem" in diagnosis
    assert len(res.artifacts) == 1
    assert res.artifacts[0].path == "frontend/assets/css/site-overrides.css"
    assert len(captured_messages) == 2
    assert len(captured_messages[1].images) == 1
    assert captured_messages[1].images[0].filename == "contact-bug.png"


def test_iterate_prunes_untouched_vault_library_files_for_cheap_updates():
    workspace_files = {
        "frontend/index.html": "<html><body><h1>Old Title</h1></body></html>",
        "frontend/contact.html": "<html><body><p>Old Phone</p></body></html>",
        "frontend/assets/css/site-overrides.css": "body { padding: 0; }",
        "frontend/assets/css/master.css": "/* 15000 chars of master css */" * 200,
        "frontend/assets/css/static-header-footer.css": "/* 10000 chars */" * 200,
        "frontend/assets/js/cookie-consent.js": "/* 10000 chars */" * 200,
        "frontend/assets/images/icons.svg": "<svg></svg>",
    }

    # Copy-only edit -> prunes all untouched Vault CSS/JS/SVG libraries
    pruned = _prune_vault_library_files(
        workspace_files,
        "Update the phone number on the contact page and change the hero headline",
        focus_set=None,
    )
    assert "frontend/index.html" in pruned
    assert "frontend/contact.html" in pruned
    assert "frontend/assets/css/site-overrides.css" in pruned
    assert "frontend/assets/css/master.css" not in pruned
    assert "frontend/assets/css/static-header-footer.css" not in pruned
    assert "frontend/assets/js/cookie-consent.js" not in pruned
    assert "frontend/assets/images/icons.svg" not in pruned

    # Explicitly naming a Vault file keeps it in context
    pruned_named = _prune_vault_library_files(
        workspace_files,
        "Tweak the consent text inside cookie-consent.js",
        focus_set=None,
    )
    assert "frontend/assets/js/cookie-consent.js" in pruned_named
    assert "frontend/assets/css/master.css" not in pruned_named


def test_architect_renders_page_to_vault_composition_map():
    from factory.agents.architect import (
        ArchitectAgent,
        ArchitectureOutput,
        Component,
        PageVaultBinding,
    )
    from factory.llm.base import LLMUsage

    agent = ArchitectAgent(llm=None)  # type: ignore[arg-type]
    parsed = ArchitectureOutput(
        summary="Pure static 5-page Brasil showcase.",
        overview="Static HTML5/CSS3/Vanilla JS site.",
        tech_stack=["HTML5", "CSS3", "Vanilla JS"],
        page_vault_map=[
            PageVaultBinding(
                page="index.html",
                vault_packs=["ui-static-header-footer", "ui-bento-hero-pack", "ui-filterable-grid"],
                sections_and_hooks="Hero + Bento + Destinations filter (data-fg-root, data-fg-filter, data-fg-card)",
                back_to_home=False,
            ),
            PageVaultBinding(
                page="contact.html",
                vault_packs=["ui-static-header-footer", "page-contact-hub", "ui-validated-contact-form"],
                sections_and_hooks="Contact Hub (.pch-grid) + form (data-cf-form, data-cf-endpoint='')",
                back_to_home=True,
            ),
        ],
        components=[Component(name="assets/js/filterable-grid.js", responsibility="Filters destination cards.")],
        data_models=[],
        api_endpoints=[],
        key_decisions=["Relative links only (index.html, contact.html)."],
    )
    res = agent.to_result(parsed, LLMUsage())
    md = res.artifacts[0].content
    assert "## Page-to-Vault Composition Map" in md
    assert "`index.html`" in md
    assert "`ui-filterable-grid`" in md
    assert "`page-contact-hub`" in md
    assert "100% static client-side architecture" in md


def test_static_verifier_catches_root_relative_links_and_filterable_grid_hooks(tmp_path):
    from factory.tools.static_verifier import verify_static_site

    fe = tmp_path / "frontend"
    fe.mkdir(parents=True)
    (fe / "index.html").write_text(
        '<!doctype html><html><body>'
        '<a href="/about.html">About</a>'
        '<button data-fg-filter="nature">Nature</button>'
        '</body></html>',
        encoding="utf-8",
    )
    res = verify_static_site(tmp_path)
    assert not res.passed
    joined = "\n".join(res.issues)
    assert "root-relative leading-slash paths" in joined
    assert "data-fg-root" in joined


def test_static_verifier_catches_truncated_html_and_missing_planned_pages(tmp_path):
    from factory.tools.static_verifier import verify_static_site

    (tmp_path / "docs").mkdir(parents=True)
    (tmp_path / "docs" / "architecture.md").write_text(
        "# Architecture\n\n"
        "## Page-to-Vault Composition Map\n"
        "| Page | Vault Packs | Sections & Required Hooks | Back to Home |\n"
        "|---|---|---|---|\n"
        "| `index.html` | `ui-static-header-footer` | Hero | Home |\n"
        "| `about.html` | `page-about-team` | About | Yes |\n"
        "| `contact.html` | `page-contact-hub` | Contact | Yes |\n",
        encoding="utf-8",
    )
    fe = tmp_path / "frontend"
    fe.mkdir(parents=True)
    # Truncated mid-tag exactly like the discover_brasil regression
    (fe / "index.html").write_text(
        "<!DOCTYPE html><html><head><title>Test</title></head><body><header><div class=",
        encoding="utf-8",
    )
    res = verify_static_site(tmp_path)
    assert not res.passed
    joined = "\n".join(res.issues)
    assert "incomplete or truncated" in joined
    assert "frontend/about.html" in joined
    assert "frontend/contact.html" in joined

    # Also verify missing Vault stylesheet link (e.g. shf-header without static-header-footer.css)
    (fe / "assets" / "css").mkdir(parents=True, exist_ok=True)
    (fe / "assets" / "css" / "static-header-footer.css").write_text(".shf-header{}", encoding="utf-8")
    (fe / "index.html").write_text(
        '<!doctype html><html><head><title>Mar Azul</title></head><body>'
        '<header class="shf-header"><div class="shf-header-inner"></div></header>'
        '</body></html>',
        encoding="utf-8",
    )
    res2 = verify_static_site(tmp_path)
    assert not res2.passed
    assert "forgot to link 'assets/css/static-header-footer.css'" in "\n".join(res2.issues)


def test_vault_selector_prioritizes_page_blueprints_and_excludes_irrelevant_packs():
    from types import SimpleNamespace

    from factory.tools.vault import _score_entry, parse_entry_metadata

    brasil_prompt = (
        "build a vibrant pure static website promoting brasil (html5, css3, vanilla js; "
        "no backend, no database, no login). separate pages: index.html, about.html, "
        "contact.html, legal.html, 404.html. filterable destinations showcase, photo gallery "
        "lightbox, faq accordion, light/dark theme toggle, cookie consent banner, validated inquiry form."
    )
    prompt_stacks = {"web", "html5", "css3", "vanilla-js"}

    def _make_entry(slug: str, tags: list[str], slots: list[str] | None = None):
        return SimpleNamespace(
            slug=slug,
            name=slug,
            language="html",
            tags=tags,
            files={},
            interface_contract="",
            metadata_json={"tier": "static", "stack": ["html5", "css3", "vanilla-js"], "adaptable_slots": slots or []},
        )

    about_entry = _make_entry("page-about-team", ["about", "team", "story"])
    contact_entry = _make_entry("page-contact-hub", ["contact", "hub"])
    filter_entry = _make_entry("ui-filterable-grid", ["filter", "grid", "cards"])
    menu_entry = _make_entry("ui-service-menu-list", ["menu", "services", "restaurant"])
    compare_entry = _make_entry("ui-comparison-table", ["comparison", "table", "pricing"])

    about_score = _score_entry(about_entry, parse_entry_metadata(about_entry), brasil_prompt, prompt_stacks)
    contact_score = _score_entry(contact_entry, parse_entry_metadata(contact_entry), brasil_prompt, prompt_stacks)
    filter_score = _score_entry(filter_entry, parse_entry_metadata(filter_entry), brasil_prompt, prompt_stacks)
    menu_score = _score_entry(menu_entry, parse_entry_metadata(menu_entry), brasil_prompt, prompt_stacks)
    compare_score = _score_entry(compare_entry, parse_entry_metadata(compare_entry), brasil_prompt, prompt_stacks)

    assert about_score > menu_score + 20
    assert contact_score > menu_score + 20
    assert filter_score > compare_score + 20


@pytest.mark.asyncio
async def test_frontend_agent_chunks_multipage_static_site_into_focused_passes():
    from factory.agents.backend import GeneratedFile
    from factory.agents.frontend import FrontendAgent, FrontendOutput
    from factory.llm.base import LLMClient, LLMResponse, LLMUsage

    calls: list[str] = []

    class _ChunkedMockLLM(LLMClient):
        provider = "mock"
        model = "mock-4.1"

        async def generate(self, messages, *, response_schema=None, temperature=0.2, max_tokens=None):
            user_text = messages[-1].content
            calls.append(user_text)
            idx = len(calls)
            if idx == 1:
                files = [
                    GeneratedFile(
                        path="frontend/index.html",
                        content=(
                            '<!doctype html><html><body>'
                            '<header class="shf-header">CANONICAL-MAR-AZUL-HEADER</header>'
                            '<main>Home</main>'
                            '<footer class="shf-footer">CANONICAL-MAR-AZUL-FOOTER</footer>'
                            '</body></html>'
                        ),
                    ),
                    GeneratedFile(path="frontend/assets/css/site-overrides.css", content="body{}\n"),
                ]
            elif idx == 2:
                files = [
                    GeneratedFile(path="frontend/about.html", content="<html><body>About</body></html>"),
                    GeneratedFile(path="frontend/contact.html", content="<html><body>Contact</body></html>"),
                ]
            else:
                files = [
                    GeneratedFile(path="frontend/legal.html", content="<html><body>Legal</body></html>"),
                    GeneratedFile(path="frontend/404.html", content="<html><body>404</body></html>"),
                ]
            return LLMResponse(
                content="{}",
                parsed=FrontendOutput(
                    summary=f"Pass {idx} complete",
                    files=files,
                    run_instructions="Open frontend/index.html",
                ),
                usage=LLMUsage(prompt_tokens=100, completion_tokens=50),
                model=self.model,
                provider=self.provider,
            )

    arch_md = (
        "# Architecture\n\n"
        "## Page-to-Vault Composition Map\n"
        "| Page | Vault Packs | Sections & Required Hooks | Back to Home |\n"
        "|---|---|---|---|\n"
        "| `index.html` | `ui-static-header-footer` | Home | Home |\n"
        "| `about.html` | `page-about-team` | About | Yes |\n"
        "| `contact.html` | `page-contact-hub` | Contact | Yes |\n"
        "| `legal.html` | `page-legal-docs` | Legal | Yes |\n"
        "| `404.html` | `page-status-fallback` | 404 | Yes |\n"
    )
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="mar-azul-seafood",
        prompt="Build a pure static HTML5/CSS3/Vanilla JS website for Mar Azul seafood restaurant (no backend, no database).",
        task_title="Implement the frontend",
        prior_artifacts={"architecture": arch_md, "vault_manifest": "# Vault"},
    )
    res = await FrontendAgent(_ChunkedMockLLM()).run(ctx)

    # 5 pages split into 3 passes: [index], [about, contact], [legal, 404]
    assert len(calls) == 3
    assert "PASS 1 OF 3" in calls[0]
    assert "PASS 2 OF 3" in calls[1]
    assert "CANONICAL-MAR-AZUL-HEADER" in calls[1]
    assert "CANONICAL-MAR-AZUL-FOOTER" in calls[1]
    assert "PASS 3 OF 3" in calls[2]
    assert res.usage.prompt_tokens == 300
    assert res.usage.completion_tokens == 150
    emitted = {a.path for a in res.artifacts}
    assert {
        "frontend/index.html",
        "frontend/assets/css/site-overrides.css",
        "frontend/about.html",
        "frontend/contact.html",
        "frontend/legal.html",
        "frontend/404.html",
    } <= emitted


def test_chained_negation_static_detection_and_whitespace_tolerant_patch():
    from factory.agents.backend import FilePatch, SearchReplaceEdit, apply_file_patches

    # Chained negation ("No backend, database, or login") must still trigger Static Fast-Track
    assert is_static_website_prompt(
        "Build a static website for Mar Azul seafood restaurant. "
        "No backend, database, or login functionality is present."
    )

    # Patch with 1-space indentation mismatch should match cleanly via fallback
    existing = {
        "frontend/legal.html": (
            '  <link rel="stylesheet" href="assets/css/theme-switcher.css">\n'
            '  <link rel="stylesheet" href="assets/css/theme-preset.css">\n'
        )
    }
    patched = apply_file_patches(
        existing,
        [
            FilePatch(
                path="frontend/legal.html",
                edits=[
                    SearchReplaceEdit(
                        old_text=(
                            ' <link rel="stylesheet" href="assets/css/theme-switcher.css">\n'
                            ' <link rel="stylesheet" href="assets/css/theme-preset.css">'
                        ),
                        new_text=(
                            '  <link rel="stylesheet" href="assets/css/theme-switcher.css">\n'
                            '  <link rel="stylesheet" href="assets/css/theme-preset.css">\n'
                            '  <link rel="stylesheet" href="assets/css/static-header-footer.css">'
                        ),
                    )
                ],
            )
        ],
    )
    assert "static-header-footer.css" in patched[0].content


def test_auto_heal_static_site_fixes_missing_links_broken_scripts_and_theme_slot(tmp_path):
    from factory.tools.static_verifier import auto_heal_static_site, verify_static_site

    fe = tmp_path / "frontend"
    (fe / "assets" / "css").mkdir(parents=True)
    (fe / "assets" / "js").mkdir(parents=True)
    (fe / "assets" / "css" / "static-header-footer.css").write_text(".shf-header{}", encoding="utf-8")
    (fe / "assets" / "js" / "static-header-footer.js").write_text("// ok", encoding="utf-8")
    (fe / "assets" / "css" / "theme-switcher.css").write_text(".ts-switcher{}", encoding="utf-8")
    (fe / "assets" / "js" / "theme-switcher.js").write_text("// ok", encoding="utf-8")

    (fe / "index.html").write_text(
        '<!doctype html><html><head><title>Mar Azul</title></head><body>'
        '<header class="shf-header"><div class="shf-header-inner">'
        '<a href="/">Home</a><a href="/about.html">About</a>'
        '<div class="shf-theme-slot" data-theme-switcher-slot></div>'
        '</div></header>'
        '<div class="ts-switcher" data-theme-switcher><button>Dark</button></div>'
        '<script src="assets/js/bento-hero-pack.js" defer></script>'
        '</body></html>',
        encoding="utf-8",
    )

    healed = auto_heal_static_site(tmp_path)
    assert healed == ["frontend/index.html"]
    res = verify_static_site(tmp_path)
    assert res.passed, res.report_text
    fixed_html = (fe / "index.html").read_text(encoding="utf-8")
    assert 'href="assets/css/static-header-footer.css"' in fixed_html
    assert 'src="assets/js/static-header-footer.js"' in fixed_html
    assert "bento-hero-pack.js" not in fixed_html
    assert 'href="index.html"' in fixed_html
    assert 'href="about.html"' in fixed_html


def test_photo_localizer_organizes_per_page_folders_ids_guide_and_fixes_instagram_svg(tmp_path):
    from factory.tools.photo_manager import localize_static_site_photos
    from factory.tools.static_verifier import auto_heal_static_site

    fe = tmp_path / "frontend"
    fe.mkdir(parents=True)
    (fe / "index.html").write_text(
        '<!doctype html><html><body>'
        '<img class="lc-img" src="https://example.invalid/tapas.jpg" alt="Fresh Spanish Tapas">'
        '<a href="https://instagram.com/casasolera" class="shf-social-btn" aria-label="Instagram">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">'
        '<rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="5"/></svg>'
        '</a>'
        '</body></html>',
        encoding="utf-8",
    )
    (fe / "about.html").write_text(
        '<!doctype html><html><body>'
        '<img class="pat-photo" data-photo-id="about-chef-sofia" src="https://example.invalid/chef.jpg" alt="Chef Sofia">'
        '</body></html>',
        encoding="utf-8",
    )

    auto_heal_static_site(tmp_path)
    idx_after_heal = (fe / "index.html").read_text(encoding="utf-8")
    assert 'fill="none" stroke="currentColor"' in idx_after_heal

    photo_res = localize_static_site_photos(tmp_path, download_external=False)
    assert len(photo_res.records) == 2
    assert (fe / "assets" / "photos" / "index_photos" / "index-gallery-01.svg").is_file()
    assert (fe / "assets" / "photos" / "about_photos" / "about-chef-sofia.svg").is_file()
    guide_path = fe / "assets" / "photos" / "PHOTO_GUIDE.md"
    assert guide_path.is_file()
    guide_text = guide_path.read_text(encoding="utf-8")
    assert "`index-gallery-01`" in guide_text
    assert "`about-chef-sofia`" in guide_text

    idx_html = (fe / "index.html").read_text(encoding="utf-8")
    assert 'data-photo-id="index-gallery-01"' in idx_html
    assert 'src="assets/photos/index_photos/index-gallery-01.svg"' in idx_html
    about_html = (fe / "about.html").read_text(encoding="utf-8")
    assert 'src="assets/photos/about_photos/about-chef-sofia.svg"' in about_html
