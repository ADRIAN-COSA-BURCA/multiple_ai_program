"""Phase FS-3 tests: /fullstack REST API router and Step 0 DB materialization (attach + inline)."""

from __future__ import annotations

from pathlib import Path

from factory.schemas.database_studio import (
    DbContract,
    DbContractColumn,
    DbContractTable,
)
from factory.tools.fullstack_studio_engine import default_config_for_archetype


def _seed_db_studio_project(workspaces_dir: Path, slug: str = "car-dealership-db") -> DbContract:
    proj_dir = workspaces_dir / "_databases" / slug
    proj_dir.mkdir(parents=True, exist_ok=True)
    contract = DbContract(
        project_slug=slug,
        engine="mysql",
        domain_preset="car_dealership",
        normalization="3nf",
        primary_key="bigint_auto",
        auth_mode="rbac_full",
        auth_tables=["users", "roles"],
        tables=[
            DbContractTable(
                name="vehicles",
                purpose="Dealership car inventory",
                columns=[
                    DbContractColumn(name="id", data_type="BIGINT", primary_key=True),
                    DbContractColumn(name="title", data_type="VARCHAR(200)"),
                    DbContractColumn(name="price", data_type="DECIMAL(12,2)"),
                ],
            ),
            DbContractTable(
                name="customers",
                purpose="Registered buyers",
                columns=[
                    DbContractColumn(name="id", data_type="BIGINT", primary_key=True),
                    DbContractColumn(name="email", data_type="VARCHAR(255)", unique=True),
                ],
            ),
        ],
        verified=True,
        execution_mode="live_mysql",
    )
    (proj_dir / "db_contract.json").write_text(contract.model_dump_json(indent=2), encoding="utf-8")
    (proj_dir / "schema.sql").write_text(
        "CREATE TABLE vehicles (id BIGINT PRIMARY KEY, title VARCHAR(200), price DECIMAL(12,2));\n",
        encoding="utf-8",
    )
    (proj_dir / "seed.sql").write_text(
        "INSERT INTO vehicles VALUES (1, '2024 Porsche 911', 129000.00);\n",
        encoding="utf-8",
    )
    return contract


async def test_fs3_registry_and_analyze_with_attached_db_contract(client, workspaces_dir: Path):
    reg_resp = await client.get("/fullstack/registry")
    assert reg_resp.status_code == 200
    reg = reg_resp.json()
    assert len(reg["archetypes"]) == 10
    assert "fastapi" in reg["backend_stacks"]

    _seed_db_studio_project(workspaces_dir, "car-dealership-db")
    cfg = default_config_for_archetype("car_dealership", project_name="apex-motors")
    cfg.database.source = "attach_existing"
    cfg.database.db_project_slug = "car-dealership-db"

    resp = await client.post(
        "/fullstack/analyze?provider=fake",
        json={
            "project_name": "apex-motors",
            "prompt": "Build a full-stack car dealership platform with vehicle inventory and test-drive bookings",
            "config": cfg.model_dump(mode="json"),
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["detected_archetype"] == "car_dealership"
    assert body["attached_contract"]["project_slug"] == "car-dealership-db"
    assert body["compiled"]["exposed_tables"] == ["vehicles", "customers"]
    assert "js-api-client" in body["compiled"]["vault_slugs"]


async def test_fs3_build_rejects_blocking_config(client):
    cfg = default_config_for_archetype("custom", project_name="broken-app")
    cfg.database.source = "attach_existing"
    cfg.database.db_project_slug = ""  # missing slug -> block

    resp = await client.post(
        "/fullstack/build?provider=fake",
        json={
            "project_name": "broken-app",
            "prompt": "Build a full-stack app",
            "config": cfg.model_dump(mode="json"),
        },
    )
    assert resp.status_code == 400
    assert "Select a Database Studio project" in resp.json()["detail"]


async def test_fs3_build_attaches_db_studio_bundle_and_injects_fullstack_vault(
    client, workspaces_dir: Path
):
    _seed_db_studio_project(workspaces_dir, "car-dealership-db")
    cfg = default_config_for_archetype("car_dealership", project_name="apex-motors")
    cfg.database.source = "attach_existing"
    cfg.database.db_project_slug = "car-dealership-db"

    resp = await client.post(
        "/fullstack/build?provider=fake",
        json={
            "project_name": "apex-motors",
            "prompt": "Build a full-stack car dealership web app with admin CRUD",
            "config": cfg.model_dump(mode="json"),
        },
    )
    assert resp.status_code == 202, resp.text
    run_id = resp.json()["run"]["id"]

    ws_root = workspaces_dir / run_id
    # Step 0 materialized DB bundle under db/
    assert (ws_root / "db" / "db_contract.json").is_file()
    assert (ws_root / "db" / "schema.sql").is_file()
    assert (ws_root / "db" / "seed.sql").is_file()
    # Full-Stack Vault packs injected
    assert (ws_root / "frontend" / "assets" / "js" / "api-client.js").is_file()
    assert (ws_root / "frontend" / "assets" / "js" / "auth-portal.js").is_file()
    assert (ws_root / "frontend" / "assets" / "js" / "admin-dashboard.js").is_file()

    # Run detail includes db_contract artifact and paused at design_review
    detail = (await client.get(f"/runs/{run_id}")).json()
    art_names = {a["name"] for a in detail["artifacts"]}
    assert "db_contract" in art_names
    assert detail["status"] == "awaiting_approval"


async def test_fs3_build_generates_inline_sqlite_db_step0(client, workspaces_dir: Path):
    cfg = default_config_for_archetype("custom", project_name="inline-crm")
    cfg.database.source = "generate_inline"
    cfg.database.engine = "sqlite"

    resp = await client.post(
        "/fullstack/build?provider=fake",
        json={
            "project_name": "inline-crm",
            "prompt": "Build a full-stack CRM web app with users and items",
            "config": cfg.model_dump(mode="json"),
        },
    )
    assert resp.status_code == 202, resp.text
    run_id = resp.json()["run"]["id"]

    ws_root = workspaces_dir / run_id
    assert (ws_root / "db" / "schema.sql").is_file()
    assert (ws_root / "db" / "db_contract.json").is_file()
    contract = DbContract.model_validate_json(
        (ws_root / "db" / "db_contract.json").read_text(encoding="utf-8")
    )
    assert contract.engine == "sqlite"
    assert contract.verified is True
