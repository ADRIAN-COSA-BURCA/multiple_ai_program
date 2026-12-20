"""AAIE Stage 1 tests: Canonical capability catalogue, zero-token deterministic matcher & /agents API."""

from __future__ import annotations

from httpx import AsyncClient

from factory.adaptive import (
    TaskMatchRequest,
    get_capability_taxonomy,
    list_capability_profiles,
    match_task_capabilities,
)


def test_catalogue_lists_all_builtin_specialists_and_roles():
    all_profiles = list_capability_profiles()
    specialists = list_capability_profiles(source="builtin_specialist")
    roles = list_capability_profiles(source="builtin_role")

    assert len(specialists) == 10
    assert len(roles) == 15
    assert len(all_profiles) == 25

    caps, domains = get_capability_taxonomy()
    assert "python_backend" in caps
    assert "backend" in domains
    assert "frontend" in domains
    assert "database" in domains


def test_matcher_covers_python_fastapi_deterministically():
    req = TaskMatchRequest(
        prompt="Build a FastAPI REST API with SQLAlchemy models, Alembic migrations, and pytest.",
        files=["backend/app/main.py"],
        workspace_profile="backend-api",
    )
    res1 = match_task_capabilities(req)
    res2 = match_task_capabilities(req)

    assert res1 == res2  # 100% deterministic
    assert res1.zero_token is True
    assert res1.diagnosis_category == "covered"
    assert res1.gap_detected is False
    assert res1.selected_profile_key == "python_backend"
    assert res1.confidence >= 0.75


def test_matcher_detects_genuine_capability_gap_for_rust_and_solidity():
    rust_res = match_task_capabilities(
        TaskMatchRequest(
            prompt="Build a high-throughput Rust microservice using Actix-web and Tokio.",
            files=["src/main.rs", "Cargo.toml"],
            workspace_profile="backend-api",
        )
    )
    assert rust_res.diagnosis_category == "capability_gap"
    assert rust_res.gap_detected is True
    assert "rust_systems" in rust_res.uncovered_capabilities
    assert rust_res.gap_reason is not None

    sol_res = match_task_capabilities(
        TaskMatchRequest(
            prompt="Write an ERC-721 Solidity smart contract with Hardhat tests.",
            files=["contracts/Nft.sol"],
        )
    )
    assert sol_res.diagnosis_category == "capability_gap"
    assert sol_res.gap_detected is True
    assert "solidity_web3" in sol_res.uncovered_capabilities


def test_matcher_classifies_ambiguous_input_separately_from_gap():
    res = match_task_capabilities(TaskMatchRequest(prompt="fix it"))
    assert res.diagnosis_category == "ambiguous_input"
    assert res.gap_detected is False
    assert res.selected_profile_key is None


async def test_agents_api_endpoints(client: AsyncClient):
    list_resp = await client.get("/agents")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 25

    filtered = await client.get("/agents?source=builtin_specialist&domain=backend")
    assert filtered.status_code == 200
    keys = {p["profile_key"] for p in filtered.json()}
    assert "python_backend" in keys
    assert "node_ts_backend" in keys

    caps_resp = await client.get("/agents/capabilities")
    assert caps_resp.status_code == 200
    caps_data = caps_resp.json()
    assert caps_data["builtin_specialists_count"] == 10
    assert caps_data["builtin_roles_count"] == 15
    assert caps_data["config"]["enabled"] is False
    assert caps_data["config"]["mode"] == "recommend_only"

    detail_resp = await client.get("/agents/python_backend")
    assert detail_resp.status_code == 200
    assert "PYTHON BACKEND EXPERT STANDARDS" in detail_resp.json()["build_instructions"]

    missing = await client.get("/agents/does_not_exist")
    assert missing.status_code == 404

    match_resp = await client.post(
        "/agents/match",
        json={
            "prompt": "Create a Next.js dashboard with TypeScript TSX components.",
            "files": ["web/app/page.tsx"],
            "workspace_profile": "dynamic-web",
        },
    )
    assert match_resp.status_code == 200
    match_data = match_resp.json()
    assert match_data["diagnosis_category"] == "covered"
    assert match_data["selected_profile_key"] == "react_nextjs"
