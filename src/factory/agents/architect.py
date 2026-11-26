"""Architect agent: turns the PRD into a system architecture and API/data design."""

from pydantic import BaseModel

from factory.agents.auth_modes import AuthMode
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.blueprint import (
    ENGINEERING_BLUEPRINT,
    STATIC_SITE_BLUEPRINT,
    select_blueprint,
)
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType


class Component(BaseModel):
    name: str
    responsibility: str


class DataModel(BaseModel):
    name: str
    attributes: list[str]


class ApiEndpoint(BaseModel):
    method: str
    path: str
    description: str


class ArchitectureOutput(BaseModel):
    summary: str
    overview: str
    tech_stack: list[str]
    components: list[Component]
    data_models: list[DataModel]
    api_endpoints: list[ApiEndpoint]
    key_decisions: list[str]
    auth_mode: AuthMode = "none"
    auth_provider: str = ""


class ArchitectAgent(BaseAgent[ArchitectureOutput]):
    role = AgentRole.ARCHITECT
    output_schema = ArchitectureOutput
    system_prompt = (
        "You are a pragmatic Software Architect. Design a clean, simple three-tier web "
        "architecture (Frontend + Backend API + Database) that satisfies the PRD without "
        "unnecessary microservices.\n"
        "Rules:\n"
        "- Respect any stack requested by the user (Next.js/React/HTML/CSS/JS/TS, Python/FastAPI, "
        "PHP/MySQL, Node.js, or Java). Default to FastAPI + SQLite + lightweight HTML/CSS/JS "
        "frontend unless the request names another stack.\n"
        "- Choose auth_mode ONLY from the PRD/refined prompt. Default none. Static sites: "
        "none. Mobile: managed or none. Never invent auth. When auth_mode != none, list the "
        "auth endpoints in api_endpoints (they are implemented by the Auth Engineer, not the "
        "Backend Engineer).\n"
        "- For static websites: design a clean multi-page folder structure with separate HTML "
        "files (index.html, about.html, contact.html, legal.html, 404.html), all sharing the "
        "same pre-injected Vault Header (with Home link + theme switcher + mobile drawer), "
        "Vault 4-column Footer, and a 'Back to Home' link on every secondary page. Map each "
        "section directly to the pre-injected Vault blueprints listed in vault_manifest.md.\n"
        "- Every functional requirement must be covered by an API endpoint or a component.\n"
        "- Data model attributes are written as 'name: type' with a short note where useful.\n"
        "- key_decisions records each notable choice together with its reason.\n"
        "- 'summary' is one or two sentences describing the design.\n\n"
        + ENGINEERING_BLUEPRINT
        + "\n\n"
        + STATIC_SITE_BLUEPRINT
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        selected = select_blueprint(stack=ctx.prompt, hosting=ctx.prompt)
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "vault_manifest", "Pre-Built Vault Assets & Adaptable Slots")
            + f"\n## Project-Specific Architecture Blueprint\n{selected}\n"
            + "\nDesign the architecture."
        )

    def to_result(self, parsed: ArchitectureOutput, usage: LLMUsage) -> AgentResult:
        components = [f"**{c.name}**: {c.responsibility}" for c in parsed.components]
        models = "\n\n".join(f"### {m.name}\n{bullets(m.attributes)}" for m in parsed.data_models)
        rows = "\n".join(
            f"| `{e.method.upper()}` | `{e.path}` | {e.description} |" for e in parsed.api_endpoints
        )
        auth_lines = [f"## Authentication\n**Auth mode:** `{parsed.auth_mode}`"]
        if parsed.auth_mode == "managed" and parsed.auth_provider:
            auth_lines.append(f"**Auth provider:** `{parsed.auth_provider}`")
        auth_section = "\n".join(auth_lines)
        markdown = (
            "# Architecture\n\n"
            f"## Overview\n{parsed.overview}\n\n"
            f"## Tech Stack\n{bullets(parsed.tech_stack)}\n\n"
            f"## Components\n{bullets(components)}\n\n"
            f"## Data Models\n{models or '- (none)'}\n\n"
            "## API Endpoints\n| Method | Path | Description |\n|---|---|---|\n"
            f"{rows}\n\n"
            f"## Key Decisions\n{bullets(parsed.key_decisions)}\n\n"
            f"{auth_section}\n"
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="architecture",
                    path="docs/architecture.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
