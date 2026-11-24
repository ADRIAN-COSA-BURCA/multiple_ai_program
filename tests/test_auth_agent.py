import pytest

from factory.agents.auth import AuthAgent, AuthOutput
from factory.agents.base import AgentContext
from factory.llm import FakeLLMClient


@pytest.mark.asyncio
async def test_auth_agent_none_mode_emits_spec_only_with_zero_llm_calls():
    llm = FakeLLMClient()
    agent = AuthAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="static-site",
        prompt="Create a static portfolio",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": "# Architecture\n\n## Authentication\n**Auth mode:** `none`\n"
        },
    )
    result = await agent.run(ctx)
    assert len(llm.calls) == 0
    assert len(result.artifacts) == 1
    assert result.artifacts[0].path == "docs/auth_spec.md"
    assert "**Auth Mode:** `none`" in result.artifacts[0].content


@pytest.mark.asyncio
async def test_auth_agent_managed_mode_emits_spec_only_with_zero_llm_calls():
    llm = FakeLLMClient()
    agent = AuthAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="mobile-app",
        prompt="Create an Android app",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": (
                "# Architecture\n\n## Authentication\n"
                "**Auth mode:** `managed`\n**Auth provider:** `Firebase Auth`\n"
            )
        },
    )
    result = await agent.run(ctx)
    assert len(llm.calls) == 0
    assert len(result.artifacts) == 1
    assert result.artifacts[0].path == "docs/auth_spec.md"
    assert "**Auth Mode:** `managed`" in result.artifacts[0].content
    assert "Firebase Auth" in result.artifacts[0].content


@pytest.mark.asyncio
async def test_auth_agent_builtin_mode_emits_templates_for_fastapi():
    llm = FakeLLMClient()
    agent = AuthAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="fullstack-app",
        prompt="Build a SaaS in FastAPI with Postgres",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": (
                "# Architecture\n\n## Tech Stack\n- Python 3.12\n- FastAPI\n\n"
                "## Authentication\n**Auth mode:** `builtin`\n"
            )
        },
    )
    result = await agent.run(ctx)
    paths = {a.path for a in result.artifacts}
    assert "docs/auth_spec.md" in paths
    assert "app/auth/__init__.py" in paths
    assert "app/auth/config.py" in paths
    assert "app/auth/models.py" in paths
    assert "app/auth/router.py" in paths
    assert "tests/test_auth_flow.py" in paths
    assert "tests/test_auth_security.py" in paths


@pytest.mark.asyncio
async def test_auth_agent_admin_only_mode_emits_templates_for_fastapi():
    llm = FakeLLMClient()
    agent = AuthAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="admin-app",
        prompt="Build a FastAPI service without db",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": (
                "# Architecture\n\n## Tech Stack\n- Python 3.12\n- FastAPI\n\n"
                "## Authentication\n**Auth mode:** `admin_only`\n"
            )
        },
    )
    result = await agent.run(ctx)
    paths = {a.path for a in result.artifacts}
    assert "docs/auth_spec.md" in paths
    assert "app/auth/__init__.py" in paths
    assert "app/auth/config.py" in paths
    assert "app/auth/router.py" in paths
    assert "tests/test_auth_flow.py" in paths


@pytest.mark.asyncio
async def test_auth_agent_api_key_mode_emits_templates_for_fastapi():
    llm = FakeLLMClient()
    agent = AuthAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="api-service",
        prompt="Build a FastAPI microservice",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": (
                "# Architecture\n\n## Tech Stack\n- Python 3.12\n- FastAPI\n\n"
                "## Authentication\n**Auth mode:** `api_key`\n"
            )
        },
    )
    result = await agent.run(ctx)
    paths = {a.path for a in result.artifacts}
    assert "docs/auth_spec.md" in paths
    assert "app/auth/__init__.py" in paths
    assert "app/auth/config.py" in paths
    assert "app/auth/keys.py" in paths
    assert "app/auth/dependencies.py" in paths
    assert "tests/test_auth_flow.py" in paths


def test_auth_output_validates_path_prefixes():
    from factory.agents.base import ArtifactSpec
    from factory.schemas.common import ArtifactType

    # Valid paths pass
    out = AuthOutput(
        auth_spec_md="# Auth",
        auth_artifacts=[
            ArtifactSpec(
                name="auth_init",
                path="app/auth/__init__.py",
                artifact_type=ArtifactType.CODE,
                content="",
            ),
            ArtifactSpec(
                name="auth_test",
                path="tests/test_auth_flow.py",
                artifact_type=ArtifactType.CODE,
                content="",
            ),
        ],
    )
    assert len(out.auth_artifacts) == 2

    # Forbidden path raises ValueError
    with pytest.raises(ValueError, match="not permitted to write 'app/main.py'"):
        AuthOutput(
            auth_spec_md="# Auth",
            auth_artifacts=[
                ArtifactSpec(
                    name="main",
                    path="app/main.py",
                    artifact_type=ArtifactType.CODE,
                    content="",
                ),
            ],
        )
