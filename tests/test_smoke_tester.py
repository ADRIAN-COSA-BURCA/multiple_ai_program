"""Upgrade K3 tests: One-Click Stage Smoke-Test Verifier & Programme API integration."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient

from factory.tools import smoke_tester
from factory.tools.docker_env import DockerActionResult, DockerEnvironmentStatus, DockerServiceInfo


def _fake_status(running: bool = True, url: str | None = "http://localhost:18080"):
    return DockerEnvironmentStatus(
        run_id="smoke-test",
        project_dir="/tmp/ws",
        compose_project="aifactory-app-smoketest",
        docker_available=True,
        has_compose=True,
        running=running,
        primary_url=url,
        services=[DockerServiceInfo(name="api", service="api", state="running")],
    )


def test_smoke_test_missing_compose_returns_clean_failure(tmp_path: Path):
    res = smoke_tester.run_stage_smoke_test(tmp_path, "run-123456", stage_id="st-1")
    assert res.passed is False
    assert "No docker-compose.yml" in res.message
    assert res.torn_down is True


def test_smoke_test_passes_and_always_tears_down(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    (tmp_path / "docker-compose.yml").write_text("services:\n  api:\n    image: alpine\n")
    torn_down_calls: list[bool] = []

    monkeypatch.setattr(smoke_tester, "check_docker_available", lambda: (True, None))
    monkeypatch.setattr(
        smoke_tester,
        "start_environment",
        lambda ws, rid, rebuild=True: DockerActionResult(
            success=True, message="started", status=_fake_status()
        ),
    )
    monkeypatch.setattr(smoke_tester, "_probe_http", lambda url, timeout=3.0: (True, 200, ""))

    def _fake_stop(ws, rid, remove_volumes=False):
        torn_down_calls.append(remove_volumes)
        return DockerActionResult(
            success=True, message="stopped", status=_fake_status(running=False)
        )

    monkeypatch.setattr(smoke_tester, "stop_environment", _fake_stop)

    res = smoke_tester.run_stage_smoke_test(tmp_path, "run-abcdef12", stage_id="st-1")
    assert res.passed is True
    assert res.http_status == 200
    assert res.torn_down is True
    assert torn_down_calls == [True]


def test_smoke_test_failure_captures_logs_and_still_tears_down(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    (tmp_path / "docker-compose.yml").write_text("services:\n  api:\n    image: alpine\n")
    torn_down_calls: list[bool] = []

    monkeypatch.setattr(smoke_tester, "check_docker_available", lambda: (True, None))
    monkeypatch.setattr(
        smoke_tester,
        "start_environment",
        lambda ws, rid, rebuild=True: DockerActionResult(
            success=False,
            message="docker compose up failed",
            output="Traceback: missing DATABASE_URL",
            status=_fake_status(running=False),
        ),
    )

    def _fake_stop(ws, rid, remove_volumes=False):
        torn_down_calls.append(remove_volumes)
        return DockerActionResult(
            success=True, message="stopped", status=_fake_status(running=False)
        )

    monkeypatch.setattr(smoke_tester, "stop_environment", _fake_stop)

    res = smoke_tester.run_stage_smoke_test(tmp_path, "run-fail1234", stage_id="st-2")
    assert res.passed is False
    assert "missing DATABASE_URL" in res.logs_excerpt
    assert res.torn_down is True
    assert torn_down_calls == [True]


async def test_programme_smoke_test_endpoint_updates_stage_gates(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    prog = (
        await client.post(
            "/programmes",
            json={
                "name": "NEXUS K3",
                "description": "Smoke test integration",
                "stages": [{"stage_number": 1, "title": "Foundation", "goal": "Boot API"}],
            },
        )
    ).json()
    prog_id = prog["id"]
    stage_id = prog["stages"][0]["id"]

    from factory.api.routers import programmes as prog_router

    monkeypatch.setattr(
        prog_router,
        "run_stage_smoke_test",
        lambda *args, **kwargs: smoke_tester.SmokeTestResult(
            passed=True,
            stage_id=stage_id,
            compose_project="aifactory-app-smoke",
            health_url="http://localhost:18080/health",
            http_status=200,
            duration_seconds=3.2,
            services_started=2,
            message="Live smoke test passed: HTTP 200.",
            torn_down=True,
        ),
    )

    resp = await client.post(
        f"/programmes/{prog_id}/stages/{stage_id}/smoke-test",
        json={"health_path": "/health", "timeout_seconds": 30},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["passed"] is True
    assert body["http_status"] == 200

    detail = (await client.get(f"/programmes/{prog_id}")).json()
    checks = detail["stages"][0]["gate_checks"]
    assert checks["tests_passed"] is True
    assert checks["artifacts_verified"] is True
    assert checks["human_approved"] is False
