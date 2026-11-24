import uuid

import pytest
from pydantic import ValidationError

from factory.schemas import (
    AgentRole,
    ArtifactCreate,
    ArtifactType,
    GateDecisionCreate,
    GateDecisionType,
    RunCreate,
    RunMode,
    TaskCreate,
)

SHA = "a" * 64


def test_run_create_defaults_and_trimming():
    run = RunCreate(project_name="todo-api", prompt="  Build a todo API  ")
    assert run.mode is RunMode.BUILD_NEW
    assert run.prompt == "Build a todo API"


@pytest.mark.parametrize("name", ["Todo API", "-bad", "a", "has/slash"])
def test_run_create_rejects_bad_project_names(name):
    with pytest.raises(ValidationError):
        RunCreate(project_name=name, prompt="x")


def test_run_create_forbids_unknown_fields():
    with pytest.raises(ValidationError):
        RunCreate(project_name="todo-api", prompt="x", unexpected=True)


def test_run_create_supports_large_prompt_requirements():
    # Supports up to 500,000 chars for comprehensive markdown/text requirement files
    large_prompt = "# Enterprise Specification\n\n" + ("Section content.\n" * 5000)  # ~85k chars
    run = RunCreate(project_name="todo-api", prompt=large_prompt)
    assert len(run.prompt) > 80_000

    # Over 500k characters should be rejected
    too_large = "x" * 500_001
    with pytest.raises(ValidationError):
        RunCreate(project_name="todo-api", prompt=too_large)


def test_task_create_rejects_duplicate_dependencies():
    dep = uuid.uuid4()
    with pytest.raises(ValidationError):
        TaskCreate(run_id=uuid.uuid4(), agent_role="architect", title="t", depends_on=[dep, dep])
    ok = TaskCreate(run_id=uuid.uuid4(), agent_role="architect", title="t", depends_on=[dep])
    assert ok.agent_role is AgentRole.ARCHITECT


@pytest.mark.parametrize("path", ["../etc/passwd", "/abs/file.md", "C:\\x\\y.md", "a/../../b"])
def test_artifact_rejects_unsafe_paths(path):
    with pytest.raises(ValidationError):
        ArtifactCreate(
            run_id=uuid.uuid4(),
            name="prd",
            artifact_type="markdown",
            path=path,
            content_sha256=SHA,
            size_bytes=1,
        )


def test_artifact_valid_and_normalises_backslashes():
    art = ArtifactCreate(
        run_id=uuid.uuid4(),
        name="prd",
        artifact_type=ArtifactType.MARKDOWN,
        path="docs\\prd.md",
        content_sha256=SHA,
        size_bytes=10,
    )
    assert art.path == "docs/prd.md"
    assert art.version == 1
    with pytest.raises(ValidationError):
        ArtifactCreate(**{**art.model_dump(), "content_sha256": "not-a-hash"})


def test_gate_decision_enum():
    gd = GateDecisionCreate(run_id=uuid.uuid4(), gate_name="prd_review", decision="approved")
    assert gd.decision is GateDecisionType.APPROVED
    with pytest.raises(ValidationError):
        GateDecisionCreate(run_id=uuid.uuid4(), gate_name="prd_review", decision="maybe")
