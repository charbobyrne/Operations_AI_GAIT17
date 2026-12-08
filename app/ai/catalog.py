"""The models the T1 comparison may call, with their prices and reasoning settings.

Each profile names one provider model and how it is called. Every profile works within the same
cost-safety limits in app/core/config.py: at most three calls per run, the same input-size cap,
the same output-token cap, the same timeout, and no retries.

Reasoning ("thinking") is switched off wherever the model allows it, so the comparison is
like-for-like with gpt-4.1-mini, which does not reason. gpt-6.2-sol and Claude Opus 5.5 cannot
switch it off; they run at their lowest effort, and their reasoning tokens count toward the same
output cap, so a reply may be cut off. That is recorded as a finding, not worked around.

Prices are USD per one million tokens, standard (non-batch) rates, checked on 2026-12-07 at
developers.openai.com/api/docs/pricing and the Anthropic model table.
"""

from dataclasses import dataclass
from typing import Literal

from app.core.config import Settings

Provider = Literal["openai", "anthropic"]


@dataclass(frozen=True)
class ModelProfile:
    provider: Provider
    model: str
    tier: str
    price_input_per_million: float
    price_output_per_million: float
    # OpenAI: the reasoning effort to send, or None for a model without reasoning (gpt-4.1).
    reasoning_effort: str | None = None
    # Anthropic: the thinking setting to send (None leaves the model's default), and the effort.
    thinking: str | None = None
    effort: str | None = None
    note: str = ""


MODEL_CATALOG: dict[str, ModelProfile] = {
    profile.model: profile
    for profile in (
        ModelProfile(
            "openai", "gpt-4.1-mini", "current", 0.40, 1.60,
            note="The current app model; OpenAI shuts it down on 2027-01-14.",
        ),
        ModelProfile(
            "openai", "gpt-6-luna", "low cost", 0.10, 0.50, reasoning_effort="none",
            note="OpenAI's named replacement for gpt-4.1-mini.",
        ),
        ModelProfile("openai", "gpt-6.1-terra", "middle", 1.00, 5.00, reasoning_effort="none"),
        ModelProfile(
            "openai", "gpt-6.2-sol", "higher", 2.00, 10.00, reasoning_effort="low",
            note="Reasoning cannot be set to none; it runs at low effort.",
        ),
        ModelProfile("anthropic", "claude-haiku-5-5", "low cost", 0.10, 0.50, thinking="disabled"),
        ModelProfile(
            "anthropic", "claude-sonnet-5-5", "higher", 2.00, 10.00, thinking="between_tools",
            note="between_tools is Sonnet 5.5's way to switch thinking off.",
        ),
        ModelProfile(
            "anthropic", "claude-opus-5-5", "highest", 4.00, 20.00, effort="low",
            note="Thinking cannot be switched off; it runs at low effort.",
        ),
    )
}


def settings_for(profile: ModelProfile, settings: Settings) -> Settings:
    """Settings that price estimates and usage at this model's rates; every limit is unchanged."""

    return settings.model_copy(
        update={
            "openai_model_primary": profile.model,
            "openai_model_critic": profile.model,
            "openai_price_input_per_million": profile.price_input_per_million,
            "openai_price_output_per_million": profile.price_output_per_million,
        }
    )
