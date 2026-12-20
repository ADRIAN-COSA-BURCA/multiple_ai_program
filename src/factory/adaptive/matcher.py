"""Zero-token deterministic capability matcher & genuine gap detector (AAIE Stage 1)."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.catalogue import list_capability_profiles
from factory.adaptive.factory import record_to_detail
from factory.adaptive.schemas import (
    CapabilityMatchResult,
    CapabilityProfileSummary,
    MatchedCandidate,
    TaskMatchRequest,
)
from factory.db.models import SpecialistProfileRecord

# High-specificity technologies/domains that are NOT covered by our 10 built-in specialist packs.
# Detecting these explicitly prevents silently pretending `general` is a Rust/Solidity/Go expert.
_UNCOVERED_DOMAIN_SIGNALS: dict[str, tuple[re.Pattern[str], str]] = {
    "rust_systems": (
        re.compile(r"\b(rust|cargo\.toml|actix|axum|tokio|rocket|wasm-bindgen)\b", re.IGNORECASE),
        "Rust / Cargo systems & backend development",
    ),
    "golang_backend": (
        re.compile(r"\b(golang|go\.mod|gin-gonic|gofiber|goroutine|go\s+microservice)\b", re.IGNORECASE),
        "Go (Golang) backend development",
    ),
    "csharp_dotnet": (
        re.compile(r"\b(c#|csharp|\.net|dotnet|asp\.net|blazor|entity\s+framework)\b", re.IGNORECASE),
        "C# / .NET application development",
    ),
    "ruby_rails": (
        re.compile(r"\b(ruby\s+on\s+rails|rails\s+api|activerecord|gemfile)\b", re.IGNORECASE),
        "Ruby on Rails development",
    ),
    "elixir_phoenix": (
        re.compile(r"\b(elixir|phoenix\s+liveview|ecto|otp\s+genserver)\b", re.IGNORECASE),
        "Elixir / Phoenix development",
    ),
    "solidity_web3": (
        re.compile(r"\b(solidity|smart\s+contract|hardhat|foundry|erc-?20|erc-?721|web3\.js|ethers\.js)\b", re.IGNORECASE),
        "Solidity / Web3 smart contract engineering",
    ),
    "webgl_3d_graphics": (
        re.compile(r"\b(three\.js|webgl|webgpu|glsl|shader|babylon\.js|blender|unity3d|unreal\s+engine|godot)\b", re.IGNORECASE),
        "3D Graphics / WebGL / Game Engine engineering",
    ),
    "ml_deep_learning": (
        re.compile(r"\b(pytorch|tensorflow|keras|hugging\s*face|lora\s+fine-?tuning|cuda\s+kernel|onnx)\b", re.IGNORECASE),
        "Deep Learning / ML model training & inference",
    ),
    "kubernetes_iac": (
        re.compile(r"\b(terraform|helm\s+chart|kubernetes|k8s\s+operator|pulumi|ansible\s+playbook)\b", re.IGNORECASE),
        "Kubernetes / Terraform Infrastructure-as-Code",
    ),
    "graphql_federation": (
        re.compile(r"\b(apollo\s+federation|graphql\s+subgraph|hasura|relay\s+compiler)\b", re.IGNORECASE),
        "GraphQL Federation / Subgraph architecture",
    ),
}

_UNCOVERED_EXTS: dict[str, str] = {
    ".rs": "rust_systems",
    ".go": "golang_backend",
    ".cs": "csharp_dotnet",
    ".rb": "ruby_rails",
    ".ex": "elixir_phoenix",
    ".exs": "elixir_phoenix",
    ".sol": "solidity_web3",
    ".tf": "kubernetes_iac",
    ".glsl": "webgl_3d_graphics",
    ".wgsl": "webgl_3d_graphics",
}

_WORKSPACE_HINTS: dict[str, list[str]] = {
    "static-web": ["web_ui"],
    "dynamic-web": ["python_backend", "node_ts_backend", "react_nextjs", "web_ui", "database_sql"],
    "backend-api": ["python_backend", "node_ts_backend", "java_backend", "php_backend", "database_sql"],
    "mobile-app": ["mobile"],
    "database-studio": ["database_sql"],
    "repo-refactor": ["general"],
}


def _word_match(text: str, token: str) -> bool:
    escaped = re.escape(token.lower())
    return bool(re.search(rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])", text))


def match_task_capabilities(
    request: TaskMatchRequest,
    *,
    extra_profiles: list[CapabilityProfileSummary] | None = None,
) -> CapabilityMatchResult:
    """Deterministically match a task/prompt against built-in + active dynamic specialists (0 tokens)."""
    combined = f"{request.title}\n{request.prompt}".strip()
    lower_text = combined.lower()

    # 1. Distinguish ambiguous / under-specified inputs from genuine capability gaps.
    if len(combined) < 10 and not request.files:
        return CapabilityMatchResult(
            diagnosis_category="ambiguous_input",
            required_capabilities=[],
            uncovered_capabilities=[],
            candidates=[],
            selected_profile_key=None,
            selected_profile_name=None,
            confidence=0.0,
            gap_detected=False,
            gap_reason=None,
            explanation=(
                "Task description is too short to determine required domain capabilities. "
                "Clarify requirements before assigning or creating a specialist."
            ),
            zero_token=True,
        )

    # 2. Extract file extensions.
    file_exts = {
        PurePosixPath(f.replace("\\", "/")).suffix.lower()
        for f in request.files
        if PurePosixPath(f.replace("\\", "/")).suffix
    }

    # 3. Check for explicitly uncovered niche domains (unless an active dynamic profile covers them!).
    active_dynamic = [p for p in (extra_profiles or []) if p.status == "active"]
    covered_by_dynamic: set[str] = set()
    for dp in active_dynamic:
        covered_by_dynamic.add(dp.profile_key.lower())
        for c in dp.capabilities:
            covered_by_dynamic.add(c.lower())

    uncovered_keys: list[str] = []
    uncovered_labels: list[str] = []
    for cap_key, (pattern, label) in _UNCOVERED_DOMAIN_SIGNALS.items():
        if pattern.search(combined) and cap_key not in covered_by_dynamic:
            uncovered_keys.append(cap_key)
            uncovered_labels.append(label)
    for ext in sorted(file_exts):
        cap_key = _UNCOVERED_EXTS.get(ext)
        if cap_key and cap_key not in covered_by_dynamic and cap_key not in uncovered_keys:
            uncovered_keys.append(cap_key)
            uncovered_labels.append(_UNCOVERED_DOMAIN_SIGNALS[cap_key][1])

    # 4. Score built-in + active dynamic specialist packs deterministically.
    specialists = list_capability_profiles(source="builtin_specialist") + active_dynamic
    candidates: list[MatchedCandidate] = []
    required_caps: set[str] = set(uncovered_keys)

    ws_boosts = _WORKSPACE_HINTS.get((request.workspace_profile or "").strip().lower(), [])

    for prof in specialists:
        if prof.profile_key == "general":
            continue
        score = 0.0
        signals: list[str] = []

        for ext in prof.extensions:
            if ext.lower() in file_exts:
                score += 4.0
                signals.append(f"extension:{ext}")
                required_caps.add(prof.profile_key)

        for lang in prof.languages:
            if _word_match(lower_text, lang):
                score += 3.0
                signals.append(f"language:{lang}")
                required_caps.add(lang)

        for kw in prof.stack_tags:
            if kw in prof.languages:
                continue
            if _word_match(lower_text, kw):
                score += 2.0
                signals.append(f"keyword:{kw}")
                required_caps.add(kw)

        if prof.profile_key in ws_boosts:
            score += 1.5
            signals.append(f"workspace:{request.workspace_profile}")

        if request.preferred_role and request.preferred_role in prof.compatible_roles:
            score += 0.5
            signals.append(f"role:{request.preferred_role}")

        if score > 0:
            candidates.append(
                MatchedCandidate(
                    profile_key=prof.profile_key,
                    name=prof.name,
                    domain=prof.domain,
                    source=prof.source,
                    score=round(score, 2),
                    matched_signals=signals,
                )
            )

    candidates.sort(key=lambda c: (-c.score, c.profile_key))

    # 5. Decide coverage vs genuine capability gap.
    if uncovered_keys:
        top = candidates[0] if candidates else None
        gap_reason = (
            f"Detected specialized domain(s) not covered by the 10 built-in specialist packs: "
            f"{', '.join(uncovered_labels)}."
        )
        return CapabilityMatchResult(
            diagnosis_category="capability_gap",
            required_capabilities=sorted(required_caps),
            uncovered_capabilities=sorted(uncovered_keys),
            candidates=candidates[:5],
            selected_profile_key=top.profile_key if top else None,
            selected_profile_name=top.name if top else None,
            confidence=0.25 if top else 0.0,
            gap_detected=True,
            gap_reason=gap_reason,
            explanation=(
                f"{gap_reason} Recommend drafting a validated declarative specialist profile "
                f"(Stage 2) rather than falling back silently to a generic prompt."
            ),
            zero_token=True,
        )

    if candidates:
        top = candidates[0]
        confidence = round(min(0.98, 0.45 + (top.score * 0.08)), 2)
        return CapabilityMatchResult(
            diagnosis_category="covered",
            required_capabilities=sorted(required_caps or {top.profile_key}),
            uncovered_capabilities=[],
            candidates=candidates[:5],
            selected_profile_key=top.profile_key,
            selected_profile_name=top.name,
            confidence=confidence,
            gap_detected=False,
            gap_reason=None,
            explanation=(
                f"Matched existing built-in specialist '{top.name}' (score {top.score}) "
                f"via signals: {', '.join(top.matched_signals[:6])}. No new agent needed."
            ),
            zero_token=True,
        )

    # Fallback to general specialist when no specific stack keywords were mentioned
    return CapabilityMatchResult(
        diagnosis_category="covered",
        required_capabilities=["general"],
        uncovered_capabilities=[],
        candidates=[
            MatchedCandidate(
                profile_key="general",
                name="Principal Software Engineer (Generalist)",
                domain="general",
                source="builtin_specialist",
                score=1.0,
                matched_signals=["fallback:general"],
            )
        ],
        selected_profile_key="general",
        selected_profile_name="Principal Software Engineer (Generalist)",
        confidence=0.5,
        gap_detected=False,
        gap_reason=None,
        explanation=(
            "No stack-specific keywords or file extensions detected; routed to the built-in "
            "Generalist specialist pack without creating a new profile."
        ),
        zero_token=True,
    )


async def match_task_capabilities_with_db(
    session: AsyncSession, request: TaskMatchRequest
) -> CapabilityMatchResult:
    """Run zero-token matching across built-in packs + active persisted dynamic profiles."""
    stmt = (
        select(SpecialistProfileRecord)
        .where(SpecialistProfileRecord.status == "active")
        .order_by(SpecialistProfileRecord.version.desc())
    )
    records = list((await session.execute(stmt)).scalars().all())
    # Deduplicate by profile_key keeping latest active version
    seen: set[str] = set()
    dynamic_summaries: list[CapabilityProfileSummary] = []
    for rec in records:
        if rec.profile_key in seen:
            continue
        seen.add(rec.profile_key)
        detail = record_to_detail(rec)
        dynamic_summaries.append(
            CapabilityProfileSummary(
                **detail.model_dump(
                    exclude={
                        "build_instructions",
                        "inspection_checklist",
                        "security_rules",
                        "validation_evidence",
                    }
                )
            )
        )
    return match_task_capabilities(request, extra_profiles=dynamic_summaries)
