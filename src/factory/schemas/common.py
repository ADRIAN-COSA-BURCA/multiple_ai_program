"""Common enums and base schema classes."""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RunMode(StrEnum):
    BUILD_NEW = "build_new"
    INGEST_EXISTING = "ingest_existing"


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentRole(StrEnum):
    PRODUCT_MANAGER = "product_manager"
    ARCHITECT = "architect"
    TECH_LEAD = "tech_lead"
    BACKEND = "backend"
    FRONTEND = "frontend"
    CODE_ANALYST = "code_analyst"
    QA = "qa"
    SECURITY = "security"
    AUTH = "auth"
    DATABASE_ANALYST = "database_analyst"
    DATABASE_ARCHITECT = "database_architect"
    PROMPT_ANALYST = "prompt_analyst"
    CODE_INSPECTOR = "code_inspector"
    DEVOPS = "devops"
    VISUAL_REWORK = "visual_rework"


class ArtifactType(StrEnum):
    MARKDOWN = "markdown"
    CODE = "code"
    JSON = "json"
    DIAGRAM = "diagram"
    OTHER = "other"


class GateDecisionType(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"


class FactoryModel(BaseModel):
    """Base for all input schemas: strict about unknown fields, trims strings."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ReadModel(BaseModel):
    """Base for output schemas built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    db: Literal["ok", "error"]
