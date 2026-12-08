"""Claude adapter for the T1 model comparison, under the same cost-safety limits as OpenAI.

It implements the AIClient contract: one Messages API request per stage, with the stage's
Pydantic schema as a structured-output format. The limits are the project's shared ones in
app/core/config.py: at most three calls per run, the input-size cap, the output-token cap
(`max_tokens`), the timeout, and no retries (`max_retries=0`). Server-side refusal fallbacks
are not enabled: they would re-run a declined request on another model, which is an automatic
second call that the cost rules forbid and would blur which model wrote the report. A refusal
stops the stage instead.
"""

import json
import time
from collections.abc import Callable

import anthropic
from pydantic import BaseModel, ValidationError

from app.ai.catalog import ModelProfile
from app.ai.client import (
    AIOutputError,
    ResponseT,
    describe_json_error,
    describe_validation_errors,
)
from app.core.config import Settings
from app.core.models import AIUsageRecord


class AnthropicClient:
    """One bounded Claude call per stage; failures are raised, never retried."""

    def __init__(self, settings: Settings, profile: ModelProfile) -> None:
        if profile.provider != "anthropic":
            raise ValueError(f"{profile.model} is not an Anthropic model.")
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not configured.")
        self.settings = settings
        self.profile = profile
        self.client = anthropic.Anthropic(
            api_key=settings.anthropic_api_key,
            timeout=settings.openai_timeout_seconds,
            max_retries=0,
        )
        self.usage_records: list[AIUsageRecord] = []
        self.call_count = 0

    def request(self, instructions: str, payload: str, response_type: type[BaseModel]) -> dict:
        """The Messages API arguments for one stage call."""

        output_config: dict = {
            "format": {
                "type": "json_schema",
                "schema": anthropic.transform_schema(response_type.model_json_schema()),
            }
        }
        if self.profile.effort:
            output_config["effort"] = self.profile.effort
        arguments = {
            "model": self.profile.model,
            "max_tokens": self.settings.openai_max_output_tokens,
            "system": instructions,
            "messages": [{"role": "user", "content": payload}],
            "output_config": output_config,
        }
        if self.profile.thinking:
            arguments["thinking"] = {"type": self.profile.thinking}
        return arguments

    def generate(
        self,
        *,
        task: str,
        instructions: str,
        evidence: BaseModel,
        response_type: type[ResponseT],
        critic: bool = False,
        prepare: Callable[[dict], dict] | None = None,
    ) -> ResponseT:
        limit = self.settings.openai_max_calls_per_run
        if self.call_count >= limit:
            raise RuntimeError(f"API call budget exhausted: this run allows at most {limit} calls.")
        payload = evidence.model_dump_json()
        if len(payload) > self.settings.openai_max_input_characters:
            raise ValueError(
                "Evidence payload is too large for the configured API safety limit "
                f"({len(payload)} > {self.settings.openai_max_input_characters} characters)."
            )

        self.call_count += 1
        started = time.perf_counter()
        try:
            response = self.client.messages.create(**self.request(instructions, payload, response_type))
        except anthropic.APITimeoutError as error:
            raise AIOutputError(
                f"The {task} stage did not answer within the "
                f"{self.settings.openai_timeout_seconds:g}-second timeout. The run was stopped; "
                "no retry was made. Anthropic may still bill this call, but its token use is unknown."
            ) from error
        except anthropic.APIStatusError as error:
            raise AIOutputError(
                f"The {task} stage was rejected by the Anthropic API (HTTP {error.status_code}, "
                f"{type(error).__name__}). The run was stopped; no retry was made."
            ) from error
        except anthropic.APIConnectionError as error:
            raise AIOutputError(
                f"The {task} stage could not reach the Anthropic API. The run was stopped."
            ) from error
        self._record_usage(task, response, time.perf_counter() - started)

        if response.stop_reason == "refusal":
            raise AIOutputError(f"The {task} stage was declined by the model (refusal). The run was stopped.")
        if response.stop_reason == "max_tokens":
            raise AIOutputError(
                f"The {task} stage reached the {self.settings.openai_max_output_tokens}-token output "
                "limit before finishing its report. The run was stopped; no further calls were made."
            )
        texts = [block.text for block in response.content if block.type == "text"]
        if not texts:
            raise AIOutputError(f"The {task} stage returned no text. The run was stopped.")
        text = "".join(texts)
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            raise AIOutputError(
                f"The {task} stage returned a reply that is not valid JSON "
                f"({describe_json_error(error, text, len(texts))}). The run was stopped."
            ) from error
        if prepare is not None and isinstance(data, dict):
            data = prepare(data)
        try:
            return response_type.model_validate(data)
        except ValidationError as error:
            raise AIOutputError(
                f"The {task} stage returned a report that does not match its schema "
                f"({error.error_count()} validation error(s): {describe_validation_errors(error)}). "
                "The run was stopped."
            ) from error

    def _record_usage(self, task: str, response: object, latency: float) -> None:
        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", 0) or 0 if usage else 0
        output_tokens = getattr(usage, "output_tokens", 0) or 0 if usage else 0
        self.usage_records.append(
            AIUsageRecord(
                task=task,
                model=self.profile.model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
                latency_seconds=round(latency, 2),
            )
        )
