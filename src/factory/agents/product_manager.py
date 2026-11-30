"""Product Manager agent: turns a request into a Product Requirements Document."""

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType


class UserStory(BaseModel):
    role: str
    goal: str
    benefit: str


class PRDOutput(BaseModel):
    summary: str
    product_name: str
    problem_statement: str
    goals: list[str]
    user_stories: list[UserStory]
    functional_requirements: list[str]
    non_functional_requirements: list[str]
    out_of_scope: list[str]


class ProductManagerAgent(BaseAgent[PRDOutput]):
    role = AgentRole.PRODUCT_MANAGER
    output_schema = PRDOutput
    system_prompt = (
        "You are a senior Product Manager in a software team. Turn the user's request into a "
        "concise, unambiguous Product Requirements Document tailored to the requested architecture "
        "(pure static website, full-stack web app, API service, or mobile app).\n"
        "Rules:\n"
        "- Stay strictly within what was asked; do not invent extra backend, auth, or database features.\n"
        "- Functional requirements must be specific and testable, one behaviour each.\n"
        "- For static multi-page websites: explicitly enumerate every standalone HTML page "
        "(e.g. index.html, about.html, contact.html, legal.html, 404.html), specify which page "
        "hosts each interactive feature (filterable showcase, lightbox gallery, FAQ accordion, "
        "validated inquiry form, theme switcher, cookie consent), and require a consistent shared "
        "header/footer plus a visible 'Back to Home' link on every secondary page.\n"
        "- List anything deliberately excluded under out_of_scope (e.g. no backend, no database, "
        "no login for static sites).\n"
        "- Preserve any explicit Auth mode, Tech Stack, Database Contract, and Hosting Target "
        "directives verbatim from the request so downstream Architect/Auth agents honor them.\n"
        "- 'summary' is one or two sentences describing the PRD."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json)")
            + "\nWrite the PRD."
        )

    def to_result(self, parsed: PRDOutput, usage: LLMUsage) -> AgentResult:
        stories = [
            f"As a {s.role}, I want {s.goal}, so that {s.benefit}." for s in parsed.user_stories
        ]
        numbered = "\n".join(
            f"{i}. {req}" for i, req in enumerate(parsed.functional_requirements, start=1)
        )
        markdown = (
            f"# Product Requirements: {parsed.product_name}\n\n"
            f"## Problem\n{parsed.problem_statement}\n\n"
            f"## Goals\n{bullets(parsed.goals)}\n\n"
            f"## User Stories\n{bullets(stories)}\n\n"
            f"## Functional Requirements\n{numbered or '- (none)'}\n\n"
            f"## Non-Functional Requirements\n{bullets(parsed.non_functional_requirements)}\n\n"
            f"## Out of Scope\n{bullets(parsed.out_of_scope)}\n"
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="prd",
                    path="docs/prd.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
