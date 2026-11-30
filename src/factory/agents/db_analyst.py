"""DatabaseAnalystAgent: Principal DBA pre-flight clarifier for Database Studio."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole
from factory.schemas.database_studio import (
    DatabaseStudioConfig,
    DbAnalysisOutput,
    DbDomainPreset,
)

_DB_REGISTRY_PATH = Path(__file__).resolve().parent.parent / "schemas" / "db_registry.json"
DB_SUFFICIENCY_THRESHOLD = 85


@lru_cache(maxsize=1)
def load_db_registry() -> dict[str, Any]:
    return json.loads(_DB_REGISTRY_PATH.read_text(encoding="utf-8"))


def _kw_in_text(kw: str, text: str) -> bool:
    return bool(re.search(rf"\b{re.escape(kw.lower())}\b", text))


def detect_db_domain_from_prompt(
    prompt: str, registry: dict[str, Any] | None = None
) -> tuple[DbDomainPreset, float]:
    """Deterministic word-boundary keyword classifier returning (preset_id, confidence)."""
    reg = registry or load_db_registry()
    text = (prompt or "").lower()
    scores: list[tuple[int, DbDomainPreset]] = []
    for preset_id, preset in reg["presets"].items():
        if preset_id == "custom":
            continue
        det = preset.get("detect", {})
        strong = sum(1 for kw in det.get("strong", []) if _kw_in_text(kw, text))
        weak = sum(1 for kw in det.get("weak", []) if _kw_in_text(kw, text))
        neg = sum(1 for kw in det.get("negative", []) if _kw_in_text(kw, text))
        raw = 3 * strong + weak - 4 * neg
        scores.append((raw, preset_id))
    scores.sort(key=lambda x: x[0], reverse=True)
    if scores and scores[0][0] >= 3:
        runner = scores[1][0] if len(scores) > 1 else 0
        if scores[0][0] - runner >= 2:
            conf = min(0.95, 0.55 + (scores[0][0] - runner) * 0.06)
            return scores[0][1], round(conf, 2)
    return "custom", 0.0


def format_db_config_brief(config: DatabaseStudioConfig) -> str:
    """Compile DatabaseStudioConfig into a crisp DBA specification block."""
    reg = load_db_registry()
    engine_info = reg["engines"][config.engine]
    preset_info = reg["presets"][config.domain_preset]
    f = config.features
    enabled_feats = [
        name
        for name, on in [
            ("timestamps (created_at/updated_at)", f.timestamps),
            ("soft deletes (deleted_at)", f.soft_deletes),
            ("audit_logs table", f.audit_logs),
            ("audit triggers", f.audit_triggers),
            ("full-text search indexes", f.fulltext_indexes),
            ("strict FK & CHECK constraints", f.strict_constraints),
            ("reporting views", f.views_and_reports),
        ]
        if on
    ]
    lines = [
        "# Database Studio Configuration",
        f"- **Mode**: `{config.mode}`",
        f"- **Engine**: {engine_info['label']} (`{config.engine}`) — {engine_info['dialect_notes']}",
        f"- **Domain Preset**: {preset_info['label']} (`{config.domain_preset}`)",
        f"- **Normalization**: `{config.normalization}` · **Primary Key**: `{config.primary_key}`",
        f"- **Auth & Access**: `{config.auth_mode}`",
        f"- **Seed Data**: `{config.seed_mode}` · **Export Format**: `{config.export_format}`",
        f"- **Enabled Features**: {', '.join(enabled_feats) if enabled_feats else 'minimal'}",
    ]
    if config.locked_fields:
        lines.append(f"- **User-Locked Fields (DO NOT re-ask)**: {', '.join(config.locked_fields)}")
    if config.delegated_fields:
        lines.append(f"- **Delegated to AI (use best practice)**: {', '.join(config.delegated_fields)}")
    return "\n".join(lines)


class DatabaseAnalystAgent(BaseAgent[DbAnalysisOutput]):
    """Principal DBA pre-flight analyst: scores DB readiness & asks high-signal questions."""

    role = AgentRole.DATABASE_ANALYST
    output_schema = DbAnalysisOutput
    temperature = 0.2
    system_prompt = (
        "You are a Principal Database Architect and Data Modeling Expert (MySQL 8.4, PostgreSQL 16, "
        "SQLite 3, MariaDB, SQL Server, MongoDB).\n"
        "Your job is the mandatory pre-flight analysis for Database Studio. Decide whether the user's "
        "database specification + Database Studio Configuration is concrete enough to design a "
        "production-grade database WITHOUT guessing critical business rules.\n\n"
        "READINESS RUBRIC (0-100, 20 points per dimension):\n"
        "1. Core entities & relationships (20): primary tables, 1:N / M:N links, domain workflows.\n"
        "2. Target engine, keys & normalization (20): engine dialect, PK strategy, 3NF/BCNF/Star.\n"
        "3. Auth, roles & tenancy (20): none vs admin vs RBAC vs multi-tenant org isolation.\n"
        "4. Lifecycle, audit & constraints (20): timestamps, soft deletes, audit logs, monetary precision.\n"
        "5. Seed data & delivery format (20): SQL DDL, up/down migrations, demo seed volume, ORM export.\n\n"
        "RULES:\n"
        "- NEVER ask about anything already specified in '# Database Studio Configuration' or "
        "'User-Locked Fields' or '## Clarified Answers'.\n"
        "- If is_sufficient=false (readiness_score < 85 or critical domain rules missing), ask 2-5 "
        "high-signal, domain-specific DBA questions with 2-4 concrete clickable options and a "
        "recommended default (e.g., for a car dealership: multi-branch lots? price history? trade-ins?).\n"
        "- Always populate `proposed_entities` (5-12 core tables with 3-5 key columns each) so the "
        "user can preview the data model immediately.\n"
        "- If is_sufficient=true, return `questions: []`, `missing_details: []`, and a clean "
        "`refined_specification` ready for DatabaseArchitectAgent."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        parts = [
            f"Project Slug: {ctx.project_name}",
            f"Task: {ctx.task_title}",
            "",
            "## User Database Request",
            ctx.prompt,
        ]
        if ctx.prior_artifacts.get("existing_schema"):
            parts.extend(
                [
                    "",
                    "## Existing Uploaded Schema / DDL (Audit / Upgrade Mode)",
                    ctx.prior_artifacts["existing_schema"][:30_000],
                ]
            )
        parts.append("\nAnalyze database readiness, preview proposed entities, and ask only unanswered DBA questions.")
        return "\n".join(parts)

    def to_result(self, parsed: DbAnalysisOutput, usage: LLMUsage) -> AgentResult:
        # Enforce gate consistency
        if parsed.readiness_score < DB_SUFFICIENCY_THRESHOLD:
            parsed.is_sufficient = False
        if parsed.is_sufficient:
            parsed.questions = []
            parsed.missing_details = []
        else:
            parsed.questions = [
                q.model_copy(update={"options": q.options[:4]}) for q in parsed.questions[:5]
            ]
            if not parsed.questions:
                from factory.schemas.database_studio import DbClarifyingQuestion

                detail_hint = (
                    parsed.missing_details[0]
                    if parsed.missing_details
                    else "core entities, key relationships, and expected scale"
                )
                parsed.questions = [
                    DbClarifyingQuestion(
                        id="q1",
                        question=f"Please clarify {detail_hint} so we can finalize the schema.",
                        why="Required to reach 85+ schema readiness before DDL generation.",
                        options=["Use standard 3NF best practices", "Keep minimal MVP tables"],
                        recommended="Use standard 3NF best practices",
                    )
                ]
        return AgentResult(
            summary=parsed.understanding,
            artifacts=[],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
