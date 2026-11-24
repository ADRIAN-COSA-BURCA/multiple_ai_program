"""Tests for the Turnkey Docker Desktop Environment (DevOpsAgent + docker_env manager + API)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from factory.agents.backend import GeneratedFile
from factory.agents.devops import DevOpsAgent, DevOpsOutput
from factory.api.deps import get_llm_client
from factory.api.main import app
from factory.config import Settings, get_settings
from factory.db.models import Run
from factory.db.session import get_session
from factory.llm.base import LLMUsage
from factory.llm.fake import FakeLLMClient
from factory.tools.docker_env import (
    _parse_compose_ps,
    compose_project_name,
    prepare_env_file,
    resolve_project_dir,
    start_environment,
    stop_environment,
)


def test_compose_project_name_is_clean_and_isolated() -> None:
    name = compose_project_name("550e8400-e29b-41d4-a716-446655440000")
    assert name == "aifactory-app-550e8400e29b"
    assert name.islower()


def test_prepare_env_file_replaces_placeholders_and_sets_ports(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text(
        "APP_PORT=8000\nDB_PASSWORD=change_me\nJWT_SECRET=secret\nAPP_NAME=MyShop\n",
        encoding="utf-8",
    )
    app_port, db_port = prepare_env_file(tmp_path, app_port=8085, db_port=3312)
    assert app_port == 8085
    assert db_port == 3312

    env_text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "APP_PORT=8085" in env_text
    assert "DB_PORT=3312" in env_text
    assert "APP_NAME=MyShop" in env_text
    assert "DB_PASSWORD=change_me" not in env_text
    assert "JWT_SECRET=secret" not in env_text


def test_parse_compose_ps_extracts_live_urls_and_skips_db_ports() -> None:
    sample = (
        '{"Name":"aifactory-app-1-web-1","Service":"web","State":"running",'
        '"Status":"Up 10 seconds","Publishers":[{"PublishedPort":8085,"TargetPort":80}]}\n'
        '{"Name":"aifactory-app-1-db-1","Service":"db","State":"running",'
        '"Status":"Up 12s (healthy)","Publishers":[{"PublishedPort":3310,"TargetPort":3306}]}\n'
    )
    services = _parse_compose_ps(sample)
    assert len(services) == 2
    assert services[0].urls == ["http://localhost:8085"]
    assert services[1].urls == []


def test_resolve_project_dir_prefers_work_when_present(tmp_path: Path) -> None:
    assert resolve_project_dir(tmp_path) == tmp_path
    work = tmp_path / "work"
    work.mkdir()
    (work / "index.php").write_text("<?php echo 'hi';", encoding="utf-8")
    assert resolve_project_dir(tmp_path) == work


def test_start_environment_requires_compose_file(tmp_path: Path) -> None:
    res = start_environment(tmp_path, "run-123")
    assert res.success is False
    assert "docker-compose.yml" in res.message


def test_start_and_stop_environment_with_mocked_docker(tmp_path: Path) -> None:
    (tmp_path / "Dockerfile").write_text("FROM nginx:1.27-alpine\n", encoding="utf-8")
    (tmp_path / "docker-compose.yml").write_text(
        "services:\n  web:\n    build: .\n    ports:\n      - '127.0.0.1:${APP_PORT:-8085}:80'\n",
        encoding="utf-8",
    )

    ps_json = (
        '{"Name":"aifactory-app-abc-web-1","Service":"web","State":"running",'
        '"Status":"Up 2 seconds","Publishers":[{"PublishedPort":8085,"TargetPort":80}]}'
    )

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        if "info" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout="27.3.1\n", stderr="")
        if "ps" in cmd and "--format" in cmd and "json" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout=ps_json, stderr="")
        if "up" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout="Container started", stderr="")
        if "down" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout="Container removed", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    with (
        patch("factory.tools.docker_env.shutil.which", return_value="/usr/local/bin/docker"),
        patch("factory.tools.docker_env.subprocess.run", side_effect=fake_run),
    ):
        up_res = start_environment(tmp_path, "abc12345", app_port=8085, db_port=3315)
        assert up_res.success is True
        assert up_res.status.running is True
        assert up_res.status.primary_url == "http://localhost:8085"

        down_res = stop_environment(tmp_path, "abc12345", remove_volumes=True)
        assert down_res.success is True


@pytest.mark.asyncio
async def test_devops_agent_and_docker_api_endpoints(
    db_session: AsyncSession, tmp_path: Path
) -> None:
    run = Run(
        project_name="php-shop",
        prompt="Build a PHP 8.3 and MySQL shop.",
        mode="build_new",
        status="completed",
    )
    db_session.add(run)
    await db_session.commit()
    await db_session.refresh(run)

    ws = tmp_path / run.id
    ws.mkdir(parents=True)
    (ws / "index.php").write_text("<?php echo 'Hello Shop';", encoding="utf-8")

    fake_llm = FakeLLMClient(
        [
            DevOpsOutput(
                summary="Generated turnkey PHP 8.3 + MySQL Docker Desktop setup.",
                stack_detected="PHP 8.3 + MySQL",
                primary_service="web",
                internal_port=80,
                needs_database=True,
                files=[
                    GeneratedFile(
                        path="Dockerfile",
                        content="FROM php:8.3-apache\nCOPY . /var/www/html\nEXPOSE 80\n",
                    ),
                    GeneratedFile(
                        path="docker-compose.yml",
                        content=(
                            "services:\n  web:\n    build: .\n    ports:\n"
                            "      - '127.0.0.1:${APP_PORT:-8085}:80'\n"
                        ),
                    ),
                    GeneratedFile(path=".dockerignore", content=".git\n.env\n"),
                    GeneratedFile(
                        path=".env.example", content="APP_PORT=8085\nDB_PASS=change_me\n"
                    ),
                ],
                run_instructions="docker compose up -d --build",
            )
        ]
    )

    async def override_db():
        yield db_session

    app.dependency_overrides[get_session] = override_db
    app.dependency_overrides[get_llm_client] = lambda: fake_llm
    app.dependency_overrides[get_settings] = lambda: Settings(workspaces_dir=str(tmp_path))

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            overview = await client.get("/docker/status")
            assert overview.status_code == 200
            assert len(overview.json()["environments"]) == 1

            prep = await client.post(f"/docker/{run.id}/prepare", json={})
            assert prep.status_code == 200
            body = prep.json()
            assert "Dockerfile" in body["generated_files"]
            assert "docker-compose.yml" in body["generated_files"]
            assert (ws / "Dockerfile").is_file()
            assert (ws / "docker-compose.yml").is_file()
            assert (ws / ".env").is_file()
            assert "DEVOPS" in fake_llm.calls[0][0].content.upper()

            status = await client.get(f"/docker/{run.id}/status")
            assert status.status_code == 200
            assert status.json()["has_compose"] is True
            assert status.json()["has_dockerfile"] is True
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(get_llm_client, None)
        app.dependency_overrides.pop(get_settings, None)


def test_devops_agent_rejects_empty_files() -> None:
    agent = DevOpsAgent(FakeLLMClient())
    with pytest.raises(ValueError, match="no Docker configuration files"):
        agent.to_result(DevOpsOutput(summary="empty", files=[]), usage=LLMUsage())
