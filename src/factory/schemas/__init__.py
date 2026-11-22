"""Shared Pydantic v2 schemas (API + agents + persistence boundary)."""

from factory.schemas.artifact import ArtifactContentRead, ArtifactCreate, ArtifactRead
from factory.schemas.common import (
    AgentRole,
    ArtifactType,
    GateDecisionType,
    HealthResponse,
    RunMode,
    RunStatus,
    TaskStatus,
)
from factory.schemas.run import (
    ApplyFixesRequest,
    DiffFileRead,
    DiffHunkRead,
    DiffLineRead,
    GateDecisionCreate,
    GateDecisionRead,
    GateDecisionSubmit,
    RunCreate,
    RunDetailRead,
    RunDiffRead,
    RunRead,
    TestSuiteVerdictRead,
)
from factory.schemas.task import TaskCreate, TaskRead

__all__ = [
    "AgentRole",
    "ApplyFixesRequest",
    "ArtifactContentRead",
    "ArtifactCreate",
    "ArtifactRead",
    "ArtifactType",
    "DiffFileRead",
    "DiffHunkRead",
    "DiffLineRead",
    "GateDecisionCreate",
    "GateDecisionRead",
    "GateDecisionSubmit",
    "GateDecisionType",
    "HealthResponse",
    "RunCreate",
    "RunDetailRead",
    "RunDiffRead",
    "RunMode",
    "RunRead",
    "RunStatus",
    "TaskCreate",
    "TaskRead",
    "TaskStatus",
    "TestSuiteVerdictRead",
]
