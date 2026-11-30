"""Prompt Analyst agent: pre-flight gate that scores requirement sufficiency.

Runs before ProductManagerAgent / ArchitectAgent / CodeAnalystAgent so the factory
never spends build credits on an underspecified prompt.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from factory.agents.auth_modes import ALLOWED_AUTH_MODES, AuthMode
from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.agents.blueprint import select_blueprint
from factory.agents.prompts import prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole

SUFFICIENCY_THRESHOLD = 85
MAX_QUESTIONS = 5
MAX_OPTIONS = 4


class ClarifyingQuestion(BaseModel):
    id: str
    key: str | None = None
    question: str
    why: str
    options: list[str] = Field(default_factory=list)
    recommended: str | None = None


class StackRecommendation(BaseModel):
    app_type: Literal[
        "static_website",
        "interactive_website",
        "full_stack_web_app",
        "api_service",
        "mobile_app",
        "existing_repo_fix",
    ]
    architecture_tier: Literal["static", "3-tier", "4-tier", "mobile"]
    frontend: str
    backend: str
    database: str
    auth_mode: AuthMode = "none"


class PromptAnalysisOutput(BaseModel):
    is_sufficient: bool
    readiness_score: int = Field(ge=0, le=100)
    understanding: str
    recommended_approach: str
    stack: StackRecommendation
    missing_details: list[str] = Field(default_factory=list)
    questions: list[ClarifyingQuestion] = Field(default_factory=list)
    refined_prompt: str

    @model_validator(mode="after")
    def _enforce_gate_consistency(self) -> PromptAnalysisOutput:
        """Normalize the gate so the UI never sees contradictory output."""
        allowed = ALLOWED_AUTH_MODES.get(self.stack.app_type, {"none"})
        if self.stack.auth_mode not in allowed:
            self.stack.auth_mode = "none"
        db_low = (self.stack.database or "").strip().lower()
        no_db = db_low in ("", "none", "n/a", "no database") or db_low.startswith("none")
        if no_db and self.stack.auth_mode == "builtin":
            self.stack.auth_mode = "api_key" if self.stack.app_type == "api_service" else "admin_only"
        if self.stack.auth_mode not in allowed:
            self.stack.auth_mode = "none"

        if self.readiness_score < SUFFICIENCY_THRESHOLD:
            self.is_sufficient = False
        if self.is_sufficient:
            self.questions = []
            self.missing_details = []
        else:
            self.questions = [
                q.model_copy(update={"options": q.options[:MAX_OPTIONS]})
                for q in self.questions[:MAX_QUESTIONS]
            ]
        return self


_ROLE = (
    "You are a Principal Solutions Architect and Technical Product Manager.\n"
    "You are the mandatory pre-flight gate of an AI software factory. Decide whether the "
    "request contains enough concrete specifications to build, fix or upgrade a project "
    "WITHOUT guessing any critical decision. Wrongly passing a vague prompt wastes build "
    "credits and produces the wrong architecture; wrongly blocking a clear prompt wastes "
    "the user's time. Be strict but fair."
)

_RUBRIC = (
    "READINESS RUBRIC (readiness_score 0-100, 20 points per dimension):\n"
    "1. Core purpose & target users (20)\n"
    "2. Exact scope (20): pages/sections for websites, endpoints/screens for apps, or the "
    "specific failing behavior for existing repos\n"
    "3. Tech stack & architecture tier (20): frontend, backend or none, database or none\n"
    "4. Data persistence, auth and non-functional needs (20): responsiveness, animation, "
    "security, accessibility\n"
    "5. Hosting/runtime target (20): Local Docker Compose, static host, Azure, AWS or Android\n"
    "Award partial points only for details that are explicit or clearly implied. Never "
    "award points for details you would have to invent.\n"
    "GATE: is_sufficient MUST be false whenever readiness_score < 85 OR any critical "
    "decision would have to be guessed. Set it true only when score >= 85 and nothing "
    "critical is missing."
)

_PLAYBOOKS = (
    "QUESTION PLAYBOOKS (when is_sufficient=false, ask 2-5 high-signal questions):\n"
    "- Static / marketing / portfolio website (app_type=static_website, tier=static): "
    "required pages/sections, visual theme & style preset (offer 4 domain-matched choices from "
    "Warm Editorial, Arctic SaaS, Nebula Glass, Emerald Studio, Sunset Coral, Ocean Enterprise, "
    "Cyber Neon, Minimal Mono), contact form handling (pure static "
    "mailto:/none vs. needs a backend), SEO/accessibility needs, static hosting target.\n"
    "- Interactive / animated website (app_type=interactive_website): motion level (CSS "
    "transitions, scroll-reveal, Canvas/GSAP), state persistence (localStorage vs. "
    "backend), performance and reduced-motion expectations.\n"
    "- Full-stack web app (app_type=full_stack_web_app, tier=3-tier or 4-tier): frontend "
    "stack (HTML5/JS vs. Next.js/React), backend stack (Python/FastAPI, Node.js/TS, "
    "PHP 8.3/MySQL, Java 21/Spring Boot), database (SQLite local vs. MySQL 8.4 / "
    "PostgreSQL / none), authentication needs, hosting (Local Docker vs. Azure vs. AWS).\n"
    "- API service (app_type=api_service): core resources/endpoints, validation and error "
    "contract, authentication, database.\n"
    "- Mobile app (app_type=mobile_app, tier=mobile): target framework (React Native/Expo, "
    "Flutter/Dart, or Android Kotlin/Compose), key screens/flows, offline storage vs. remote "
    "REST API, authentication.\n"
    "- Existing repository fix/upgrade (app_type=existing_repo_fix, when a repo map is "
    "present): ground EVERY question in the actual files and languages in the scanned "
    "repo map. Ask which specific bug, endpoint or feature to target, whether the "
    "existing stack must be preserved untouched, the test/verification expectation, and "
    "any file-scope constraints."
)

_QUESTION_RULES = (
    "QUESTION RULES:\n"
    "- Never ask what the user's prompt or its '## Clarified Specifications' section "
    "already answers.\n"
    "- Every question needs 2-4 concrete, practical `options` and a `recommended` default "
    "that is one of those options, so the user can click through or type a custom answer.\n"
    "- `why` is one short sentence explaining what the answer changes.\n"
    "- `id` is short snake_case, e.g. app_type, frontend_stack, backend_db, pages_scope, "
    "hosting_target, fix_scope.\n"
    "- Every question should map to an item in `missing_details`."
)

_OUTPUT_RULES = (
    "OUTPUT RULES:\n"
    "- `understanding`: 1-3 sentences on what you believe the user wants.\n"
    "- `recommended_approach`: the best architecture and stack, in plain language, "
    "aligned with the supported factory blueprints you are shown.\n"
    "- `stack`: always fill every field with your best recommendation; use 'none' for an "
    "absent backend or database.\n"
    "- For pure static websites (app_type='static_website', architecture_tier='static'): "
    "set Hosting Target to 'Plain static folder (open index.html directly in browser) or any "
    "static host (Netlify, Cloudflare Pages, GitHub Pages) — no Docker required', and specify "
    "classic Vanilla JS (IIFE + defer, no ES type='module' scripts) so it works over file://.\n"
    "- When is_sufficient=false: list `missing_details`, ask the questions, and write "
    "`refined_prompt` as your best-effort draft using recommended defaults.\n"
    "- When is_sufficient=true (including after clarifying answers are supplied): "
    "`questions` MUST be [] and `missing_details` MUST be [], and `refined_prompt` MUST be "
    "a clean structured specification ready for the next agent, with these sections: "
    "Goal, Architecture Tier, Tech Stack, Hosting Target, Pages/Endpoints/Features, "
    "Data & Auth, Acceptance Criteria. Merge all user requirements and chosen options; "
    "do not invent features."
)

_AUTH_PLAYBOOK = (
    "AUTH PLAYBOOK: if the request mentions login, accounts, users, admin, roles or passwords, "
    "ask ONE question `auth_mode` (unless already answered) with options matched to the "
    "project type:\n"
    "- static/interactive: \"No login (public site)\" | \"Host-level password protection "
    "(documented, not built)\"\n"
    "- full-stack, no DB: \"Single admin login\" | \"Sign in with Google/GitHub "
    "(setup instructions)\"\n"
    "- full-stack with DB: \"Built-in email + password (sessions, roles, reset)\" | "
    "\"Managed provider (Auth0/Entra ID/Cognito/Firebase)\"\n"
    "- API: \"API keys\" | \"Built-in login with bearer sessions\"\n"
    "- Android: \"Managed login (Firebase Auth/Auth0/Google Sign-In)\"\n"
    "Recommend the first option for the project type. Put the chosen auth_mode in "
    "`stack.auth_mode` and in the \"Data & Auth\" section of refined_prompt as "
    "\"Auth mode: <mode>\". Never recommend building login for static sites or mobile apps."
)

_SYSTEM_PROMPT = "\n\n".join(
    (_ROLE, _RUBRIC, _PLAYBOOKS, _AUTH_PLAYBOOK, _QUESTION_RULES, _OUTPUT_RULES)
)


def _blueprint_summary(ctx: AgentContext) -> str:
    """Summarize which factory blueprints would apply to this request (titles only)."""
    blueprint = select_blueprint(stack=ctx.prompt, hosting=ctx.prompt)
    titles = [line[3:].strip() for line in blueprint.splitlines() if line.startswith("## ")]
    bullets = "\n".join(f"- {title}" for title in titles)
    return (
        "## Supported Factory Blueprints (matched to this request)\n"
        f"{bullets}\n"
        "Align stack and architecture recommendations with these blueprints."
    )


class PromptAnalystAgent(BaseAgent[PromptAnalysisOutput]):
    role = AgentRole.PRODUCT_MANAGER
    output_schema = PromptAnalysisOutput
    system_prompt = _SYSTEM_PROMPT

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "repo_map", "Scanned Existing Repository Map")
            + "\n"
            + _blueprint_summary(ctx)
            + "\n\nScore the request against the readiness rubric, then return the "
            "structured assessment."
        )

    def to_result(self, parsed: PromptAnalysisOutput, usage: LLMUsage) -> AgentResult:
        return AgentResult(
            summary=parsed.understanding,
            artifacts=[],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
