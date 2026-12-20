"""Adaptive Agent Intelligence Engine (AAIE v2.0).

Stage 1: Canonical capability catalogue & zero-token deterministic matcher.
Stage 2: Declarative Specialist Profile Factory, policy validator & lifecycle engine.
"""

from factory.adaptive.catalogue import (
    get_capability_taxonomy,
    get_profile_detail_with_db,
    get_profile_summary,
    list_capability_profiles,
    list_capability_profiles_with_db,
)
from factory.adaptive.failures import (
    FailureClassification,
    FailureClassifyRequest,
    classify_failure,
)
from factory.adaptive.factory import (
    draft_specialist_profile,
    record_to_detail,
    transition_profile_status,
    validate_profile_record,
)
from factory.adaptive.matcher import match_task_capabilities, match_task_capabilities_with_db
from factory.adaptive.metrics import (
    MIN_EVIDENCE_SAMPLES,
    ProfilePerformanceSummary,
    get_profile_performance,
    list_all_performance_summaries,
)
from factory.adaptive.runtime import (
    AdaptiveDecisionRead,
    record_failure_diagnosis,
    record_task_metric,
    resolve_adaptive_context,
)
from factory.adaptive.schemas import (
    AdaptiveConfigRead,
    CapabilityCatalogueResponse,
    CapabilityMatchResult,
    CapabilityProfileDetail,
    CapabilityProfileSummary,
    MatchedCandidate,
    ProfileDraftRequest,
    TaskMatchRequest,
    ValidationCheck,
    ValidationResult,
)

__all__ = [
    "AdaptiveConfigRead",
    "CapabilityCatalogueResponse",
    "CapabilityMatchResult",
    "CapabilityProfileDetail",
    "CapabilityProfileSummary",
    "MatchedCandidate",
    "ProfileDraftRequest",
    "TaskMatchRequest",
    "ValidationCheck",
    "ValidationResult",
    "draft_specialist_profile",
    "get_capability_taxonomy",
    "get_profile_detail_with_db",
    "get_profile_summary",
    "list_capability_profiles",
    "list_capability_profiles_with_db",
    "match_task_capabilities",
    "match_task_capabilities_with_db",
    "record_to_detail",
    "transition_profile_status",
    "validate_profile_record",
]
