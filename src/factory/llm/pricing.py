"""Simple per-model token pricing table (USD per 1M tokens)."""

from decimal import Decimal

# Rates are USD per 1,000,000 tokens: (input_rate, output_rate), paid tier, checked
# against https://ai.google.dev/gemini-api/docs/pricing on 2026-11-22. They are used
# for cost *estimates* only; the Flash rates below are introductory until 2026-12-31
# and double from 2027-01-01. Output rates include thinking tokens.
MODEL_PRICING_PER_MILLION: dict[str, tuple[Decimal, Decimal]] = {
    "gemini-3.8-flash": (Decimal("0.75"), Decimal("3.75")),
    "gemini-3.6-flash": (Decimal("0.75"), Decimal("3.75")),
    "gemini-3.5-flash-lite": (Decimal("0.30"), Decimal("2.50")),
    "gpt-4o": (Decimal("2.50"), Decimal("10.00")),
    "gpt-4o-mini": (Decimal("0.15"), Decimal("0.60")),
    "gpt-4.1": (Decimal("2.00"), Decimal("8.00")),
    "gpt-4.1-mini": (Decimal("0.40"), Decimal("1.60")),
    "claude-sonnet-4-5": (Decimal("3.00"), Decimal("15.00")),
    "claude-haiku-4-5": (Decimal("1.00"), Decimal("5.00")),
    "claude-3-5-sonnet-latest": (Decimal("3.00"), Decimal("15.00")),
    # OpenRouter fallback rates (exact usage.cost from OpenRouter takes precedence when present)
    "deepseek/deepseek-v4.1-flash": (Decimal("0.04"), Decimal("0.18")),
    "qwen/qwen3.8-flash-next": (Decimal("0.15"), Decimal("0.50")),
    "qwen/qwen3.8-flash": (Decimal("0.15"), Decimal("0.47")),
    "moonshotai/kimi-k3.1-pro": (Decimal("0.60"), Decimal("8.50")),
    "openrouter/free": (Decimal("0.00"), Decimal("0.00")),
    "fake-model": (Decimal("0.00"), Decimal("0.00")),
}

_ONE_MILLION = Decimal("1000000")
_QUANT = Decimal("0.000001")


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
    """Estimate USD cost rounded to 6 decimal places (0 for unknown models)."""
    rates = MODEL_PRICING_PER_MILLION.get(model.strip().removeprefix("models/"))
    if rates is None:
        return Decimal("0.000000")
    in_rate, out_rate = rates
    cost = (Decimal(prompt_tokens) * in_rate + Decimal(completion_tokens) * out_rate) / _ONE_MILLION
    return cost.quantize(_QUANT)
