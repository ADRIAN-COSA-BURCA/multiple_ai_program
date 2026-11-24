"""Docker Desktop environment manager for generated and ingested workspaces.

Uses the mounted host Docker socket (Docker-out-of-Docker) to build, launch,
inspect, stream logs, and tear down sibling containers directly on the user's
local Docker Desktop — with automatic conflict-free host port allocation.
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

_RESERVED_HOST_PORTS = {80, 443, 3000, 3306, 3307, 5432, 6379, 8000, 8090}
_ENV_LINE_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
_PLACEHOLDER_VALUES = {
    "",
    "change_me",
    "changeme",
    "your_secret_here",
    "secret",
    "replace_me",
    "todo",
}


class DockerServiceInfo(BaseModel):
    name: str
    service: str = ""
    state: str = "unknown"
    status: str = ""
    ports: list[str] = Field(default_factory=list)
    urls: list[str] = Field(default_factory=list)


class DockerEnvironmentStatus(BaseModel):
    run_id: str
    project_dir: str
    compose_project: str
    docker_available: bool
    docker_error: str | None = None
    has_dockerfile: bool = False
    has_compose: bool = False
    has_env: bool = False
    running: bool = False
    primary_url: str | None = None
    app_port: int | None = None
    db_port: int | None = None
    services: list[DockerServiceInfo] = Field(default_factory=list)


class DockerActionResult(BaseModel):
    success: bool
    message: str
    output: str = ""
    status: DockerEnvironmentStatus


def compose_project_name(run_id: str) -> str:
    """Deterministic, Docker-safe project name so each app is isolated in Docker Desktop."""
    clean = re.sub(r"[^a-z0-9]", "", run_id.lower())[:12] or "app"
    return f"aifactory-app-{clean}"


def resolve_project_dir(workspace_root: Path) -> Path:
    """Use ``work/`` when an ingested project has applied fixes, else workspace root."""
    work = workspace_root / "work"
    if work.is_dir() and any(work.iterdir()):
        return work
    return workspace_root


def check_docker_available() -> tuple[bool, str | None]:
    """Check whether the Docker CLI and Docker Desktop daemon are reachable."""
    if not shutil.which("docker"):
        return False, "Docker CLI is not installed in the API container."
    try:
        proc = subprocess.run(  # noqa: S603 - fixed docker binary
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except Exception as exc:
        return False, f"Could not reach Docker daemon: {exc}"
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip() or "Docker daemon is not running."
        return False, err[:400]
    return True, None


def _active_docker_host_ports() -> set[int]:
    """Query Docker for currently published host TCP ports to avoid collisions."""
    ports: set[int] = set()
    if not shutil.which("docker"):
        return ports
    try:
        proc = subprocess.run(  # noqa: S603 - fixed docker binary
            ["docker", "ps", "--format", "{{.Ports}}"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if proc.returncode == 0:
            for match in re.finditer(r":(\d+)->", proc.stdout):
                ports.add(int(match.group(1)))
    except Exception:
        pass
    return ports


def find_free_port(
    start: int = 8081, end: int = 8199, *, extra_used: set[int] | None = None
) -> int:
    """Find an available host port not claimed by Docker containers or local sockets."""
    used = set(_RESERVED_HOST_PORTS) | _active_docker_host_ports() | (extra_used or set())
    for port in range(start, end + 1):
        if port in used:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start


def _read_env_dict(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _ENV_LINE_RE.match(line)
        if m:
            values[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return values


def prepare_env_file(
    project_dir: Path,
    *,
    app_port: int | None = None,
    db_port: int | None = None,
) -> tuple[int, int]:
    """Ensure a ready-to-run ``.env`` exists with conflict-free APP_PORT / DB_PORT & secrets."""
    env_path = project_dir / ".env"
    example_path = project_dir / ".env.example"

    existing = _read_env_dict(env_path)
    template_lines: list[str] = []
    if env_path.is_file():
        template_lines = env_path.read_text(encoding="utf-8", errors="replace").splitlines()
    elif example_path.is_file():
        template_lines = example_path.read_text(encoding="utf-8", errors="replace").splitlines()

    chosen_app_port = app_port
    if chosen_app_port is None:
        raw_app = existing.get("APP_PORT", "")
        chosen_app_port = int(raw_app) if raw_app.isdigit() else find_free_port(8081, 8199)

    chosen_db_port = db_port
    if chosen_db_port is None:
        raw_db = existing.get("DB_PORT", "")
        chosen_db_port = (
            int(raw_db)
            if raw_db.isdigit()
            else find_free_port(3308, 3399, extra_used={chosen_app_port})
        )

    out_lines: list[str] = []
    seen_keys: set[str] = set()
    for line in template_lines:
        m = _ENV_LINE_RE.match(line)
        if not m:
            out_lines.append(line)
            continue
        key = m.group(1)
        val = m.group(2).strip()
        seen_keys.add(key)

        if key == "APP_PORT":
            out_lines.append(f"APP_PORT={chosen_app_port}")
        elif key == "DB_PORT":
            out_lines.append(f"DB_PORT={chosen_db_port}")
        else:
            clean_val = val.strip('"').strip("'").lower()
            if (
                any(tok in key.upper() for tok in ("SECRET", "KEY", "TOKEN", "PASSWORD"))
                and clean_val in _PLACEHOLDER_VALUES
            ):
                out_lines.append(f"{key}={secrets.token_hex(16)}")
            else:
                out_lines.append(line)

    if "APP_PORT" not in seen_keys:
        out_lines.append(f"APP_PORT={chosen_app_port}")
    if "DB_PORT" not in seen_keys:
        out_lines.append(f"DB_PORT={chosen_db_port}")

    env_path.write_text("\n".join(out_lines).rstrip() + "\n", encoding="utf-8")
    return chosen_app_port, chosen_db_port


def _parse_compose_ps(raw_stdout: str) -> list[DockerServiceInfo]:
    """Parse ``docker compose ps --format json`` (supports NDJSON or JSON array)."""
    text = raw_stdout.strip()
    if not text:
        return []

    records: list[dict[str, Any]] = []
    if text.startswith("["):
        try:
            loaded = json.loads(text)
            if isinstance(loaded, list):
                records = [r for r in loaded if isinstance(r, dict)]
        except json.JSONDecodeError:
            return []
    else:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    records.append(obj)
            except json.JSONDecodeError:
                continue

    services: list[DockerServiceInfo] = []
    for rec in records:
        ports: list[str] = []
        urls: list[str] = []
        publishers = rec.get("Publishers") or []
        if isinstance(publishers, list):
            for pub in publishers:
                if not isinstance(pub, dict):
                    continue
                pub_port = pub.get("PublishedPort")
                target_port = pub.get("TargetPort")
                if pub_port:
                    ports.append(f"{pub_port}->{target_port}")
                    if target_port not in {3306, 5432, 6379, 27017}:
                        url = f"http://localhost:{pub_port}"
                        if url not in urls:
                            urls.append(url)
        elif isinstance(rec.get("Ports"), str) and rec["Ports"]:
            raw_ports = rec["Ports"]
            ports.append(raw_ports)
            for match in re.finditer(r":(\d+)->(\d+)", raw_ports):
                pub_p, tgt_p = int(match.group(1)), int(match.group(2))
                if tgt_p not in {3306, 5432, 6379, 27017}:
                    url = f"http://localhost:{pub_p}"
                    if url not in urls:
                        urls.append(url)

        services.append(
            DockerServiceInfo(
                name=str(rec.get("Name") or rec.get("Service") or "service"),
                service=str(rec.get("Service") or ""),
                state=str(rec.get("State") or "unknown").lower(),
                status=str(rec.get("Status") or ""),
                ports=ports,
                urls=urls,
            )
        )
    return services


def _find_compose_file(project_dir: Path) -> Path | None:
    for name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        candidate = project_dir / name
        if candidate.is_file():
            return candidate.resolve()
    return None


def get_environment_status(workspace_root: Path, run_id: str) -> DockerEnvironmentStatus:
    """Inspect files and live Docker Desktop container status for a workspace."""
    project_dir = resolve_project_dir(workspace_root)
    proj = compose_project_name(run_id)
    compose_file = _find_compose_file(project_dir)
    has_dockerfile = (project_dir / "Dockerfile").is_file() or any(
        project_dir.glob("*/Dockerfile")
    )
    env_vals = _read_env_dict(project_dir / ".env")
    app_port = int(env_vals["APP_PORT"]) if env_vals.get("APP_PORT", "").isdigit() else None
    db_port = int(env_vals["DB_PORT"]) if env_vals.get("DB_PORT", "").isdigit() else None

    docker_ok, docker_err = check_docker_available()
    services: list[DockerServiceInfo] = []
    if docker_ok and compose_file is not None:
        try:
            proc = subprocess.run(  # noqa: S603 - fixed docker binary
                [
                    "docker",
                    "compose",
                    "-p",
                    proj,
                    "-f",
                    str(compose_file),
                    "ps",
                    "--all",
                    "--format",
                    "json",
                ],
                cwd=str(project_dir),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if proc.returncode == 0:
                services = _parse_compose_ps(proc.stdout)
        except Exception:
            pass

    running = any(s.state == "running" for s in services)
    primary_url: str | None = None
    for svc in services:
        if svc.state == "running" and svc.urls:
            primary_url = svc.urls[0]
            break

    return DockerEnvironmentStatus(
        run_id=run_id,
        project_dir=str(project_dir),
        compose_project=proj,
        docker_available=docker_ok,
        docker_error=docker_err,
        has_dockerfile=has_dockerfile,
        has_compose=compose_file is not None,
        has_env=(project_dir / ".env").is_file(),
        running=running,
        primary_url=primary_url,
        app_port=app_port,
        db_port=db_port,
        services=services,
    )


def start_environment(
    workspace_root: Path,
    run_id: str,
    *,
    rebuild: bool = True,
    app_port: int | None = None,
    db_port: int | None = None,
) -> DockerActionResult:
    """Build and start the workspace's Docker Compose stack on Docker Desktop."""
    project_dir = resolve_project_dir(workspace_root)
    compose_file = _find_compose_file(project_dir)
    if compose_file is None:
        status = get_environment_status(workspace_root, run_id)
        return DockerActionResult(
            success=False,
            message=(
                "No docker-compose.yml found in this workspace yet. "
                "Click 'Generate Docker Files (DevOps AI)' first."
            ),
            status=status,
        )

    docker_ok, docker_err = check_docker_available()
    if not docker_ok:
        status = get_environment_status(workspace_root, run_id)
        return DockerActionResult(
            success=False,
            message=f"Docker Desktop is unavailable: {docker_err}",
            status=status,
        )

    chosen_app, chosen_db = prepare_env_file(project_dir, app_port=app_port, db_port=db_port)
    proj = compose_project_name(run_id)
    cmd = ["docker", "compose", "-p", proj, "-f", str(compose_file), "up", "-d"]
    if rebuild:
        cmd.append("--build")

    try:
        proc = subprocess.run(  # noqa: S603 - fixed docker binary
            cmd,
            cwd=str(project_dir),
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
    except subprocess.TimeoutExpired:
        status = get_environment_status(workspace_root, run_id)
        return DockerActionResult(
            success=False,
            message="Docker build/launch timed out after 5 minutes.",
            status=status,
        )

    combined = (proc.stdout + "\n" + proc.stderr).strip()[-4000:]
    status = get_environment_status(workspace_root, run_id)
    if proc.returncode != 0:
        return DockerActionResult(
            success=False,
            message=f"docker compose up failed (exit {proc.returncode}). See output/logs below.",
            output=combined,
            status=status,
        )

    url_note = f" Live at {status.primary_url}" if status.primary_url else ""
    return DockerActionResult(
        success=True,
        message=(
            f"Docker Desktop environment started (APP_PORT={chosen_app}, DB_PORT={chosen_db})."
            f"{url_note}"
        ),
        output=combined,
        status=status,
    )


def stop_environment(
    workspace_root: Path,
    run_id: str,
    *,
    remove_volumes: bool = False,
) -> DockerActionResult:
    """Stop and remove the workspace's Docker Desktop containers."""
    project_dir = resolve_project_dir(workspace_root)
    compose_file = _find_compose_file(project_dir)
    proj = compose_project_name(run_id)

    docker_ok, docker_err = check_docker_available()
    if not docker_ok:
        status = get_environment_status(workspace_root, run_id)
        return DockerActionResult(
            success=False,
            message=f"Docker Desktop is unavailable: {docker_err}",
            status=status,
        )

    cmd = ["docker", "compose", "-p", proj]
    if compose_file is not None:
        cmd.extend(["-f", str(compose_file)])
    cmd.append("down")
    if remove_volumes:
        cmd.append("--volumes")

    proc = subprocess.run(  # noqa: S603 - fixed docker binary
        cmd,
        cwd=str(project_dir),
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    combined = (proc.stdout + "\n" + proc.stderr).strip()[-4000:]
    status = get_environment_status(workspace_root, run_id)
    if proc.returncode != 0:
        return DockerActionResult(
            success=False,
            message=f"docker compose down failed (exit {proc.returncode}).",
            output=combined,
            status=status,
        )
    return DockerActionResult(
        success=True,
        message="Docker Desktop environment stopped cleanly.",
        output=combined,
        status=status,
    )


def get_environment_logs(workspace_root: Path, run_id: str, *, tail: int = 200) -> str:
    """Fetch recent logs from all services in the workspace's Docker Compose project."""
    project_dir = resolve_project_dir(workspace_root)
    compose_file = _find_compose_file(project_dir)
    proj = compose_project_name(run_id)
    docker_ok, docker_err = check_docker_available()
    if not docker_ok:
        return f"[Docker Desktop unavailable: {docker_err}]"

    cmd = ["docker", "compose", "-p", proj]
    if compose_file is not None:
        cmd.extend(["-f", str(compose_file)])
    cmd.extend(["logs", "--tail", str(max(10, min(tail, 1000))), "--no-color"])

    proc = subprocess.run(  # noqa: S603 - fixed docker binary
        cmd,
        cwd=str(project_dir),
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    return (proc.stdout or proc.stderr or "(no container logs yet)").strip()
