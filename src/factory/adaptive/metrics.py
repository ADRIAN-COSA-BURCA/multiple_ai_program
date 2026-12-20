"""Evidence-based specialist performance aggregator (AAIE Stage 4).

Enforces minimum sample size (`MIN_EVIDENCE_SAMPLES = 3`) so profiles with too few
observations are explicitly labelled `insufficient_evidence` instead of receiving
inflated performance scores.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.models import SpecialistMetric
from factory.schemas.common import FactoryModel

MIN_EVIDENCE_SAMPLES = 3

EvidenceLabel = Literal["insufficient_evidence", "proven", "needs_review"]


class ProfilePerformanceSummary(FactoryModel):
    profile_key: str
    sample_count: int
    passed_count: int
    sufficient_evidence: bool
    evidence_label: EvidenceLabel
    verified_pass_rate: float | None = None
    avg_duration_ms: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_cost_usd: Decimal = Decimal("0.000000")
    cost_per_success_usd: Decimal | None = None


def _aggregate_rows(profile_key: str, rows: list[SpecialistMetric]) -> ProfilePerformanceSummary:
    n = len(rows)
    if n == 0:
        return ProfilePerformanceSummary(
            profile_key=profile_key,
            sample_count=0,
            passed_count=0,
            sufficient_evidence=False,
            evidence_label="insufficient_evidence",
        )

    passed = sum(1 for r in rows if r.verified_passed)
    total_prompt = sum(r.prompt_tokens for r in rows)
    total_comp = sum(r.completion_tokens for r in rows)
    total_cost = sum((r.estimated_cost_usd for r in rows), Decimal("0.000000"))
    avg_ms = int(sum(r.duration_ms for r in rows) / n)

    sufficient = n >= MIN_EVIDENCE_SAMPLES
    pass_rate = round(passed / n, 4) if sufficient else None
    cost_per_success = (
        (total_cost / Decimal(passed)).quantize(Decimal("0.000001"))
        if sufficient and passed > 0
        else None
    )

    if not sufficient:
        label: EvidenceLabel = "insufficient_evidence"
    elif pass_rate is not None and pass_rate >= 0.75:
        label = "proven"
    else:
        label = "needs_review"

    return ProfilePerformanceSummary(
        profile_key=profile_key,
        sample_count=n,
        passed_count=passed,
        sufficient_evidence=sufficient,
        evidence_label=label,
        verified_pass_rate=pass_rate,
        avg_duration_ms=avg_ms,
        total_prompt_tokens=total_prompt,
        total_completion_tokens=total_comp,
        total_cost_usd=total_cost,
        cost_per_success_usd=cost_per_success,
    )


async def get_profile_performance(
    session: AsyncSession, profile_key: str
) -> ProfilePerformanceSummary:
    stmt = select(SpecialistMetric).where(SpecialistMetric.profile_key == profile_key.strip().lower())
    rows = list((await session.execute(stmt)).scalars().all())
    return _aggregate_rows(profile_key.strip().lower(), rows)


async def list_all_performance_summaries(session: AsyncSession) -> list[ProfilePerformanceSummary]:
    stmt = select(SpecialistMetric).order_by(SpecialistMetric.created_at.desc())
    rows = list((await session.execute(stmt)).scalars().all())
    grouped: dict[str, list[SpecialistMetric]] = {}
    for row in rows:
        grouped.setdefault(row.profile_key, []).append(row)
    summaries = [_aggregate_rows(k, v) for k, v in grouped.items()]
    summaries.sort(key=lambda s: (-s.sample_count, s.profile_key))
    return summaries
