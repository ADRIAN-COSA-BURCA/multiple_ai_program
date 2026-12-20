"""Unit and integration tests for Project Studio (S3a + S3b)."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from factory.schemas.studio import (
    FieldValue,
    NewsletterConfig,
    PagePlanItem,
    auto_val,
    locked_val,
)
from factory.studio import (
    build_default_config,
    compile_studio_config_to_brief,
    compute_studio_readiness,
    detect_domain_from_prompt,
    filter_studio_questions,
    load_registry,
    load_run_studio_config,
    normalize_partial_config,
    resolve_studio_config,
    save_run_studio_config,
    select_vault_slugs_from_config,
)


def _page(cfg, pid: str) -> PagePlanItem:
    return next(p for p in cfg.pages.items if p.id == pid)


class TestFieldValueInvariants:
    def test_locked_requires_user_source(self) -> None:
        fv = FieldValue.model_validate(locked_val("hello"))
        assert fv.mode == "locked"
        assert fv.source == "user"

        with pytest.raises(ValidationError):
            FieldValue(mode="locked", value="hello", source="default")

        with pytest.raises(ValidationError):
            FieldValue(mode="locked", value="hello", source="ai")

    def test_auto_forbids_user_source(self) -> None:
        fv = FieldValue.model_validate(auto_val("hello", "ai"))
        assert fv.mode == "auto"
        assert fv.source == "ai"

        with pytest.raises(ValidationError):
            FieldValue(mode="auto", value="hello", source="user")


class TestDomainDetectionAndDefaults:
    def test_detect_domain_keywords(self) -> None:
        assert detect_domain_from_prompt("Build a Spanish tapas restaurant and paella bar")[0] == "restaurant"
        assert detect_domain_from_prompt("A travel and tourism destination guide promoting Romania castles")[0] == "travel"
        assert detect_domain_from_prompt("Modern yoga and pilates fitness studio with trainers")[0] == "fitness"
        assert detect_domain_from_prompt("B2B SaaS analytics platform with pricing tiers and API docs")[0] == "saas"
        assert detect_domain_from_prompt("Creative agency portfolio showcasing branding case studies")[0] == "portfolio"
        assert detect_domain_from_prompt("Local dental clinic with appointment booking and specialists")[0] == "local_service"
        assert detect_domain_from_prompt("Online boutique store and ecommerce product catalog")[0] == "ecommerce"
        assert detect_domain_from_prompt("Annual tech conference festival with keynote speakers and tickets")[0] == "event"
        assert detect_domain_from_prompt("Online academy bootcamp course curriculum with lessons")[0] == "education"
        assert detect_domain_from_prompt("Personal website for a ceramicist")[0] == "custom"

    def test_normalize_partial_config_from_empty_dict(self) -> None:
        cfg = normalize_partial_config({}, prompt="Spanish tapas restaurant with paella")
        assert cfg.domain.selection.id.value == "restaurant"
        assert cfg.domain.selection.id.mode == "auto"
        assert _page(cfg, "home").enabled.value is True
        assert _page(cfg, "offerings").enabled.value is True
        assert _page(cfg, "offerings").slug == "menu"

    def test_registry_loads_all_ten_fullstack_ready_domains(self) -> None:
        reg = load_registry()
        expected = {
            "restaurant",
            "travel",
            "fitness",
            "saas",
            "portfolio",
            "local_service",
            "ecommerce",
            "event",
            "education",
            "custom",
        }
        assert set(reg["domains"].keys()) == expected
        assert len(reg["section_catalog"]) == 17
        for dom_id, dom in reg["domains"].items():
            fs = dom.get("fullstack_upgrade")
            assert fs is not None, f"{dom_id} missing fullstack_upgrade metadata"
            assert fs["recommended_entities"]
            assert fs["recommended_endpoints"]


class TestResolverRulesAndIdempotence:
    @pytest.mark.parametrize(
        "domain_id",
        [
            "restaurant",
            "travel",
            "fitness",
            "saas",
            "portfolio",
            "local_service",
            "ecommerce",
            "event",
            "education",
            "custom",
        ],
    )
    def test_idempotence_and_determinism(self, domain_id: str) -> None:
        cfg = build_default_config(domain_id)
        r1, i1 = resolve_studio_config(cfg)
        r2, i2 = resolve_studio_config(r1)
        assert r1.model_dump() == r2.model_dump()
        b1 = compile_studio_config_to_brief(r1, i1)
        b2 = compile_studio_config_to_brief(r2, i2)
        assert b1.markdown == b2.markdown
        assert b1.vault.slugs == b2.vault.slugs
        assert b1.token_estimate < 2000

    def test_s01_home_cannot_be_disabled(self) -> None:
        cfg = build_default_config("restaurant")
        _page(cfg, "home").enabled = FieldValue.model_validate(locked_val(False))
        resolved, issues = resolve_studio_config(cfg)
        assert _page(resolved, "home").enabled.value is True
        assert any(i.code == "S01" for i in issues)

    def test_s04_single_page_auto_repairs_other_content_pages(self) -> None:
        cfg = build_default_config("restaurant")
        cfg.identity.site_size = FieldValue.model_validate(locked_val("single"))
        resolved, issues = resolve_studio_config(cfg)
        assert _page(resolved, "about").enabled.value is False
        assert _page(resolved, "offerings").enabled.value is False
        assert any(i.code == "S04" for i in issues)

    def test_s02_hard_cap_blocks_over_12_html_files(self) -> None:
        cfg = build_default_config("custom")
        for p in cfg.pages.items:
            p.enabled = FieldValue.model_validate(locked_val(True))
        cfg.pages.items.extend(
            [
                PagePlanItem(
                    id="extra-1",
                    kind="custom",
                    slug="extra-1.html",
                    title=FieldValue.model_validate(locked_val("Extra 1")),
                    enabled=FieldValue.model_validate(locked_val(True)),
                    sections=FieldValue.model_validate(locked_val(["hero_bento"])),
                ),
                PagePlanItem(
                    id="extra-2",
                    kind="custom",
                    slug="extra-2.html",
                    title=FieldValue.model_validate(locked_val("Extra 2")),
                    enabled=FieldValue.model_validate(locked_val(True)),
                    sections=FieldValue.model_validate(locked_val(["hero_bento"])),
                ),
            ]
        )
        _resolved, issues = resolve_studio_config(cfg)
        assert any(i.code == "S02" and i.severity == "block" for i in issues)

    def test_d01_contact_off_disables_auto_header_cta_pointing_to_contact(self) -> None:
        cfg = build_default_config("restaurant")
        _page(cfg, "contact").enabled = FieldValue.model_validate(locked_val(False))
        resolved, issues = resolve_studio_config(cfg)
        assert resolved.header.cta.value.enabled is False or resolved.header.cta.value.target_page_id != "contact"
        assert any(i.code == "D01" for i in issues)

    def test_g01_newsletter_on_with_minimal_footer_repairs_footer_layout(self) -> None:
        cfg = build_default_config("saas")
        cfg.footer.layout = FieldValue.model_validate(auto_val("minimal_row"))
        cfg.footer.newsletter = FieldValue.model_validate(
            locked_val(NewsletterConfig(enabled=True, heading="Stay updated", placeholder="you@example.com"))
        )
        resolved, issues = resolve_studio_config(cfg)
        assert resolved.footer.layout.value == "three_col"
        assert any(i.code == "G01" for i in issues)

    def test_d06_locked_article_toc_on_legal_blocks(self) -> None:
        cfg = build_default_config("saas")
        _page(cfg, "legal").sections = FieldValue.model_validate(locked_val(["article_toc"]))
        _resolved, issues = resolve_studio_config(cfg)
        assert any(i.code == "D06" and i.severity == "block" for i in issues)

    def test_g02_non_restaurant_strips_allergens_footer_link(self) -> None:
        cfg = build_default_config("saas")
        cfg.footer.legal_links = FieldValue.model_validate(locked_val(["privacy", "allergen"]))
        resolved, issues = resolve_studio_config(cfg)
        assert "allergen" not in resolved.footer.legal_links.value
        assert any(i.code == "G02" for i in issues)


class TestVaultPrecedenceAndDirectives:
    def test_restaurant_default_vault_precedence_and_directives(self) -> None:
        cfg = build_default_config("restaurant")
        resolved, _issues = resolve_studio_config(cfg)
        vault = select_vault_slugs_from_config(resolved)

        # Master design system is always first
        assert vault.slugs[0] == "master-universal-design-system"
        # Verified patch A1: page-about-team embeds team_cards and intro
        assert vault.embedded.get("page-about-team") == ["team_cards", "intro"]
        # Verified patch A3: restaurant with allergen_notice=True emits allergens_tab=true
        legal_dirs = [d for d in vault.directives if d.slug == "page-legal-docs"]
        assert len(legal_dirs) == 1
        assert legal_dirs[0].params.get("allergens_tab") is True
        # Verified patch A4 (P3b): contact page with contact_form emits ui-validated-contact-form
        contact_dirs = [d for d in vault.directives if d.slug == "page-contact-hub"]
        assert len(contact_dirs) == 1
        assert contact_dirs[0].params.get("form") == "ui-validated-contact-form"
        assert "ui-validated-contact-form" in vault.slugs

    def test_non_restaurant_emits_allergens_tab_false(self) -> None:
        cfg = build_default_config("saas")
        resolved, _issues = resolve_studio_config(cfg)
        vault = select_vault_slugs_from_config(resolved)
        legal_dirs = [d for d in vault.directives if d.slug == "page-legal-docs"]
        assert len(legal_dirs) == 1
        assert legal_dirs[0].params.get("allergens_tab") is False

    def test_contact_without_form_section_uses_fallback(self) -> None:
        cfg = build_default_config("saas")
        _page(cfg, "contact").sections = FieldValue.model_validate(locked_val(["location_hours"]))
        resolved, _issues = resolve_studio_config(cfg)
        vault = select_vault_slugs_from_config(resolved)
        contact_dirs = [d for d in vault.directives if d.slug == "page-contact-hub"]
        assert len(contact_dirs) == 1
        assert contact_dirs[0].params.get("form") == "fallback"
        assert "ui-validated-contact-form" not in vault.slugs


class TestReadinessAndQuestionFiltering:
    def test_readiness_caps_keep_stack_and_hosting_at_zero(self) -> None:
        cfg = build_default_config("restaurant")
        cfg.domain.selection.id = FieldValue.model_validate(locked_val("restaurant"))
        cfg.identity.brand_name = FieldValue.model_validate(locked_val("Casa Solera"))
        cfg.identity.audience = FieldValue.model_validate(locked_val("London foodies"))
        cfg.identity.tagline = FieldValue.model_validate(locked_val("Wood-fired tapas & sherry"))
        cfg.identity.tone = FieldValue.model_validate(locked_val("warm"))
        cfg.theme.preset = FieldValue.model_validate(locked_val("warm-editorial"))
        cfg.identity.site_size = FieldValue.model_validate(locked_val("standard"))

        credit, answered = compute_studio_readiness(cfg)
        assert credit["stack_and_tier"] == 0
        assert credit["hosting_and_runtime"] == 0
        assert 0 < credit["purpose_and_users"] <= 12
        assert credit["exact_scope"] <= 12
        assert credit["data_auth_and_nfr"] <= 10
        assert "q.identity.audience" in answered
        assert "q.theme.preset" in answered

    def test_filter_studio_questions_hides_answered(self) -> None:
        questions = [
            {"id": "q1", "key": "q.theme.preset", "question": "Pick theme?"},
            {"id": "q2", "key": "q.hosting.target", "question": "Where to host?"},
            {"id": "q3", "key": "q.pages.enabled", "question": "What pages should we include?"},
        ]
        filtered = filter_studio_questions(questions, {"q.theme.preset", "q.pages.enabled"})
        assert [q["id"] for q in filtered] == ["q2"]


class TestPersistence:
    def test_save_and_load_studio_config(self, tmp_path: Path) -> None:
        cfg = build_default_config("travel")
        resolved, issues = resolve_studio_config(cfg)
        compiled = compile_studio_config_to_brief(resolved, issues)
        save_run_studio_config(tmp_path, resolved, compiled)

        loaded = load_run_studio_config(tmp_path)
        assert loaded is not None
        loaded_cfg, loaded_compiled = loaded
        assert loaded_cfg.model_dump() == resolved.model_dump()
        assert loaded_compiled.markdown == compiled.markdown


class TestRegistryParityAndGuards:
    def test_backend_and_frontend_registry_files_are_identical(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        py_reg = (repo_root / "src" / "factory" / "schemas" / "studio_registry.json").read_text(
            encoding="utf-8"
        )
        web_reg_path = repo_root / "web" / "lib" / "studio-registry.json"
        if web_reg_path.is_file():
            assert web_reg_path.read_text(encoding="utf-8") == py_reg

    def test_studio_config_rejected_for_ingest_existing_mode(self) -> None:
        from fastapi import HTTPException
        from factory.api.routers.runs import create_run
        from factory.schemas.common import RunMode
        from factory.schemas.run import RunCreate
        import asyncio

        payload = RunCreate(
            project_name="demo-ingest",
            prompt="Fix bug in existing repo",
            mode=RunMode.INGEST_EXISTING,
            source_path="/tmp/fake-repo",
            studio_config={},
        )
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(
            create_run(payload, session=None, settings=None, current_user=None)  # type: ignore[arg-type]
        )
        assert exc_info.value.status_code == 422
        assert exc_info.value.detail["code"] == "studio_config_unsupported_mode"

