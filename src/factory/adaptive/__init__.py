"""Adaptive Agent Intelligence Engine (AAIE v2.0).

Stage 1 provides the canonical capability catalogue and zero-token deterministic
capability matcher over built-in specialist packs and pipeline agent roles.
"""

from factory.adaptive.catalogue import (
    get_capability_taxonomy,
    get_profile_summary,
    list_capability_profiles,
)
from factory.adaptive.matcher import match_task_capabilities
from factory.adaptive.schemas import (
    AdaptiveConfigRead,
    CapabilityCatalogueResponse,
    CapabilityMatchResult,
    CapabilityProfileDetail,
    CapabilityProfileSummary,
    MatchedCandidate,
    TaskMatchRequest,
)

__all__ = [
    "AdaptiveConfigRead",
    "CapabilityCatalogueResponse",
    "CapabilityMatchResult",
    "CapabilityProfileDetail",
    "CapabilityProfileSummary",
    "MatchedCandidate",
    "TaskMatchRequest",
    "get_capability_taxonomy",
    "get_profile_summary",
    "list_capability_profiles",
    "match_task_capabilities",
]
