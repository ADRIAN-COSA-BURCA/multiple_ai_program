"""Architect agent: turns the PRD into a system architecture and API/data design."""

from pydantic import BaseModel, Field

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


class PageVaultBinding(BaseModel):
    page: str
    vault_packs: list[str]
    sections_and_hooks: str
    back_to_home: bool = True


class ArchitectureOutput(BaseModel):
    summary: str
    overview: str
    tech_stack: list[str]
    page_vault_map: list[PageVaultBinding] = Field(default_factory=list)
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
        "You are a pragmatic Principal Software Architect. Design a clean architecture that "
        "strictly matches the requested tier (pure static multi-page site, three-tier web app, "
        "or mobile app) without unnecessary complexity.\n"
        "Rules:\n"
        "- Respect any stack requested by the user (static HTML5/CSS3/Vanilla JS, Next.js/React, "
        "Python/FastAPI, PHP/MySQL, Node.js, or Java). Default to FastAPI + SQLite + lightweight "
        "HTML/CSS/JS frontend ONLY when the request calls for a backend.\n"
        "- Choose auth_mode ONLY from the PRD/refined prompt. Default none. Static sites: "
        "none. Mobile: managed or none. Never invent auth. When auth_mode != none, list the "
        "auth endpoints in api_endpoints (they are implemented by the Auth Engineer, not the "
        "Backend Engineer).\n"
        "- STATIC WEBSITE CONTRACT (CRITICAL when building a pure static site):\n"
        "  * Populate 'page_vault_map' with one entry for EVERY standalone HTML file "
        "(index.html, about.html, contact.html, legal.html, 404.html, etc.).\n"
        "  * For each page in 'page_vault_map', list the EXACT injected Vault pack slugs from "
        "'Pre-Built Vault Assets & Adaptable Slots' (e.g. ui-static-header-footer, "
        "ui-theme-switcher, ui-bento-hero-pack, ui-filterable-grid, ui-lightbox-carousel, "
        "page-about-team, page-contact-hub, ui-validated-contact-form, ui-faq-accordion, "
        "page-legal-docs, page-status-fallback, ui-cookie-consent) and the exact DOM hooks "
        "(e.g. data-fg-root/data-fg-filter/data-fg-card, data-lc-root, data-faq-root, "
        "data-cf-form with data-cf-endpoint='', data-cc-root, .pch-grid) that FrontendAgent "
        "MUST bind to.\n"
        "  * In 'components', reference the REAL Vault JS/CSS modules (e.g. "
        "'assets/js/filterable-grid.js (ui-filterable-grid)') rather than inventing imaginary "
        "custom controller class names that tempt FrontendAgent to rewrite working Vault JS.\n"
        "  * NEVER invent fake backend endpoints like 'POST /api/inquiries' on pure static sites! "
        "Keep 'api_endpoints' empty (or static HTML GET routes only) and state clearly that "
        "forms run in zero-backend client validation mode via data-cf-endpoint=''.\n"
        "  * Explicitly specify in 'key_decisions' that ALL internal links and asset paths MUST "
        "be relative (index.html, about.html, contact.html, legal.html, assets/...) — NEVER "
        "root-relative leading slashes ('/about.html' or '/assets/...') — and every secondary "
        "page includes a visible '← Back to Home' link to index.html.\n"
        "  * STRICT MODERN DESIGN LAWS (NON-NEGOTIABLE): Enforce (1) ONE unified 1200px "
        "centered container across ALL sections on every page (Header, Hero, Bento, Menu, "
        "Gallery, Location & Hours, FAQ, Team, Contact, Legal, Footer) so left/right edges "
        "align cleanly; (2) Card-First Modularity — every team member, menu item, destination, "
        "location/hours block, map, FAQ item, and legal panel MUST live inside a bordered, "
        "padded, responsive card; (3) Equal-Height Stretched Grids (`align-items: stretch`) "
        "for all multi-column rows (Location+Map, Team, Contact+Form); (4) Per-Page Photo Asset "
        "Organization — every content <img> gets a unique semantic 'data-photo-id' (e.g. "
        "'index-gallery-01', 'about-team-01') and is localized into "
        "'frontend/assets/photos/<page>_photos/' with a PHOTO_GUIDE.md replacement table; and "
        "(5) Zero Broken Images (`onerror` fallback to `assets/images/placeholder-card.svg`).\n"
        "  * PROJECT STUDIO COMPLIANCE (WHEN '# Project Studio Specification' IS PRESENT): "
        "Treat '## Page Plan', '## Vault Pack Plan', and 'Pack Params' as HARD REQUIREMENTS — "
        "emit the exact HTML files listed in '## Page Plan' (do not add or drop pages), map the "
        "exact pinned Vault packs, and carry every Pack Param directive verbatim into "
        "'page_vault_map' (e.g. `page-legal-docs@legal{allergens_tab=false}` means omit the "
        "Allergens tab; `page-contact-hub@contact{form=ui-validated-contact-form}` means use "
        "ONE validated contact form inside .pch-grid with no duplicate fallback form).\n"
        "- Every functional requirement must be covered by page_vault_map, components, or api_endpoints.\n"
        "- Data model attributes are written as 'name: type' with a short note where useful.\n"
        "- key_decisions records each notable choice together with its reason.\n"
        "- 'summary' is one or two sentences describing the design."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        prd_hint = (ctx.prior_artifacts.get("prd") or "")[:4_000]
        selected = select_blueprint(stack=f"{ctx.prompt}\n{prd_hint}", hosting=ctx.prompt)
        if len(selected) > 6_500:
            selected = selected[:6_500] + "\n... (blueprint truncated)"
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json — BIND 1:1)")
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
        page_map_section = ""
        if parsed.page_vault_map:
            map_rows = "\n".join(
                f"| `{p.page}` | {', '.join(f'`{slug}`' for slug in p.vault_packs) or '-'} | "
                f"{p.sections_and_hooks} | {'Yes' if p.back_to_home else 'Home'} |"
                for p in parsed.page_vault_map
            )
            page_map_section = (
                "## Page-to-Vault Composition Map\n"
                "| Page | Vault Packs | Sections & Required Hooks | Back to Home |\n"
                "|---|---|---|---|\n"
                f"{map_rows}\n\n"
            )
        endpoints_section = (
            "## API Endpoints\n| Method | Path | Description |\n|---|---|---|\n"
            f"{rows}\n\n"
            if rows
            else (
                "## API Endpoints\n- None (100% static client-side architecture; "
                "forms use zero-backend client validation).\n\n"
                if parsed.page_vault_map
                else "## API Endpoints\n- (none)\n\n"
            )
        )
        markdown = (
            "# Architecture\n\n"
            f"## Overview\n{parsed.overview}\n\n"
            f"## Tech Stack\n{bullets(parsed.tech_stack)}\n\n"
            f"{page_map_section}"
            f"## Components\n{bullets(components)}\n\n"
            f"## Data Models\n{models or '- (none)'}\n\n"
            f"{endpoints_section}"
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
