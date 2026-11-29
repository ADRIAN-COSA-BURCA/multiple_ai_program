"""Unit tests for Database Studio Phase DB-1 (schemas, registry, agents)."""

from __future__ import annotations

import pytest

from factory.agents.base import AgentContext
from factory.agents.db_analyst import (
    DatabaseAnalystAgent,
    detect_db_domain_from_prompt,
    format_db_config_brief,
    load_db_registry,
)
from factory.agents.db_architect import DatabaseArchitectAgent, build_db_contract
from factory.llm.fake import FakeLLMClient
from factory.schemas.database_studio import (
    DatabaseStudioConfig,
    DbAnalysisOutput,
    DbArchitectOutput,
    DbAuditIssue,
    DbClarifyingQuestion,
    DbContractColumn,
    DbContractTable,
    DbFeatureFlags,
    DbGeneratedFile,
    DbProposedEntity,
)


class TestDbRegistryAndDetection:
    def test_registry_loads_all_six_engines_and_eight_presets(self) -> None:
        reg = load_db_registry()
        assert set(reg["engines"].keys()) == {
            "mysql",
            "postgresql",
            "sqlite",
            "mariadb",
            "sqlserver",
            "mongodb",
        }
        assert set(reg["presets"].keys()) == {
            "car_dealership",
            "ecommerce",
            "saas_multitenant",
            "booking_clinic",
            "restaurant_pos",
            "education_lms",
            "inventory_warehouse",
            "custom",
        }

    def test_detect_db_domain_from_prompt(self) -> None:
        assert detect_db_domain_from_prompt("I need a database for a website selling used cars with VIN and test drives")[0] == "car_dealership"
        assert detect_db_domain_from_prompt("E-commerce online store with SKU variants, cart, and orders")[0] == "ecommerce"
        assert detect_db_domain_from_prompt("Multi-tenant SaaS platform with organizations and subscriptions")[0] == "saas_multitenant"
        assert detect_db_domain_from_prompt("Clinic appointment booking database with doctors and patients")[0] == "booking_clinic"
        assert detect_db_domain_from_prompt("Restaurant menu, allergens, and table reservation POS database")[0] == "restaurant_pos"
        assert detect_db_domain_from_prompt("Online courses LMS with students, lessons, and enrollments")[0] == "education_lms"
        assert detect_db_domain_from_prompt("Warehouse inventory logistics with suppliers and purchase orders")[0] == "inventory_warehouse"
        assert detect_db_domain_from_prompt("Personal stamp collection tracker")[0] == "custom"

    def test_format_db_config_brief_contains_all_locked_features(self) -> None:
        cfg = DatabaseStudioConfig(
            engine="mysql",
            domain_preset="car_dealership",
            normalization="3nf",
            primary_key="bigint_auto",
            auth_mode="rbac_full",
            seed_mode="realistic",
            export_format="docker_compose",
            features=DbFeatureFlags(
                timestamps=True,
                soft_deletes=True,
                audit_logs=True,
                fulltext_indexes=True,
            ),
            locked_fields=["engine", "auth_mode", "features.audit_logs"],
        )
        brief = format_db_config_brief(cfg)
        assert "MySQL 8.4" in brief
        assert "Car Dealership" in brief
        assert "audit_logs table" in brief
        assert "soft deletes" in brief
        assert "rbac_full" in brief
        assert "User-Locked Fields" in brief


class TestDatabaseAgentsPhase1:
    @pytest.mark.asyncio
    async def test_database_analyst_agent_enforces_gate_and_caps_questions(self) -> None:
        fake_output = DbAnalysisOutput(
            is_sufficient=True,  # intentionally contradictory with score 70
            readiness_score=70,
            understanding="User wants a MySQL database for a car dealership.",
            recommended_engine="mysql",
            recommended_approach="Normalized 3NF MySQL 8.4 schema with InnoDB and FK indexes.",
            proposed_entities=[
                DbProposedEntity(
                    name="vehicles",
                    purpose="Core vehicle inventory",
                    key_columns=["id", "vin", "make_id", "price_cents", "status"],
                ),
                DbProposedEntity(
                    name="test_drives",
                    purpose="Scheduled customer test drives",
                    key_columns=["id", "vehicle_id", "customer_id", "scheduled_at"],
                ),
            ],
            missing_details=["Multi-branch support", "Trade-in tracking"],
            questions=[
                DbClarifyingQuestion(
                    id=f"q{i}",
                    question=f"Question {i}?",
                    why="Impacts schema tables.",
                    options=["A", "B", "C", "D", "E"],
                    recommended="A",
                )
                for i in range(7)
            ],
            refined_specification="Draft spec",
        )
        llm = FakeLLMClient(responses=[fake_output])
        agent = DatabaseAnalystAgent(llm)
        ctx = AgentContext(
            run_id="db-preflight",
            task_id="analyze",
            project_name="car-dealership-db",
            prompt="Database for selling cars",
            task_title="Analyze car dealership database",
        )
        res = await agent.run(ctx)
        # Gate consistency: score < 85 forces is_sufficient=False, max 5 questions, max 4 options
        assert res.raw_output["is_sufficient"] is False
        assert len(res.raw_output["questions"]) == 5
        assert len(res.raw_output["questions"][0]["options"]) == 4
        assert len(res.raw_output["proposed_entities"]) == 2

    @pytest.mark.asyncio
    async def test_database_architect_agent_new_mode_and_contract(self) -> None:
        cfg = DatabaseStudioConfig(
            engine="mysql",
            domain_preset="car_dealership",
            auth_mode="rbac_full",
            features=DbFeatureFlags(timestamps=True, audit_logs=True),
        )
        fake_output = DbArchitectOutput(
            summary="Normalized 3NF MySQL 8.4 car dealership schema with RBAC and audit logs.",
            normalization_notes="All tables satisfy 3NF; makes and models are separated from vehicles.",
            erd_mermaid="erDiagram\n  USERS ||--o{ VEHICLES : manages",
            tables=[
                DbContractTable(
                    name="users",
                    purpose="Authenticated staff and buyers",
                    columns=[
                        DbContractColumn(name="id", data_type="BIGINT UNSIGNED", primary_key=True),
                        DbContractColumn(name="email", data_type="VARCHAR(255)", unique=True),
                    ],
                    indexes=["idx_users_email"],
                ),
                DbContractTable(
                    name="vehicles",
                    purpose="Car inventory listings",
                    columns=[
                        DbContractColumn(name="id", data_type="BIGINT UNSIGNED", primary_key=True),
                        DbContractColumn(name="vin", data_type="VARCHAR(17)", unique=True),
                        DbContractColumn(name="price", data_type="DECIMAL(12,2)"),
                    ],
                    indexes=["idx_vehicles_vin"],
                ),
            ],
            auth_tables=["users", "roles", "user_roles"],
            seed_summary="3 roles, 2 staff users, 6 vehicles",
            files=[
                DbGeneratedFile(path="schema.sql", content="CREATE TABLE users (id BIGINT PRIMARY KEY);"),
                DbGeneratedFile(path="migrations/001_initial_up.sql", content="CREATE TABLE users (id BIGINT PRIMARY KEY);"),
                DbGeneratedFile(path="migrations/001_initial_down.sql", content="DROP TABLE IF EXISTS users;"),
                DbGeneratedFile(path="seed.sql", content="INSERT INTO users (id) VALUES (1);"),
            ],
        )
        llm = FakeLLMClient(responses=[fake_output])
        agent = DatabaseArchitectAgent(llm)
        ctx = AgentContext(
            run_id="db-gen",
            task_id="architect",
            project_name="car-dealership-db",
            prompt=format_db_config_brief(cfg),
            task_title="Design car dealership database",
        )
        res = await agent.run(ctx)
        artifact_paths = {a.path for a in res.artifacts}
        assert {"schema.sql", "migrations/001_initial_up.sql", "migrations/001_initial_down.sql", "seed.sql", "erd.mmd"} <= artifact_paths

        contract = build_db_contract("car-dealership-db", cfg, fake_output)
        assert contract.engine == "mysql"
        assert contract.auth_mode == "rbac_full"
        assert contract.auth_tables == ["users", "roles", "user_roles"]
        assert len(contract.tables) == 2

    @pytest.mark.asyncio
    async def test_database_architect_agent_audit_upgrade_mode(self) -> None:
        cfg = DatabaseStudioConfig(mode="audit_upgrade", engine="mysql")
        fake_output = DbArchitectOutput(
            summary="Audited legacy cars table; added DECIMAL price, FK indexes, and timestamps.",
            normalization_notes="Split make/model text columns into normalized lookup tables.",
            erd_mermaid="erDiagram\n  MAKES ||--o{ CARS : has",
            tables=[
                DbContractTable(name="cars", purpose="Upgraded cars table", columns=[]),
            ],
            audit_issues=[
                DbAuditIssue(
                    severity="high",
                    category="data_types",
                    table="cars",
                    title="Price stored as VARCHAR",
                    description="Column `price` uses VARCHAR(50), risking sorting/math errors.",
                    recommendation="Convert to DECIMAL(12,2) NOT NULL.",
                )
            ],
            files=[
                DbGeneratedFile(path="audit_report.md", content="# Audit Report\n1 high issue found."),
                DbGeneratedFile(path="migrations/002_upgrade_up.sql", content="ALTER TABLE cars MODIFY price DECIMAL(12,2);"),
                DbGeneratedFile(path="migrations/002_upgrade_down.sql", content="ALTER TABLE cars MODIFY price VARCHAR(50);"),
            ],
        )
        llm = FakeLLMClient(responses=[fake_output])
        agent = DatabaseArchitectAgent(llm)
        ctx = AgentContext(
            run_id="db-audit",
            task_id="audit",
            project_name="legacy-cars",
            prompt="Audit and upgrade my existing cars database",
            task_title="Audit existing schema",
            prior_artifacts={"existing_schema": "CREATE TABLE cars (id INT, price VARCHAR(50));"},
        )
        res = await agent.run(ctx)
        assert len(res.raw_output["audit_issues"]) == 1
        assert res.raw_output["audit_issues"][0]["severity"] == "high"
        contract = build_db_contract("legacy-cars", cfg, fake_output)
        assert contract.migration_up_path == "migrations/002_upgrade_up.sql"
        assert contract.migration_down_path == "migrations/002_upgrade_down.sql"
