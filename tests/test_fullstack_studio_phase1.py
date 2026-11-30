"""Phase FS-1 tests: Full-Stack Studio contracts, registry, detection and compiler."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from factory.schemas.database_studio import DbContract, DbContractColumn, DbContractTable
from factory.schemas.fullstack_studio import (
    FS_AUTH_TO_FACTORY_AUTH,
    FullStackStudioConfig,
)
from factory.tools.fullstack_studio_engine import (
    compile_fullstack_brief,
    default_config_for_archetype,
    detect_fs_archetype,
    load_fs_registry,
    resolve_vault_slugs,
    validate_fs_config,
)


def _contract(engine: str = "mysql", tables: tuple[str, ...] = ("vehicles", "customers")) -> DbContract:
    return DbContract(
        project_slug="car-db",
        engine=engine,  # type: ignore[arg-type]
        domain_preset="car_dealership",
        normalization="3nf",
        primary_key="bigint_auto",
        auth_mode="rbac_full",
        tables=[
            DbContractTable(
                name=t,
                columns=[DbContractColumn(name="id", data_type="BIGINT", primary_key=True)],
            )
            for t in tables
        ],
    )


def test_registry_covers_every_archetype_stack_and_vault_pack():
    from typing import get_args

    from factory.schemas.fullstack_studio import FsArchetype, FsBackendStack

    reg = load_fs_registry()
    assert set(reg["archetypes"]) == set(get_args(FsArchetype))
    assert set(reg["backend_stacks"]) == set(get_args(FsBackendStack))
    assert {"api_client", "auth_portal", "admin_dashboard"} <= set(reg["vault_packs"])
    for arch in reg["archetypes"].values():
        assert arch["roles"] and arch["public_pages"] and arch["admin_modules"]


def test_config_is_strict_and_defaults_are_valid():
    cfg = FullStackStudioConfig()
    assert cfg.backend.stack == "fastapi"
    assert cfg.auth.mode == "rbac_full"
    assert FS_AUTH_TO_FACTORY_AUTH[cfg.auth.mode] == "builtin"
    with pytest.raises(ValidationError):
        FullStackStudioConfig.model_validate({"bogus": 1})
    with pytest.raises(ValidationError):
        FullStackStudioConfig.model_validate({"backend": {"stack": "cobol"}})


def test_archetype_detection_uses_word_boundaries():
    arch, conf = detect_fs_archetype("I need a database-backed website for selling cars, a car dealership")
    assert arch == "car_dealership" and conf > 0.5
    # "card"/"cartoon" must not trigger e-commerce 'cart'
    arch2, _ = detect_fs_archetype("A cartoon fan site with greeting card art")
    assert arch2 == "custom"
    assert detect_fs_archetype("")[0] == "custom"


@pytest.mark.parametrize("archetype", list(load_fs_registry()["archetypes"]))
def test_every_archetype_default_config_compiles_without_blockers(archetype):
    cfg = default_config_for_archetype(archetype)
    brief = compile_fullstack_brief(cfg, prompt="Build it")
    assert "# Full-Stack Studio Specification" in brief.markdown
    assert "NOT a static website" in brief.markdown
    assert not [i for i in brief.issues if i.severity == "block"]
    assert brief.factory_auth_mode == FS_AUTH_TO_FACTORY_AUTH[cfg.auth.mode]


def test_validation_issues_for_inconsistent_config():
    cfg = default_config_for_archetype("custom")
    cfg.database.source = "attach_existing"
    cfg.auth.mode = "none"
    cfg.frontend.public_pages = ["home", "login_register"]
    cfg.frontend.admin_modules = ["admin_shell", "audit_log_viewer"]
    cfg.backend.api_style = "rest_server_rendered"
    cfg.frontend.tier = "react_next"
    codes = {i.code for i in validate_fs_config(cfg)}
    assert {
        "db_slug_missing",
        "admin_without_auth",
        "login_page_without_user_auth",
        "audit_viewer_needs_audit_logs",
        "ssr_with_spa_conflict",
    } <= codes

    brief = compile_fullstack_brief(cfg)
    assert brief.admin_enabled is False
    assert "Unresolved Blockers" in brief.markdown
    assert "ui-admin-dashboard" not in brief.vault_slugs


def test_contract_binding_filters_unknown_tables_and_blocks_unsupported_engines():
    cfg = default_config_for_archetype("car_dealership")
    cfg.database.source = "attach_existing"
    cfg.database.db_project_slug = "car-db"
    brief = compile_fullstack_brief(cfg, contract=_contract())
    assert brief.exposed_tables == ["vehicles", "customers"]
    assert "db/db_contract.json" in brief.markdown
    codes = {i.code for i in brief.issues}
    assert "entity_not_in_contract" in codes  # makes/models/test_drives not in contract

    bad = compile_fullstack_brief(cfg, contract=_contract(engine="mongodb"))
    assert any(i.code == "contract_engine_unsupported" and i.severity == "block" for i in bad.issues)


def test_rbac_adds_admin_role_and_vault_packs_follow_auth_and_admin():
    cfg = default_config_for_archetype("custom")
    cfg.auth.roles = ["user"]
    brief = compile_fullstack_brief(cfg)
    assert "`admin`" in brief.markdown
    slugs = resolve_vault_slugs(cfg)
    assert {"js-api-client", "ui-auth-portal", "ui-admin-dashboard", "ui-theme-switcher"} <= set(slugs)

    cfg.auth.mode = "api_key"
    slugs2 = resolve_vault_slugs(cfg)
    assert "ui-auth-portal" not in slugs2

    cfg.frontend.tier = "react_next"
    assert resolve_vault_slugs(cfg) == ["js-api-client"]
