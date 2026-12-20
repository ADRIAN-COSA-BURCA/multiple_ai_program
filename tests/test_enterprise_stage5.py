"""Stage E5 tests: AI/Data AAIE specialist packs & Offline Runner v2 capabilities/tsc check."""

from __future__ import annotations

import shutil

from httpx import ASGITransport, AsyncClient

from factory.adaptive.catalogue import list_capability_profiles
from factory.agents.specialists import select_specialists_for_context
from factory.agents.specialists.profiles import ALL_SPECIALISTS
from factory.runner_service import create_runner_app, execute_snapshot_tests


def test_ai_data_specialist_packs_registered_and_selectable():
    ids = {sp.id for sp in ALL_SPECIALISTS}
    assert {"rag_pgvector", "python_analytics_pandas", "react_vite_bi"}.issubset(ids)

    rag_matches = select_specialists_for_context(
        "Build a FastAPI RAG knowledge engine with pgvector hybrid search and RRF citations",
        role_scope="backend",
        max_specialists=3,
    )
    assert any(s.id == "rag_pgvector" for s in rag_matches)

    bi_matches = select_specialists_for_context(
        "Build a Python Pandas & NumPy CSV analytics and anomaly forecast service",
        role_scope="backend",
        max_specialists=3,
    )
    assert any(s.id == "python_analytics_pandas" for s in bi_matches)

    fe_matches = select_specialists_for_context(
        "Build a React Vite BI dashboard with Recharts KPI cards and SSE RAG chat citation drawer",
        role_scope="frontend",
        max_specialists=3,
    )
    assert any(s.id == "react_vite_bi" for s in fe_matches)

    catalogue = list_capability_profiles()
    cat_keys = {item.profile_key for item in catalogue}
    assert {
        "rag_pgvector",
        "python_analytics_pandas",
        "react_vite_bi",
    }.issubset(cat_keys)


async def test_runner_v2_capabilities_endpoint():
    app = create_runner_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://runner") as client:
        resp = await client.get("/capabilities")
    assert resp.status_code == 200
    data = resp.json()
    assert data["runner_version"] == "2.0"
    assert data["python"]["pytest"] is True
    assert "numpy" in data["python"]
    assert "pandas" in data["python"]
    assert "tsc" in data["javascript_typescript"]
    assert "maven_offline_cache" in data["java"]


def test_runner_v2_offline_tsc_contract_check():
    if shutil.which("tsc") is None:
        return

    good = execute_snapshot_tests(
        {
            "frontend/src/api/generated-types.ts": (
                "export interface DocumentRead {\n  id: string;\n  title: string;\n}\n"
            )
        },
        timeout_seconds=30,
    )
    assert good.passed is True
    assert "tsc --noEmit" in good.command

    bad = execute_snapshot_tests(
        {
            "frontend/src/api/generated-types.ts": (
                "export interface Broken {\n  id: NonExistentTypeXYZ;\n}\n"
            )
        },
        timeout_seconds=30,
    )
    assert bad.passed is False
    assert "tsc --noEmit" in bad.command
    assert "NonExistentTypeXYZ" in bad.stderr
