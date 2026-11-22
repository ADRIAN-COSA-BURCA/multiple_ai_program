"""Simple per-model token pricing table (USD per 1M tokens)."""

from decimal import Decimal

# Rates are USD per 1,000,000 tokens: (input_rate, output_rate).
# Values are approximate reference rates for cost tracking.
MODEL_PRICING_PER_MILLION: dict[str, tuple[Decimal, Decimal]] = {
    "gemini-2.5-flash": (Decimal("0.15"), Decimal("0.60")),
    "gemini-2.5-pro": (Decimal("1.25"), Decimal("10.00")),
    "gemini-2.0-flash": (Decimal("0.10"), Decimal("0.40")),
    "fake-model": (Decimal("0.00"), Decimal("0.00")),
}

_ONE_MILLION = Decimal("1000000")
_QUANT = Decimal("0.000001")


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
    """Estimate USD cost rounded to 6 decimal places."""
    rates = MODEL_PRICING_PER_MILLION.get(model.strip().removeprefix("models/"))
    if rates is None:
        return Decimal("0.000000")
    in_rate, out_rate = rates
    cost = (Decimal(prompt_tokens) * in_rate + Decimal(completion_tokens) * out_rate) / _ONE_MILLION
    return cost.quantize(_QUANT)
