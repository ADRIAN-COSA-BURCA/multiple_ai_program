"""Stateless single-file and code-snippet inspection & improvement endpoint."""

from __future__ import annotations

import asyncio
import difflib
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import Field

from factory.agents.code_inspector import (
    CodeInspectorAgent,
    InspectionFinding,
    InspectionScope,
    StaticDiagnostic,
    detect_code_language,
    run_static_checks,
)
from factory.agents.specialists import get_specialist_for_language, list_specialists
from factory.api.deps import get_current_user, get_llm_client
from factory.llm import LLMClient
from factory.schemas.common import FactoryModel

router = APIRouter(prefix="/inspect", tags=["inspect"], dependencies=[Depends(get_current_user)])


class CodeInspectRequest(FactoryModel):
    code: str = Field(min_length=1, max_length=300_000)
    filename: str | None = Field(default=None, max_length=255)
    language: str = Field(default="auto", max_length=40)
    scope: InspectionScope = "full_file"
    focus: list[str] = Field(
        default_factory=lambda: [
            "syntax_bug",
            "security",
            "alignment_formatting",
            "performance",
            "maintainability",
        ]
    )
    instruction: str | None = Field(default=None, max_length=5_000)
    include_rewrite: bool = True


class SpecialistSummary(FactoryModel):
    id: str
    name: str
    domain: str
    languages: list[str]
    extensions: list[str]


class CodeInspectResponse(FactoryModel):
    detected_language: str
    specialist_id: str = "general"
    specialist_name: str = "Principal Software Engineer"
    filename: str | None = None
    scope: Literal["full_file", "partial_snippet"]
    health_score: int
    summary: str
    static_diagnostics: list[StaticDiagnostic] = Field(default_factory=list)
    findings: list[InspectionFinding] = Field(default_factory=list)
    upgrade_suggestions: list[str] = Field(default_factory=list)
    improved_code: str = ""
    rewrite_notes: str = ""
    unified_diff: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: Decimal = Decimal("0.000000")


@router.get("/specialists", response_model=list[SpecialistSummary])
async def get_specialists() -> list[SpecialistSummary]:
    """List all registered domain specialists available for building and inspection."""
    return [
        SpecialistSummary(
            id=p.id,
            name=p.name,
            domain=p.domain,
            languages=list(p.languages),
            extensions=list(p.extensions),
        )
        for p in list_specialists()
    ]


@router.post("", response_model=CodeInspectResponse)
async def inspect_code(
    payload: CodeInspectRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> CodeInspectResponse:
    """Run deterministic static checks + AI inspection and rewrite suggestions on a file/snippet."""
    language = detect_code_language(payload.filename, payload.code, payload.language)
    specialist = get_specialist_for_language(
        language, code_hint=payload.code, filename=payload.filename
    )
    static_diags = await asyncio.to_thread(
        run_static_checks,
        payload.code,
        language=language,
        filename=payload.filename,
        scope=payload.scope,
    )

    agent = CodeInspectorAgent(llm)
    output, usage = await agent.inspect(
        code=payload.code,
        language=language,
        filename=payload.filename,
        scope=payload.scope,
        focus=payload.focus,
        static_diagnostics=static_diags,
        instruction=payload.instruction,
        include_rewrite=payload.include_rewrite,
    )

    improved = output.improved_code if payload.include_rewrite else ""
    unified_diff = ""
    if improved and improved.strip() != payload.code.strip():
        label = payload.filename or f"snippet.{language}"
        diff_lines = difflib.unified_diff(
            payload.code.splitlines(keepends=True),
            improved.splitlines(keepends=True),
            fromfile=f"a/{label}",
            tofile=f"b/{label}",
            n=3,
        )
        unified_diff = "".join(diff_lines)

    return CodeInspectResponse(
        detected_language=output.detected_language or language,
        specialist_id=specialist.id,
        specialist_name=specialist.name,
        filename=payload.filename,
        scope=payload.scope,
        health_score=output.health_score,
        summary=output.summary,
        static_diagnostics=static_diags,
        findings=output.findings,
        upgrade_suggestions=output.upgrade_suggestions,
        improved_code=improved,
        rewrite_notes=output.rewrite_notes,
        unified_diff=unified_diff,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        estimated_cost_usd=usage.estimated_cost_usd,
    )
