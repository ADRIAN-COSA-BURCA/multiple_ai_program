"""Phase FS-5 end-to-end acceptance tests: full lifecycle + DevOps initdb.d auto-seeding."""

from __future__ import annotations

from pathlib import Path

from factory.agents.devops import DevOpsAgent
from factory.llm.demo import demo_responder
from factory.llm.fake import FakeLLMClient
from factory.schemas.database_studio import (
    DbContract,
    DbContractColumn,
    DbContractTable,
)
from factory.tools.fullstack_studio_engine import default_config_for_archetype


async def test_fs5_full_lifecycle_attach_db_approve_gate_and_complete(
    client, workspaces_dir: Path
):
    # 1. Seed a verified Database Studio project
    slug = "dealer-mysql-db"
    db_dir = workspaces_dir / "_databases" / slug
    db_dir.mkdir(parents=True, exist_ok=True)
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
                columns=[
                    DbContractColumn(name="id", data_type="BIGINT", primary_key=True),
                    DbContractColumn(name="make", data_type="VARCHAR(100)"),
                    DbContractColumn(name="price", data_type="DECIMAL(12,2)"),
                ],
            )
        ],
        verified=True,
        execution_mode="live_mysql",
    )
    (db_dir / "db_contract.json").write_text(contract.model_dump_json(indent=2), encoding="utf-8")
    (db_dir / "schema.sql").write_text(
        "CREATE TABLE vehicles (id BIGINT PRIMARY KEY, make VARCHAR(100), price DECIMAL(12,2));\n",
        encoding="utf-8",
    )
    (db_dir / "seed.sql").write_text(
        "INSERT INTO vehicles VALUES (1, 'Porsche', 115000.00);\n",
        encoding="utf-8",
    )

    # 2. Launch Full-Stack build via POST /fullstack/build
    cfg = default_config_for_archetype("car_dealership", project_name="apex-dealer")
    cfg.database.source = "attach_existing"
    cfg.database.db_project_slug = slug

    build_resp = await client.post(
        "/fullstack/build?provider=fake",
        json={
            "project_name": "apex-dealer",
            "prompt": "Build a full-stack car dealership web app with MySQL inventory and admin dashboard",
            "config": cfg.model_dump(mode="json"),
        },
    )
    assert build_resp.status_code == 202, build_resp.text
    run_id = build_resp.json()["run"]["id"]

    # 3. Verify paused at design_review with db_contract materialized
    paused = (await client.get(f"/runs/{run_id}")).json()
    assert paused["status"] == "awaiting_approval"
    assert "db_contract" in {a["name"] for a in paused["artifacts"]}

    # 4. Approve design_review and resume to completion
    gate_resp = await client.post(
        f"/runs/{run_id}/gates",
        json={"gate_name": "design_review", "decision": "approved", "comment": "Looks great"},
    )
    assert gate_resp.status_code == 201
    resume_resp = await client.post(f"/runs/{run_id}/resume?provider=fake")
    assert resume_resp.status_code == 202

    completed = (await client.get(f"/runs/{run_id}")).json()
    assert completed["status"] == "completed"
    art_names = {a["name"] for a in completed["artifacts"]}
    assert {"db_contract", "prd", "architecture", "auth_spec", "tasks", "security_review"} <= art_names

    # 5. Verify DevOpsAgent detects db/schema.sql + db/seed.sql and requests initdb.d auto-seeding
    ws_root = workspaces_dir / run_id
    existing_files = {
        "db/db_contract.json": (ws_root / "db" / "db_contract.json").read_text(encoding="utf-8"),
        "db/schema.sql": (ws_root / "db" / "schema.sql").read_text(encoding="utf-8"),
        "db/seed.sql": (ws_root / "db" / "seed.sql").read_text(encoding="utf-8"),
        "app/main.py": "from fastapi import FastAPI\napp = FastAPI()\n",
    }
    llm = FakeLLMClient(fallback=demo_responder)
    devops = DevOpsAgent(llm)
    out, arts, _usage = await devops.prepare_workspace(
        run_id=run_id,
        project_name="apex-dealer",
        prompt="Package full-stack car dealership app",
        existing_files=existing_files,
    )
    assert out.stack_detected
    assert len(arts) >= 2
    sent_prompt = llm.calls[0][1].content
    assert "docker-entrypoint-initdb.d/01_schema.sql" in sent_prompt
    assert "docker-entrypoint-initdb.d/02_seed.sql" in sent_prompt
