"""Unit and integration tests for Database Studio Phase DB-2 (Verifier + API)."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from factory.api.deps import get_llm_client
from factory.api.main import create_app
from factory.config import Settings, get_settings
from factory.llm.fake import FakeLLMClient
from factory.schemas.database_studio import (
    DbAnalysisOutput,
    DbArchitectOutput,
    DbContractColumn,
    DbContractTable,
    DbGeneratedFile,
    DbProposedEntity,
)
from factory.tools.db_verifier import verify_database_bundle


class TestDatabaseVerifier:
    def test_sqlite_live_verification_passes_on_valid_fk_schema_seed_and_rollback(self) -> None:
        files = [
            DbGeneratedFile(
                path="schema.sql",
                content=(
                    "CREATE TABLE makes (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);\n"
                    "CREATE TABLE vehicles ("
                    "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
                    "  make_id INTEGER NOT NULL REFERENCES makes(id) ON DELETE RESTRICT,"
                    "  vin TEXT NOT NULL UNIQUE,"
                    "  price_cents INTEGER NOT NULL CHECK (price_cents > 0)"
                    ");"
                ),
            ),
            DbGeneratedFile(
                path="seed.sql",
                content=(
                    "INSERT INTO makes (id, name) VALUES (1, 'Porsche');\n"
                    "INSERT INTO vehicles (make_id, vin, price_cents) VALUES (1, 'WP0AB2A90KS123456', 9500000);"
                ),
            ),
            DbGeneratedFile(
                path="migrations/001_initial_down.sql",
                content="DROP TABLE IF EXISTS vehicles;\nDROP TABLE IF EXISTS makes;",
            ),
        ]
        res = verify_database_bundle("sqlite", files)
        assert res.execution_mode == "live_sqlite"
        assert res.passed is True
        assert res.schema_ok is True
        assert res.seed_ok is True
        assert res.rollback_ok is True
        assert res.tables_created == 2
        assert res.rows_seeded == 2
        assert res.errors == []

    def test_sqlite_live_verification_catches_fk_violation_in_seed(self) -> None:
        files = [
            DbGeneratedFile(
                path="schema.sql",
                content=(
                    "CREATE TABLE makes (id INTEGER PRIMARY KEY, name TEXT NOT NULL);\n"
                    "CREATE TABLE vehicles (id INTEGER PRIMARY KEY, make_id INTEGER NOT NULL REFERENCES makes(id));"
                ),
            ),
            DbGeneratedFile(
                path="seed.sql",
                content="INSERT INTO vehicles (id, make_id) VALUES (1, 999);",  # invalid FK!
            ),
        ]
        res = verify_database_bundle("sqlite", files)
        assert res.passed is False
        assert res.schema_ok is True
        assert res.seed_ok is False
        assert any("FOREIGN KEY" in e.upper() for e in res.errors)

    def test_static_linter_flags_unbalanced_sql_and_float_money(self) -> None:
        bad_files = [
            DbGeneratedFile(
                path="schema.sql",
                content="CREATE TABLE cars (id BIGINT PRIMARY KEY, price FLOAT;",
            )
        ]
        res = verify_database_bundle("postgresql", bad_files)
        assert res.execution_mode == "static_linter"
        assert res.passed is False
        assert any("Unclosed parenthesis" in e for e in res.errors)
        assert any("monetary" in w.lower() for w in res.warnings)


class TestDatabasesApiRouter:
    @pytest.mark.asyncio
    async def test_full_api_lifecycle_with_auto_repair_and_zip_download(
        self, tmp_path: Path
    ) -> None:
        # 1st architect call has a deliberate SQL syntax error; 2nd call fixes it!
        broken_output = DbArchitectOutput(
            summary="Broken attempt",
            normalization_notes="3NF",
            erd_mermaid="erDiagram\n  MAKES ||--o{ VEHICLES : has",
            tables=[DbContractTable(name="makes", columns=[DbContractColumn(name="id", data_type="INTEGER", primary_key=True)])],
            files=[
                DbGeneratedFile(path="schema.sql", content="CREATE TABLE makes (id INTEGER PRIMARY KEY BROKEN_SYNTAX);"),
                DbGeneratedFile(path="migrations/001_initial_down.sql", content="DROP TABLE IF EXISTS makes;"),
            ],
        )
        fixed_output = DbArchitectOutput(
            summary="Clean verified SQLite car dealership schema.",
            normalization_notes="3NF normalized.",
            erd_mermaid="erDiagram\n  MAKES ||--o{ VEHICLES : has",
            tables=[
                DbContractTable(name="makes", columns=[DbContractColumn(name="id", data_type="INTEGER", primary_key=True)]),
                DbContractTable(name="vehicles", columns=[DbContractColumn(name="id", data_type="INTEGER", primary_key=True)]),
            ],
            auth_tables=[],
            seed_summary="1 make, 1 vehicle",
            files=[
                DbGeneratedFile(
                    path="schema.sql",
                    content=(
                        "CREATE TABLE makes (id INTEGER PRIMARY KEY, name TEXT NOT NULL);\n"
                        "CREATE TABLE vehicles (id INTEGER PRIMARY KEY, make_id INTEGER NOT NULL REFERENCES makes(id));"
                    ),
                ),
                DbGeneratedFile(
                    path="seed.sql",
                    content=(
                        "INSERT INTO makes (id, name) VALUES (1, 'Audi');\n"
                        "INSERT INTO vehicles (id, make_id) VALUES (1, 1);"
                    ),
                ),
                DbGeneratedFile(
                    path="migrations/001_initial_down.sql",
                    content="DROP TABLE IF EXISTS vehicles;\nDROP TABLE IF EXISTS makes;",
                ),
            ],
        )
        analysis_output = DbAnalysisOutput(
            is_sufficient=True,
            readiness_score=92,
            understanding="Car dealership SQLite database.",
            recommended_engine="sqlite",
            recommended_approach="3NF relational schema.",
            proposed_entities=[DbProposedEntity(name="vehicles", purpose="Car stock", key_columns=["id", "vin"])],
            refined_specification="Build SQLite car dealership DB.",
        )

        fake_llm = FakeLLMClient(responses=[analysis_output, broken_output, fixed_output])
        app = create_app()
        app.dependency_overrides[get_llm_client] = lambda: fake_llm
        app.dependency_overrides[get_settings] = lambda: Settings(workspaces_dir=tmp_path)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Registry endpoint
            r_reg = await client.get("/databases/registry")
            assert r_reg.status_code == 200
            assert "car_dealership" in r_reg.json()["presets"]

            # 2. Analyze endpoint
            r_an = await client.post(
                "/databases/analyze",
                json={
                    "project_slug": "auto-lot-db",
                    "prompt": "Database for selling used cars with VIN and test drives",
                },
            )
            assert r_an.status_code == 200
            assert r_an.json()["detected_preset"] == "car_dealership"
            assert r_an.json()["is_sufficient"] is True

            # 3. Generate endpoint (auto-repairs broken SQL on attempt 2!)
            r_gen = await client.post(
                "/databases/generate",
                json={
                    "project_slug": "auto-lot-db",
                    "prompt": "Database for selling used cars",
                    "config": {"engine": "sqlite", "domain_preset": "car_dealership"},
                },
            )
            assert r_gen.status_code == 201
            body = r_gen.json()
            assert body["verified"] is True
            assert body["verification"]["repair_attempts"] == 1
            assert body["verification"]["tables_created"] == 2
            assert body["verification"]["rows_seeded"] == 2
            assert (tmp_path / "_databases" / "auto-lot-db" / "db_contract.json").is_file()

            # 4. List & Get endpoints
            r_list = await client.get("/databases")
            assert r_list.status_code == 200
            assert len(r_list.json()) == 1
            assert r_list.json()[0]["slug"] == "auto-lot-db"

            r_get = await client.get("/databases/auto-lot-db")
            assert r_get.status_code == 200
            assert r_get.json()["contract"]["project_slug"] == "auto-lot-db"

            # 5. Zip download
            r_zip = await client.get("/databases/auto-lot-db/download")
            assert r_zip.status_code == 200
            assert r_zip.headers["content-type"] == "application/zip"

            # 6. Delete
            r_del = await client.delete("/databases/auto-lot-db")
            assert r_del.status_code == 204
            assert (await client.get("/databases/auto-lot-db")).status_code == 404
