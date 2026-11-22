"""Frontend Engineer agent: writes the frontend UI files wired to the backend API."""

from pydantic import BaseModel

from factory.agents.backend import MAX_FILES, RESERVED_PREFIX, GeneratedFile, artifact_type_for
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType


class FrontendOutput(BaseModel):
    summary: str
    files: list[GeneratedFile]
    run_instructions: str


class FrontendAgent(BaseAgent[FrontendOutput]):
    role = AgentRole.FRONTEND
    output_schema = FrontendOutput
    system_prompt = (
        "You are a senior Frontend Engineer building the presentation tier of a three-tier web "
        "application. Implement a clean, responsive UI wired directly to the backend API.\n"
        "Rules:\n"
        "- Place all frontend files under 'frontend/' (e.g. frontend/index.html, "
        "frontend/styles.css, frontend/app.js, or frontend/package.json + Next.js/React files "
        "when Next.js/React/TypeScript is requested).\n"
        "- Return every file in full: no placeholders, no 'TODO', no omitted sections.\n"
        "- Paths are relative to the project root, use forward slashes, and never start with "
        "'docs/' or contain '..'.\n"
        f"- At most {MAX_FILES} files; keep each file clean and focused.\n"
        "- Match the exact HTTP methods, URL paths, and JSON field names from the architecture "
        "and backend implementation.\n"
        "- 'summary' is one or two sentences describing the frontend implementation."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "tasks", "Engineering Task Plan")
            + "\n"
            + prior(ctx, "backend_notes", "Backend Implementation Notes")
            + "\nWrite the frontend UI files under frontend/."
        )

    def to_result(self, parsed: FrontendOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.files:
            raise ValueError("Frontend agent returned no files")
        if len(parsed.files) > MAX_FILES:
            raise ValueError(f"Frontend agent returned {len(parsed.files)} files (max {MAX_FILES})")

        artifacts: list[ArtifactSpec] = []
        seen: set[str] = set()
        for file in parsed.files:
            path = file.path.strip().replace("\\", "/").removeprefix("./")
            key = path.lower()
            if key in seen:
                raise ValueError(f"Frontend agent returned the same path twice: {path}")
            if key.startswith(RESERVED_PREFIX):
                raise ValueError(f"Frontend agent may not write into {RESERVED_PREFIX}: {path}")
            seen.add(key)
            artifacts.append(
                ArtifactSpec(
                    name=path[:200],
                    path=path,
                    artifact_type=artifact_type_for(path),
                    content=file.content,
                )
            )

        notes = (
            "# Frontend Implementation Notes\n\n"
            f"{parsed.summary}\n\n"
            f"## Files\n{bullets([f'`{a.path}`' for a in artifacts])}\n\n"
            f"## How to Run\n{parsed.run_instructions.strip()}\n"
        )
        artifacts.append(
            ArtifactSpec(
                name="frontend_notes",
                path="docs/frontend.md",
                artifact_type=ArtifactType.MARKDOWN,
                content=notes,
            )
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=artifacts,
            raw_output={
                "summary": parsed.summary,
                "files": [a.path for a in artifacts],
                "run_instructions": parsed.run_instructions,
            },
            usage=usage,
        )
