from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables or a local .env file."""

    openai_api_key: str = ""
    # Used only by the T1 model comparison. Claude calls share the openai_* limits below: calls per
    # run, input size, output tokens, and timeout.
    anthropic_api_key: str = ""
    # gpt-6.2-sol replaced gpt-4.1-mini (shut down 2027-01-14) after the T1 comparison; see
    # docs/T1_MODEL_COMPARISON_2026-12-07.md. Its reasoning effort comes from app/ai/catalog.py.
    openai_model_primary: str = "gpt-6.2-sol"
    openai_model_critic: str = "gpt-6.2-sol"
    openai_timeout_seconds: float = Field(default=60, gt=0, le=60)
    openai_max_calls_per_run: int = Field(default=3, ge=1, le=3)
    openai_max_output_tokens: int = Field(default=1000, ge=100, le=1000)
    openai_max_input_characters: int = Field(default=20_000, ge=1_000, le=50_000)
    # USD per one million tokens for the configured models; used only for cost estimates.
    openai_price_input_per_million: float = Field(default=2.00, ge=0, le=100)
    openai_price_output_per_million: float = Field(default=10.00, ge=0, le=400)
    local_ai_enabled: bool = False
    local_ai_base_url: str = "http://localhost:12434/engines/v1"
    local_ai_model: str = "ai/qwen3"
    local_ai_timeout_seconds: float = Field(default=120, gt=0, le=120)
    local_ai_max_output_tokens: int = Field(default=600, ge=100, le=1_000)
    local_ai_max_input_characters: int = Field(default=20_000, ge=2_000, le=40_000)
    local_ai_max_history_messages: int = Field(default=10, ge=0, le=20)
    local_ai_max_question_characters: int = Field(default=1_000, ge=100, le=2_000)

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
