from decimal import Decimal

from pydantic import BaseModel
from sqlalchemy import select

from factory.agents import AgentContext, AgentRegistry, AgentResult, ArtifactSpec, BaseAgent
from factory.db.models import Artifact, GateDecision, Run, Task
from factory.llm import FakeLLMClient, LLMUsage
from factory.orchestrator import FactoryOrchestrator, TaskStep
from factory.schemas import AgentRole, ArtifactType, GateDecisionType, RunStatus, TaskStatus


class DocSchema(BaseModel):
    summary: str
    body: str


class EchoPMAgent(BaseAgent[DocSchema]):
    role = AgentRole.PRODUCT_MANAGER
    system_prompt = "Stub PM"
    output_schema = DocSchema

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: DocSchema, usage: LLMUsage) -> AgentResult:
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="prd",
                    path="docs/prd.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=parsed.body,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )


class EchoArchitectAgent(BaseAgent[DocSchema]):
    role = AgentRole.ARCHITECT
    system_prompt = "Stub Architect"
    output_schema = DocSchema

    def build_user_prompt(self, ctx: AgentContext) -> str:
        prd = ctx.prior_artifacts.get("prd", "")
        return f"Design based on:\n{prd}"

    def to_result(self, parsed: DocSchema, usage: LLMUsage) -> AgentResult:
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="architecture",
                    path="docs/architecture.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=parsed.body,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )


STEPS = [
    TaskStep(agent_role=AgentRole.PRODUCT_MANAGER, title="Write PRD", gate_after="prd_review"),
    TaskStep(agent_role=AgentRole.ARCHITECT, title="Write Architecture"),
]


async def test_orchestrator_pauses_at_gate_and_resumes_on_approval(tmp_path, db_session):
    llm = FakeLLMClient(
        responses=[
            {"summary": "PRD done", "body": "# PRD\nBuild todo API"},
            {"summary": "Arch done", "body": "# Architecture\nFastAPI + MySQL"},
        ]
    )
    registry = AgentRegistry([EchoPMAgent(llm), EchoArchitectAgent(llm)])
    orch = FactoryOrchestrator(db_session, registry, tmp_path)

    run = Run(project_name="todo-api", prompt="Build a todo API")
    db_session.add(run)
    await db_session.commit()

    # Phase A: runs PM task, then pauses at prd_review gate.
    state1 = await orch.start_run(run.id, STEPS)
    assert state1["status"] == RunStatus.AWAITING_APPROVAL.value
    assert state1["pending_gate_name"] == "prd_review"

    await db_session.refresh(run)
    assert run.status == RunStatus.AWAITING_APPROVAL.value
    assert run.prompt_tokens == 100
    assert run.completion_tokens == 50

    # Human approves the gate.
    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name="prd_review",
            decision=GateDecisionType.APPROVED.value,
            comment="Looks good",
        )
    )
    await db_session.commit()

    # Phase B: resumes, runs Architect task (which receives prior PRD), completes run.
    state2 = await orch.resume_run(run.id, STEPS)
    assert state2["status"] == RunStatus.COMPLETED.value

    await db_session.refresh(run)
    assert run.status == RunStatus.COMPLETED.value
    assert run.prompt_tokens == 200
    assert run.completion_tokens == 100
    assert run.estimated_cost_usd == Decimal("0.000200")

    # Verify Architect received PRD content in its prompt.
    assert "# PRD" in llm.calls[1][1].content

    tasks = list((await db_session.execute(select(Task).where(Task.run_id == run.id))).scalars())
    assert all(t.status == TaskStatus.COMPLETED.value for t in tasks)

    arts = list(
        (await db_session.execute(select(Artifact).where(Artifact.run_id == run.id))).scalars()
    )
    assert {a.name for a in arts} == {"prd", "architecture"}
    assert (
        (tmp_path / run.id / "docs/architecture.md")
        .read_text(encoding="utf-8")
        .startswith("# Architecture")
    )


async def test_orchestrator_cancels_on_gate_rejection(tmp_path, db_session):
    llm = FakeLLMClient(responses=[{"summary": "PRD done", "body": "# PRD"}])
    registry = AgentRegistry([EchoPMAgent(llm), EchoArchitectAgent(llm)])
    orch = FactoryOrchestrator(db_session, registry, tmp_path)

    run = Run(project_name="todo-api", prompt="Build a todo API")
    db_session.add(run)
    await db_session.commit()

    await orch.start_run(run.id, STEPS)

    db_session.add(
        GateDecision(
            run_id=run.id,
            gate_name="prd_review",
            decision=GateDecisionType.REJECTED.value,
            comment="Wrong direction",
        )
    )
    await db_session.commit()

    state = await orch.resume_run(run.id, STEPS)
    assert state["status"] == RunStatus.CANCELLED.value
    assert len(llm.calls) == 1  # Architect never ran
