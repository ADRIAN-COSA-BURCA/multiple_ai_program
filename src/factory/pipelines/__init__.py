"""Pipeline definitions and the run executor."""

from factory.pipelines.build_new import (
    BUILD_NEW_STEPS,
    DESIGN_REVIEW_GATE,
    STATIC_BUILD_STEPS,
    build_registry,
)
from factory.pipelines.ingest_existing import GAP_REVIEW_GATE, INGEST_EXISTING_STEPS
from factory.pipelines.iterate import (
    IteratePreconditionError,
    check_iterate_preconditions,
    execute_iterate_run,
    execute_iterate_run_in_background,
)
from factory.pipelines.refactor import (
    RefactorPreconditionError,
    RefactorScopeError,
    build_run_diff_payload,
    check_apply_preconditions,
    compute_tree_digest,
    execute_apply_fixes,
    execute_apply_fixes_in_background,
    parse_approved_scope,
)
from factory.pipelines.runner import (
    PipelineNotAvailableError,
    execute_run,
    execute_run_in_background,
    gate_names_for,
    steps_for,
)

__all__ = [
    "BUILD_NEW_STEPS",
    "DESIGN_REVIEW_GATE",
    "GAP_REVIEW_GATE",
    "INGEST_EXISTING_STEPS",
    "IteratePreconditionError",
    "PipelineNotAvailableError",
    "RefactorPreconditionError",
    "RefactorScopeError",
    "build_registry",
    "build_run_diff_payload",
    "check_apply_preconditions",
    "check_iterate_preconditions",
    "compute_tree_digest",
    "execute_apply_fixes",
    "execute_apply_fixes_in_background",
    "execute_iterate_run",
    "execute_iterate_run_in_background",
    "execute_run",
    "execute_run_in_background",
    "gate_names_for",
    "parse_approved_scope",
    "steps_for",
]
