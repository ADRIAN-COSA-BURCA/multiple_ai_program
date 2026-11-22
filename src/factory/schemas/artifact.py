"""Versioned artifact (document / code file produced by an agent) schemas."""

from pathlib import PurePosixPath
from uuid import UUID

from pydantic import Field, field_validator

from factory.schemas.common import ArtifactType, FactoryModel, ReadModel


class ArtifactCreate(FactoryModel):
    run_id: UUID
    task_id: UUID | None = None
    name: str = Field(min_length=1, max_length=200)
    artifact_type: ArtifactType
    version: int = Field(default=1, ge=1)
    path: str = Field(min_length=1, max_length=500, description="Relative to the run workspace")
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)

    @field_validator("path")
    @classmethod
    def _safe_relative_path(cls, value: str) -> str:
        normalised = value.replace("\\", "/")
        p = PurePosixPath(normalised)
        if p.is_absolute() or ".." in p.parts or (len(normalised) > 1 and normalised[1] == ":"):
            raise ValueError("path must be relative and stay inside the workspace")
        return normalised


class ArtifactRead(ReadModel):
    run_id: UUID
    task_id: UUID | None
    name: str
    artifact_type: ArtifactType
    version: int
    path: str
    content_sha256: str
    size_bytes: int


class ArtifactContentRead(ArtifactRead):
    content: str
