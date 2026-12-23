"""Upgrade K3 — One-Click Stage Smoke-Test Verifier.

Boots a generated stage's `docker-compose.yml` in an isolated `smoke-*` compose
namespace via `docker_env.py`, probes the live HTTP health endpoint, captures
container logs on failure, and ALWAYS tears down (`docker compose down --volumes`)
in a `finally:` block unless `keep_running=True`.
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from pathlib import Path

from pydantic import BaseModel

from factory.tools.docker_env import (
    check_docker_available,
    compose_project_name,
    get_environment_logs,
    get_environment_status,
    resolve_project_dir,
    start_environment,
    stop_environment,
)


class SmokeTestResult(BaseModel):
    passed: bool
    stage_id: str | None = None
    compose_project: str = ""
    health_url: str | None = None
    http_status: int | None = None
    duration_seconds: float = 0.0
    services_started: int = 0
    message: str = ""
    logs_excerpt: str = ""
    torn_down: bool = False


def _probe_http(url: str, timeout: float = 4.0) -> tuple[bool, int | None, str]:
    try:
        req = urllib.request.Request(url, method="GET")  # noqa: S310 - controlled localhost URL
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            code = int(getattr(resp, "status", 200))
            return (200 <= code < 400), code, ""
    except urllib.error.HTTPError as exc:
        return False, int(exc.code), f"HTTP {exc.code}"
    except Exception as exc:
        return False, None, str(exc)


def _candidate_probe_urls(primary_url: str, health_path: str) -> list[str]:
    base = primary_url.rstrip("/")
    path = "/" + health_path.lstrip("/") if health_path else "/health"
    hosts = [base]
    if "://localhost:" in base:
        hosts.append(base.replace("://localhost:", "://host.docker.internal:"))
    elif "://127.0.0.1:" in base:
        hosts.append(base.replace("://127.0.0.1:", "://host.docker.internal:"))

    urls: list[str] = []
    for h in hosts:
        urls.append(f"{h}{path}")
        if path != "/":
            urls.append(f"{h}/")
    return list(dict.fromkeys(urls))


def run_stage_smoke_test(
    workspace_root: Path,
    run_id: str,
    *,
    stage_id: str | None = None,
    health_path: str = "/health",
    timeout_seconds: int = 45,
    keep_running: bool = False,
) -> SmokeTestResult:
    """Boot stage compose stack, probe HTTP health, capture logs, and tear down cleanly."""
    t0 = time.monotonic()
    smoke_id = f"smoke-{run_id[:10]}"
    proj_name = compose_project_name(smoke_id)

    project_dir = resolve_project_dir(workspace_root)
    has_compose = any(
        (project_dir / name).is_file()
        for name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
    )
    if not has_compose:
        return SmokeTestResult(
            passed=False,
            stage_id=stage_id,
            compose_project=proj_name,
            duration_seconds=round(time.monotonic() - t0, 2),
            message="No docker-compose.yml found in stage workspace; smoke test skipped.",
            torn_down=True,
        )

    docker_ok, docker_err = check_docker_available()
    if not docker_ok:
        return SmokeTestResult(
            passed=False,
            stage_id=stage_id,
            compose_project=proj_name,
            duration_seconds=round(time.monotonic() - t0, 2),
            message=f"Docker Desktop unavailable: {docker_err}",
            torn_down=True,
        )

    started = False
    passed = False
    probed_url: str | None = None
    last_http_status: int | None = None
    last_err = ""
    services_started = 0
    logs_excerpt = ""
    message = ""
    torn_down = False

    try:
        up_res = start_environment(workspace_root, smoke_id, rebuild=True)
        started = True
        status = up_res.status or get_environment_status(workspace_root, smoke_id)
        services_started = len(status.services)

        if not up_res.success:
            message = up_res.message or "docker compose up failed."
            logs_excerpt = (up_res.output or "")[-3000:]
        elif not status.primary_url:
            # No HTTP port published (e.g., worker/DB-only stage) -> pass if all services up
            passed = status.running or services_started > 0
            message = (
                f"Compose stack booted ({services_started} service(s)); no HTTP port exposed."
                if passed
                else "Compose stack started but no running services were detected."
            )
        else:
            candidates = _candidate_probe_urls(status.primary_url, health_path)
            deadline = time.monotonic() + max(5, min(timeout_seconds, 180))
            while time.monotonic() < deadline:
                for url in candidates:
                    ok, code, err = _probe_http(url, timeout=3.0)
                    probed_url = url
                    last_http_status = code
                    if ok:
                        passed = True
                        message = f"Live smoke test passed: {url} returned HTTP {code}."
                        break
                    last_err = err
                if passed:
                    break
                time.sleep(2.0)

            if not passed:
                message = (
                    f"Health probe timed out after {timeout_seconds}s "
                    f"(last: {probed_url} -> {last_http_status or last_err})."
                )

        if not passed and not logs_excerpt:
            logs_excerpt = get_environment_logs(workspace_root, smoke_id, tail=120)[-3000:]
    finally:
        if started and not keep_running:
            down_res = stop_environment(workspace_root, smoke_id, remove_volumes=True)
            torn_down = down_res.success
        elif not started:
            torn_down = True

    return SmokeTestResult(
        passed=passed,
        stage_id=stage_id,
        compose_project=proj_name,
        health_url=probed_url,
        http_status=last_http_status,
        duration_seconds=round(time.monotonic() - t0, 2),
        services_started=services_started,
        message=message,
        logs_excerpt=logs_excerpt,
        torn_down=torn_down,
    )
