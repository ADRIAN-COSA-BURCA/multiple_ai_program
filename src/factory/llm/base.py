"""Provider-agnostic LLM client interface and typed response models."""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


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
