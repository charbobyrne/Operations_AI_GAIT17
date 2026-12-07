import json
import time
from collections.abc import Callable
from typing import Protocol, TypeVar

from openai import APITimeoutError, OpenAI
from openai.lib._parsing._responses import type_to_text_format_param
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.core.models import AIUsageRecord

ResponseT = TypeVar("ResponseT", bound=BaseModel)


class AIOutputError(RuntimeError):
    """Raised when a model reply is cut off or does not match the stage schema."""


def describe_validation_errors(error: ValidationError, limit: int = 3) -> str:
    """Field locations and messages only; never echoes the model's reply text."""

    parts = []
    for item in error.errors(include_input=False, include_url=False)[:limit]:
        location = ".".join(str(part) for part in item["loc"]) or "report"
        parts.append(f"{location}: {item['msg']}")
    return "; ".join(parts)


class AIClient(Protocol):
    """Provider-neutral contract used by AI stages."""

    usage_records: list[AIUsageRecord]

    def generate(
        self,
        *,
        task: str,
        instructions: str,
        evidence: BaseModel,
        response_type: type[ResponseT],
        critic: bool = False,
        prepare: Callable[[dict], dict] | None = None,
    ) -> ResponseT: ...


class OpenAIClient:
    """OpenAI Responses API adapter with Pydantic structured outputs.

    Usage is recorded for every completed request, including replies that are cut off or fail
    schema validation, so spent tokens are never hidden. Failures are raised, never retried.
    """

    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")
        self.settings = settings
        self.client = OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.openai_timeout_seconds,
            max_retries=0,
        )
        self.usage_records: list[AIUsageRecord] = []
        self.call_count = 0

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
        if self.call_count >= self.settings.openai_max_calls_per_run:
            raise RuntimeError(
                f"API call budget exhausted: this run allows at most "
                f"{self.settings.openai_max_calls_per_run} calls."
            )

        payload = evidence.model_dump_json(indent=2)
        if len(payload) > self.settings.openai_max_input_characters:
            raise ValueError(
                "Evidence payload is too large for the configured API safety limit "
                f"({len(payload)} > {self.settings.openai_max_input_characters} characters)."
            )

        model = self.settings.openai_model_critic if critic else self.settings.openai_model_primary
        self.call_count += 1
        started = time.perf_counter()
        try:
            response = self.client.responses.create(
                model=model,
                instructions=instructions,
                input=payload,
                text={"format": type_to_text_format_param(response_type)},
                max_output_tokens=self.settings.openai_max_output_tokens,
            )
        except APITimeoutError as error:
            raise AIOutputError(
                f"The {task} stage did not answer within the "
                f"{self.settings.openai_timeout_seconds:g}-second timeout. The run was stopped; "
                "no retry was made. OpenAI may still bill this call, but its token use is unknown."
            ) from error
        self._record_usage(task, model, response, time.perf_counter() - started)

        incomplete = getattr(response, "incomplete_details", None)
        if getattr(response, "status", None) == "incomplete" or incomplete is not None:
            reason = getattr(incomplete, "reason", None) or "unknown reason"
            if reason == "max_output_tokens":
                raise AIOutputError(
                    f"The {task} stage reached the {self.settings.openai_max_output_tokens}-token "
                    "output limit before finishing its report. The run was stopped; no further "
                    "calls were made."
                )
            raise AIOutputError(f"The {task} stage returned an incomplete reply ({reason}).")

        try:
            data = json.loads(response.output_text)
        except json.JSONDecodeError as error:
            raise AIOutputError(
                f"The {task} stage returned a reply that is not valid JSON. The run was stopped."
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

    def _record_usage(self, task: str, model: str, response: object, latency: float) -> None:
        usage = getattr(response, "usage", None)
        self.usage_records.append(
            AIUsageRecord(
                task=task,
                model=model,
                input_tokens=getattr(usage, "input_tokens", 0) if usage else 0,
                output_tokens=getattr(usage, "output_tokens", 0) if usage else 0,
                total_tokens=getattr(usage, "total_tokens", 0) if usage else 0,
                latency_seconds=round(latency, 2),
            )
        )
