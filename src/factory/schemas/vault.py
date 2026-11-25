"""Schemas for the Universal Code & Asset Vault (v2 with structured metadata & slots)."""

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from factory.schemas.common import FactoryModel, ReadModel

VaultTier = Literal["static", "frontend", "backend", "fullstack", "universal"]


class VaultMetadata(FactoryModel):
    """Lightweight structured metadata index scanned before loading raw file contents."""

    tier: VaultTier = "universal"
    stack: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    tokens_used: list[str] = Field(default_factory=list)
    adaptable_slots: list[str] = Field(default_factory=list)
    exclude_stacks: list[str] = Field(default_factory=list)
    priority: int = Field(default=50, ge=0, le=100)

    @field_validator(
        "stack",
        "dependencies",
        "tokens_used",
        "adaptable_slots",
        "exclude_stacks",
        mode="before",
    )
    @classmethod
    def _coerce_list(cls, v: object) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            val = v.strip()
            if not val or val.lower() == "none":
                return []
            return [item.strip() for item in val.split(",") if item.strip()]
        if isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip() and str(item).strip().lower() != "none"]
        return []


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
    metadata: VaultMetadata = Field(default_factory=VaultMetadata)
    is_active: bool = True


class VaultEntryUpdate(FactoryModel):
    name: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    interface_contract: str | None = Field(default=None, max_length=10000)
    files: dict[str, str] | None = None
    tags: list[str] | None = None
    metadata: VaultMetadata | None = None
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
    metadata: VaultMetadata = Field(default_factory=VaultMetadata)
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
    metadata: VaultMetadata = Field(default_factory=VaultMetadata)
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
    metadata: VaultMetadata = Field(default_factory=VaultMetadata)
    include_paths: list[str] = Field(
        default_factory=list,
        description="Filter specific workspace file paths; empty means include all non-test code/css/html files.",
    )


class VaultBlueprintIngestRequest(FactoryModel):
    """Ingest a Markdown blueprint with YAML frontmatter + fenced code blocks in one step."""

    markdown: str = Field(min_length=10, max_length=500_000)
    overwrite: bool = False


class VaultInjectionSummary(FactoryModel):
    injected_count: int
    injected_files: list[str]
    injected_entries: list[str]
    tokens_saved_estimate: int
    prompt_contracts: list[str]
    manifest_markdown: str = ""
