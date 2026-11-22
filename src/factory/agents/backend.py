"""Backend Engineer agent: writes the initial backend source files for the project."""

from pathlib import PurePosixPath

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType

MAX_FILES = 25
RESERVED_PREFIX = "docs/"  # planning documents written by the other agents

_CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".php", ".sql", ".sh", ".ps1", ".css", ".html",
    ".toml", ".yml", ".yaml", ".ini", ".cfg", ".txt", ".env",
}  # fmt: skip
_CODE_NAMES = {"dockerfile", "makefile", ".gitignore", ".dockerignore", ".env.example"}


def artifact_type_for(path: str) -> ArtifactType:
    p = PurePosixPath(path)
    suffix = p.suffix.lower()
    if suffix == ".md":
        return ArtifactType.MARKDOWN
    if suffix == ".json":
        return ArtifactType.JSON
    if suffix in _CODE_SUFFIXES or p.name.lower() in _CODE_NAMES:
        return ArtifactType.CODE
    return ArtifactType.OTHER


class GeneratedFile(BaseModel):
    path: str
    content: str


class BackendOutput(BaseModel):
    summary: str
    files: list[GeneratedFile]
    run_instructions: str


class BackendAgent(BaseAgent[BackendOutput]):
    role = AgentRole.BACKEND
    output_schema = BackendOutput
    system_prompt = (
        "You are a senior Backend Engineer. Implement the task plan as complete, runnable source "
        "files that follow the architecture exactly.\n"
        "Rules:\n"
        "- Return every file in full: no placeholders, no 'TODO', no omitted sections.\n"
        "- Paths are relative to the project root, use forward slashes, and never start with "
        "'docs/' or contain '..'.\n"
        f"- At most {MAX_FILES} files; keep each file focused and reasonably small.\n"
        "- Include a dependency file (for Python: requirements.txt), automated tests, and a "
        "README.md with setup and run commands.\n"
        "- Code must be consistent across files: imports, names and endpoints must match.\n"
        "- run_instructions lists the exact commands to install, run and test the project.\n"
        "- 'summary' is one or two sentences describing what was implemented."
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
            + "\nWrite the backend source files."
        )

    def to_result(self, parsed: BackendOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.files:
            raise ValueError("Backend agent returned no files")
        if len(parsed.files) > MAX_FILES:
            raise ValueError(f"Backend agent returned {len(parsed.files)} files (max {MAX_FILES})")

        artifacts: list[ArtifactSpec] = []
        seen: set[str] = set()
        for file in parsed.files:
            path = file.path.strip().replace("\\", "/").removeprefix("./")
            key = path.lower()
            if key in seen:
                raise ValueError(f"Backend agent returned the same path twice: {path}")
            if key.startswith(RESERVED_PREFIX):
                raise ValueError(f"Backend agent may not write into {RESERVED_PREFIX}: {path}")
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
            "# Backend Implementation Notes\n\n"
            f"{parsed.summary}\n\n"
            f"## Files\n{bullets([f'`{a.path}`' for a in artifacts])}\n\n"
            f"## How to Run\n{parsed.run_instructions.strip()}\n"
        )
        artifacts.append(
            ArtifactSpec(
                name="backend_notes",
                path="docs/backend.md",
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
