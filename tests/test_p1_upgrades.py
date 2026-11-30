"""Regression tests for P1 prompt efficiency, repair-loop, schema sanitizer, and db_contract upgrades."""

from __future__ import annotations

from pydantic import BaseModel, Field

from factory.agents.architect import ArchitectAgent
from factory.agents.backend import BackendAgent, _replace_whitespace_tolerant
from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.agents.blueprint import (
    DATABASE_BLUEPRINT,
    FASTAPI_BLUEPRINT,
    FLUTTER_MOBILE_BLUEPRINT,
    HOSTING_AWS_BLUEPRINT,
    NODE_TS_BLUEPRINT,
    STATIC_SITE_BLUEPRINT,
    select_blueprint,
)
from factory.agents.db_analyst import DatabaseAnalystAgent, detect_db_domain_from_prompt
from factory.agents.db_architect import build_db_contract
from factory.agents.frontend import FrontendAgent
from factory.agents.product_manager import ProductManagerAgent
from factory.agents.prompt_analyst import PromptAnalysisOutput, StackRecommendation
from factory.agents.prompts import prior, request_header
from factory.agents.tech_lead import TechLeadAgent
from factory.llm.base import LLMUsage, sanitize_json_schema
from factory.llm.fake import FakeLLMClient
from factory.schemas.common import AgentRole
from factory.schemas.database_studio import (
    DatabaseStudioConfig,
    DbAnalysisOutput,
    DbArchitectOutput,
    DbGeneratedFile,
    DbVerificationResult,
)


class _DummyOut(BaseModel):
    value: str


class _ValidatingAgent(BaseAgent[_DummyOut]):
    role = AgentRole.BACKEND
    system_prompt = "sys"
    output_schema = _DummyOut

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        if parsed.value == "bad":
            raise ValueError("value cannot be 'bad'")
        return AgentResult(summary=parsed.value, usage=usage)


async def test_p1_1_base_agent_retries_to_result_value_error_with_feedback():
    llm = FakeLLMClient(responses=[_DummyOut(value="bad"), _DummyOut(value="good")])
    agent = _ValidatingAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="demo",
        prompt="do it",
        task_title="task",
    )
    res = await agent.run(ctx)
    assert res.summary == "good"
    assert len(llm.calls) == 2
    # Second attempt includes the validation error from attempt 1
    assert any("value cannot be 'bad'" in m.content for m in llm.calls[1])


def test_p1_1_whitespace_tolerant_patch_preserves_python_indentation():
    content = "def outer():\n    if True:\n        x = 1\n        return x\n"
    # LLM sends unindented old_text and new_text
    old_text = "x = 1\nreturn x"
    new_text = "x = 2\nreturn x + 1"
    patched = _replace_whitespace_tolerant(content, old_text, new_text)
    assert patched is not None
    assert "        x = 2\n        return x + 1\n" in patched


def test_p1_3_blueprint_routing_and_static_alignment():
    assert 'NO `<script type="module">`' in STATIC_SITE_BLUEPRINT
    assert "frontend/index.html" in STATIC_SITE_BLUEPRINT

    # Full-stack mobile keeps backend + DB + AWS hosting
    fs_mobile = select_blueprint(stack="FastAPI backend + Flutter mobile app", hosting="AWS")
    assert FLUTTER_MOBILE_BLUEPRINT.splitlines()[0] in fs_mobile
    assert FASTAPI_BLUEPRINT.splitlines()[0] in fs_mobile
    assert DATABASE_BLUEPRINT.splitlines()[0] in fs_mobile
    assert HOSTING_AWS_BLUEPRINT.splitlines()[0] in fs_mobile

    # Pure React + TypeScript SPA does NOT pull in Node.js backend or DB
    spa = select_blueprint(stack="React + TypeScript SPA", hosting="local")
    assert NODE_TS_BLUEPRINT.splitlines()[0] not in spa
    assert DATABASE_BLUEPRINT.splitlines()[0] not in spa

    # Prose "laws and flaws" does NOT trigger AWS hosting
    prose = select_blueprint(stack="static website", hosting="explain local laws and design flaws")
    assert HOSTING_AWS_BLUEPRINT.splitlines()[0] not in prose


def test_p1_3_prompts_context_budget_caps():
    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="demo",
        prompt="A" * 70_000,
        task_title="task",
        prior_artifacts={"repo_map": "B" * 40_000},
    )
    header = request_header(ctx)
    assert "truncated from 70,000 chars" in header
    rep = prior(ctx, "repo_map", "Repo Map")
    assert "truncated from 40,000 chars" in rep


def test_p1_3_prompt_analyst_api_service_no_db_downgrade():
    out = PromptAnalysisOutput(
        is_sufficient=True,
        readiness_score=90,
        understanding="API",
        recommended_approach="Stateless FastAPI service",
        stack=StackRecommendation(
            app_type="api_service",
            architecture_tier="3-tier",
            backend="FastAPI",
            frontend="none",
            database="none",
            auth_mode="builtin",
        ),
        refined_prompt="Build API",
    )
    assert out.stack.auth_mode == "api_key"


def test_p1_3_db_analyst_word_boundaries_and_fallback_question():
    preset, _conf = detect_db_domain_from_prompt(
        "Build an authentication system for card payments and repository posts"
    )
    assert preset != "car_dealership"
    assert preset != "restaurant_pos"

    agent = DatabaseAnalystAgent(FakeLLMClient())
    analysis = DbAnalysisOutput(
        is_sufficient=True,
        readiness_score=60,  # below 85 -> forced False
        understanding="Vague",
        recommended_engine="postgresql",
        recommended_approach="3NF",
        missing_details=["tenant isolation model"],
        questions=[],
        refined_specification="spec",
    )
    res = agent.to_result(analysis, LLMUsage())
    assert res.raw_output["is_sufficient"] is False
    assert len(res.raw_output["questions"]) == 1
    assert "tenant isolation model" in res.raw_output["questions"][0]["question"]


def test_p1_4_sanitize_json_schema_inlines_refs_and_strips_constraints():
    class _Child(BaseModel):
        score: int = Field(ge=0, le=100)

    class _Parent(BaseModel):
        name: str = Field(min_length=1)
        child: _Child

    sanitized = sanitize_json_schema(_Parent, inline_refs=True, strip_constraints=True)
    assert "$defs" not in sanitized
    assert "$ref" not in str(sanitized)
    assert "minimum" not in str(sanitized)
    assert "minLength" not in str(sanitized)


def test_p1_5_db_contract_mongodb_and_downstream_agent_propagation():
    cfg = DatabaseStudioConfig(engine="mongodb", domain_preset="ecommerce")
    parsed = DbArchitectOutput(
        summary="Mongo shop",
        normalization_notes="Embedded product attributes",
        erd_mermaid="erDiagram\n  PRODUCTS { string _id PK }",
        files=[
            DbGeneratedFile(path="schema.js", content="db.createCollection('products')"),
            DbGeneratedFile(path="seed.js", content="db.products.insertMany([])"),
        ],
    )
    ver = DbVerificationResult(engine="mongodb", execution_mode="static_linter", passed=True)
    contract = build_db_contract("mongo-shop", cfg, parsed, verification=ver)
    assert contract.schema_sql_path == "schema.js"
    assert contract.seed_sql_path == "seed.js"
    assert contract.verified is True
    assert contract.execution_mode == "static_linter"
    assert len(contract.schema_sha256) == 64

    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="shop",
        prompt="Build full-stack shop",
        task_title="Build",
        prior_artifacts={"db_contract": '{"tables": [{"name": "products"}]}'},
    )
    llm = FakeLLMClient()
    for agent in (
        ProductManagerAgent(llm),
        ArchitectAgent(llm),
        TechLeadAgent(llm),
        BackendAgent(llm),
        FrontendAgent(llm),
    ):
        user_msg = agent.build_user_prompt(ctx)
        assert "products" in user_msg
