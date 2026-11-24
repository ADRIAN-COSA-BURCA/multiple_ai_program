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


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["builtin", "admin_only", "api_key"])
async def test_auth_templates_pass_pytest_in_isolated_runner(mode: str):
    """Render every FastAPI auth mode and execute its generated test suite in the runner."""
    from factory.runner_service import execute_snapshot_tests

    agent = AuthAgent(FakeLLMClient())
    ctx = AgentContext(
        run_id="r-int",
        task_id="t-int",
        project_name=f"auth-{mode}-app",
        prompt=f"Build a FastAPI app with {mode} auth",
        task_title="Design authentication",
        prior_artifacts={
            "architecture": (
                "# Architecture\n\n## Tech Stack\n- Python 3.12\n- FastAPI\n\n"
                f"## Authentication\n**Auth mode:** `{mode}`\n"
            )
        },
    )
    result = await agent.run(ctx)
    files: dict[str, str] = {a.path: a.content for a in result.artifacts if a.path.endswith(".py")}
    files["app/__init__.py"] = ""
    files["tests/__init__.py"] = ""

    if mode == "builtin":
        files["app/database.py"] = (
            "from sqlalchemy import create_engine\n"
            "from sqlalchemy.orm import DeclarativeBase, sessionmaker\n"
            "class Base(DeclarativeBase):\n"
            "    pass\n"
            "engine = create_engine('sqlite:///:memory:')\n"
            "SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)\n"
            "def get_db():\n"
            "    db = SessionLocal()\n"
            "    try:\n"
            "        yield db\n"
            "    finally:\n"
            "        db.close()\n"
        )
        files["app/main.py"] = (
            "from fastapi import FastAPI\n"
            "import app.auth.models  # noqa: F401\n"
            "from app.auth import router as auth_router\n"
            "app = FastAPI()\n"
            "app.include_router(auth_router)\n"
        )
    elif mode == "admin_only":
        files["app/main.py"] = (
            "from fastapi import Depends, FastAPI\n"
            "from app.auth import get_current_admin, router as auth_router\n"
            "app = FastAPI()\n"
            "app.include_router(auth_router)\n"
            "@app.get('/admin/secret')\n"
            "def secret(_admin: str = Depends(get_current_admin)):\n"
            "    return {'ok': True}\n"
        )
    else:
        files["app/main.py"] = (
            "from fastapi import Depends, FastAPI\n"
            "from app.auth import require_api_key\n"
            "app = FastAPI()\n"
            "@app.get('/api/protected')\n"
            "def protected(client: str = Depends(require_api_key)):\n"
            "    return {'client': client}\n"
        )

    res = execute_snapshot_tests(files, timeout_seconds=30, isolated_flag=True)
    assert res.passed, f"{mode} auth tests failed:\n{res.stdout}\n{res.stderr}"
    assert res.passed_count >= 2


def test_downstream_agents_include_auth_spec_in_prompts():
    from factory.agents.backend import BackendAgent
    from factory.agents.frontend import FrontendAgent
    from factory.agents.security import SecurityReviewerAgent
    from factory.agents.tech_lead import TechLeadAgent

    llm = FakeLLMClient()
    marker = "UNIQUE_AUTH_INTEGRATION_CONTRACT_MARKER"
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="demo",
        prompt="Build an authenticated FastAPI app",
        task_title="Task",
        prior_artifacts={
            "prd": "# PRD",
            "architecture": "# Architecture\n\n## Authentication\n**Auth mode:** `builtin`\n",
            "auth_spec": f"# Auth Spec\n{marker}\n",
            "tasks": "# Tasks",
            "backend_notes": "# Backend",
        },
    )
    for agent_cls in (TechLeadAgent, BackendAgent, FrontendAgent, SecurityReviewerAgent):
        prompt_text = agent_cls(llm).build_user_prompt(ctx)
        assert marker in prompt_text, f"{agent_cls.__name__} omitted auth_spec from user prompt"
