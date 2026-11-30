"""Provider-agnostic LLM client interface and typed response models."""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


def strip_json_fences(text: str) -> str:
    """Strip optional ```json ... ``` markdown fences around JSON responses."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


_FRAGILE_SCHEMA_KEYS = frozenset(
    {"minimum", "maximum", "minLength", "maxLength", "minItems", "maxItems", "default", "title"}
)


def sanitize_json_schema(
    schema_cls: type[BaseModel],
    *,
    inline_refs: bool = True,
    strip_constraints: bool = False,
) -> dict[str, Any]:
    """Produce a provider-safe JSON Schema from a Pydantic model.

    - Optionally inlines ``$defs``/``$ref`` (required by Ollama GBNF and simpler validators).
    - Optionally strips fragile constraint keywords (``minimum``, ``minLength``, ``default``, etc.)
      while Pydantic still enforces them post-parse.
    """
    raw = schema_cls.model_json_schema()
    defs: dict[str, Any] = raw.get("$defs") or {}

    def _walk(node: Any, seen_refs: frozenset[str]) -> Any:
        if isinstance(node, list):
            return [_walk(item, seen_refs) for item in node]
        if not isinstance(node, dict):
            return node

        if inline_refs and "$ref" in node and isinstance(node["$ref"], str):
            ref = node["$ref"]
            if ref.startswith("#/$defs/"):
                name = ref[len("#/$defs/") :]
                if name in defs and name not in seen_refs:
                    merged = dict(defs[name])
                    for k, v in node.items():
                        if k != "$ref":
                            merged[k] = v
                    return _walk(merged, seen_refs | {name})

        out: dict[str, Any] = {}
        for k, v in node.items():
            if inline_refs and k == "$defs":
                continue
            if strip_constraints and k in _FRAGILE_SCHEMA_KEYS:
                continue
            out[k] = _walk(v, seen_refs)
        return out

    return _walk(raw, frozenset())


class LLMError(RuntimeError):
    """Raised when an LLM call fails or returns invalid structured output."""


class LLMImage(BaseModel):
    """Inline image attachment (base64-encoded) for multimodal LLM prompts."""

    data_base64: str
    mime_type: str = "image/png"
    filename: str = ""


class LLMMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str
    images: list[LLMImage] = Field(default_factory=list)


class LLMUsage(BaseModel):
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    estimated_cost_usd: Decimal = Field(default=Decimal("0.000000"))

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def __add__(self, other: "LLMUsage") -> "LLMUsage":
        return LLMUsage(
            prompt_tokens=self.prompt_tokens + other.prompt_tokens,
            completion_tokens=self.completion_tokens + other.completion_tokens,
            estimated_cost_usd=self.estimated_cost_usd + other.estimated_cost_usd,
        )


class LLMResponse[T: BaseModel](BaseModel):
    content: str
    parsed: T | None = None
    usage: LLMUsage = Field(default_factory=LLMUsage)
    model: str
    provider: str


class LLMClient(ABC):
    """Abstract base for all LLM providers (Gemini, OpenAI, Anthropic, Fake)."""

    provider: str
    model: str

    @abstractmethod
    async def generate[T: BaseModel](
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[T] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[T]:
        """Generate a completion, optionally validated against a Pydantic schema."""
