import pytest

from factory.agents import (
    AgentContext,
    ArchitectAgent,
    BackendAgent,
    ProductManagerAgent,
    TechLeadAgent,
)
from factory.agents.backend import MAX_FILES, BackendOutput, GeneratedFile, artifact_type_for
from factory.config import Settings
from factory.llm import FakeLLMClient, LLMError, LLMUsage, create_llm_client
from factory.llm.demo import DEMO_RESPONSES
from factory.pipelines import build_registry
from factory.schemas import AgentRole, ArtifactType


def _ctx(**prior: str) -> AgentContext:
    return AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="todo-api",
        prompt="Build a todo API",
        task_title="Do the work",
        prior_artifacts=prior,
    )


async def test_each_agent_renders_its_document():
    llm = create_llm_client(Settings(llm_provider="fake"))

    prd = await ProductManagerAgent(llm).run(_ctx())
    assert [a.path for a in prd.artifacts] == ["docs/prd.md"]
    assert "## Functional Requirements\n1. POST /todos" in prd.artifacts[0].content
    assert "As a user, I want to add a todo" in prd.artifacts[0].content

    arch = await ArchitectAgent(llm).run(_ctx(prd=prd.artifacts[0].content))
    assert [a.path for a in arch.artifacts] == ["docs/architecture.md"]
    assert "| `POST` | `/todos` | Create a todo |" in arch.artifacts[0].content

    plan = await TechLeadAgent(llm).run(_ctx())
    assert [a.path for a in plan.artifacts] == ["docs/tasks.md"]
    assert "## T1: Implement the Todo API" in plan.artifacts[0].content

    code = await BackendAgent(llm).run(_ctx())
    by_path = {a.path: a for a in code.artifacts}
    assert by_path["app/main.py"].artifact_type is ArtifactType.CODE
    assert by_path["README.md"].artifact_type is ArtifactType.MARKDOWN
    assert "`app/main.py`" in by_path["docs/backend.md"].content
    assert "uvicorn app.main:app" in by_path["docs/backend.md"].content


async def test_agents_receive_earlier_documents_in_their_prompt():
    llm = create_llm_client(Settings(llm_provider="fake"))
    await BackendAgent(llm).run(
        _ctx(prd="PRD-MARKER", architecture="ARCH-MARKER", tasks="TASKS-MARKER")
    )
    system, user = llm.calls[0]
    assert system.role == "system"
    assert "Backend Engineer" in system.content
    for marker in ("Build a todo API", "PRD-MARKER", "ARCH-MARKER", "TASKS-MARKER"):
        assert marker in user.content


def _backend_output(*paths: str) -> BackendOutput:
    return BackendOutput(
        summary="s",
        files=[GeneratedFile(path=p, content="x") for p in paths],
        run_instructions="run",
    )


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["app/main.py", "./APP/main.py"],
        ["docs/prd.md"],
        [f"f{i}.py" for i in range(MAX_FILES + 1)],
    ],
    ids=["no-files", "duplicate-path", "reserved-docs", "too-many"],
)
def test_backend_agent_rejects_bad_file_sets(paths):
    agent = BackendAgent(FakeLLMClient())
    with pytest.raises(ValueError):
        agent.to_result(_backend_output(*paths), LLMUsage())


def test_backend_normalises_paths_and_types():
    agent = BackendAgent(FakeLLMClient())
    result = agent.to_result(_backend_output(".\\src\\app.py", "data.json", "logo.bin"), LLMUsage())
    assert [a.path for a in result.artifacts[:3]] == ["src/app.py", "data.json", "logo.bin"]
    assert artifact_type_for("Dockerfile") is ArtifactType.CODE
    assert artifact_type_for("data.json") is ArtifactType.JSON
    assert artifact_type_for("logo.bin") is ArtifactType.OTHER


async def test_agent_retries_once_after_an_invalid_llm_answer():
    llm = FakeLLMClient(responses=["{not json", DEMO_RESPONSES["PRDOutput"]])
    result = await ProductManagerAgent(llm).run(_ctx())
    assert result.artifacts[0].name == "prd"
    assert len(llm.calls) == 2

    always_bad = FakeLLMClient(responses=["{not json", "still not json"])
    with pytest.raises(LLMError):
        await ProductManagerAgent(always_bad).run(_ctx())
    assert len(always_bad.calls) == 2


def test_registry_covers_every_role():
    registry = build_registry(FakeLLMClient())
    expected_pipeline_roles = {
        AgentRole.PRODUCT_MANAGER,
        AgentRole.ARCHITECT,
        AgentRole.AUTH,
        AgentRole.TECH_LEAD,
        AgentRole.BACKEND,
        AgentRole.FRONTEND,
        AgentRole.CODE_ANALYST,
        AgentRole.QA,
        AgentRole.SECURITY,
    }
    assert set(registry.roles()) == expected_pipeline_roles
