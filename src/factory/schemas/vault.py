"""Schemas for the Universal Code & Asset Vault."""

from datetime import datetime
from typing import Any

from pydantic import Field

from factory.schemas.common import FactoryModel, ReadModel


class VaultEntryCreate(FactoryModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,118}[a-z0-9]$")
    category: str = Field(pattern=r"^[a-z0-9_-]{1,50}$")
    language: str = Field(pattern=r"^[a-z0-9_+-]{1,50}$")
    tags: list[str] = Field(default_factory=list)
    description: str = Field(min_length=1, max_length=5000)
    interface_contract: str = Field(
        min_length=1,
        max_length=10000,
        description="Concise usage interface or contract passed to agents so they can reuse files without re-generating them.",
    )
    files: dict[str, str] = Field(
        min_length=1,
        description="Map of relative destination paths to text file content (e.g. {'frontend/css/tokens.css': '...'}).",
    )
    is_active: bool = True


class VaultEntryUpdate(FactoryModel):
    name: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    interface_contract: str | None = Field(default=None, max_length=10000)
    files: dict[str, str] | None = None
    tags: list[str] | None = None
    is_active: bool | None = None


class VaultEntryRead(ReadModel):
    name: str
    slug: str
    category: str
    language: str
    tags: list[str] | None = None
    description: str
    interface_contract: str
    files: dict[str, str]
    is_builtin: bool
    is_active: bool
    file_count: int = 0
    total_bytes: int = 0
    updated_at: datetime


class VaultEntrySummary(ReadModel):
    name: str
    slug: str
    category: str
    language: str
    tags: list[str] | None = None
    description: str
    is_builtin: bool
    is_active: bool
    file_count: int
    total_bytes: int
    updated_at: datetime


class VaultIngestFromRunRequest(FactoryModel):
    run_id: str
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{1,118}[a-z0-9]$")
    category: str = Field(default="custom", pattern=r"^[a-z0-9_-]{1,50}$")
    language: str = Field(default="mixed", pattern=r"^[a-z0-9_+-]{1,50}$")
    tags: list[str] = Field(default_factory=list)
    description: str = Field(min_length=1, max_length=5000)
    interface_contract: str = Field(min_length=1, max_length=10000)
    include_paths: list[str] = Field(
        default_factory=list,
        description="Filter specific workspace file paths; empty means include all non-test code/css/html files.",
    )


class VaultInjectionSummary(FactoryModel):
    injected_count: int
    injected_files: list[str]
    injected_entries: list[str]
    tokens_saved_estimate: int
    prompt_contracts: list[str]
