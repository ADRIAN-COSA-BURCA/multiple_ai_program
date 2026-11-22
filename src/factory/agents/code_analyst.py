"""Code Analyst agent: compares a scanned repository against a goal to produce a Gap Analysis."""

from typing import Literal

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType


class GapItem(BaseModel):
    area: str
    severity: Literal["high", "medium", "low"]
    description: str
    evidence_files: list[str]
    recommendation: str


class GapAnalysisOutput(BaseModel):
    summary: str
    current_state: str
    strengths: list[str]
    gaps: list[GapItem]
    risks: list[str]
    recommended_next_steps: list[str]


class CodeAnalystAgent(BaseAgent[GapAnalysisOutput]):
    role = AgentRole.CODE_ANALYST
    output_schema = GapAnalysisOutput
    system_prompt = (
        "You are a Principal Software Engineer conducting a forensic codebase audit and gap "
        "analysis. Compare the scanned repository map against the user's stated goal.\n"
        "Rules:\n"
        "- Ground every finding in actual files and symbols shown in the repository map.\n"
        "- Do not invent files or frameworks that are not present in the scan.\n"
        "- Prioritize high-impact gaps (missing requirements, security, or test defects).\n"
        "- Keep recommendations actionable for a Tech Lead to turn into an engineering task plan.\n"
        "- 'summary' is one or two sentences summarizing the overall assessment."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + "\nProduce the gap analysis."
        )

    def to_result(self, parsed: GapAnalysisOutput, usage: LLMUsage) -> AgentResult:
        gap_blocks: list[str] = []
        for idx, g in enumerate(parsed.gaps, start=1):
            evidence = ", ".join(f"`{f}`" for f in g.evidence_files) or "(none)"
            gap_blocks.append(
                f"### {idx}. [{g.severity.upper()}] {g.area}\n"
                f"{g.description}\n\n"
                f"**Evidence:** {evidence}\n\n"
                f"**Recommendation:** {g.recommendation}\n"
            )
        gaps_md = "\n".join(gap_blocks) if gap_blocks else "- No gaps identified.\n"
        markdown = (
            "# Gap Analysis\n\n"
            f"## Current State\n{parsed.current_state}\n\n"
            f"## Strengths\n{bullets(parsed.strengths)}\n\n"
            f"## Identified Gaps\n{gaps_md}\n"
            f"## Risks\n{bullets(parsed.risks)}\n\n"
            f"## Recommended Next Steps\n{bullets(parsed.recommended_next_steps)}\n"
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="gap_analysis",
                    path="docs/gap_analysis.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
