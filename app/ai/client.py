import json
import time
from collections.abc import Callable
from typing import Protocol, TypeVar

from openai import APITimeoutError, OpenAI
from openai.lib._parsing._responses import type_to_text_format_param
from pydantic import BaseModel, ValidationError

from app.ai.catalog import MODEL_CATALOG
from app.core.config import Settings
from app.core.models import AIUsageRecord

ResponseT = TypeVar("ResponseT", bound=BaseModel)


class AIOutputError(RuntimeError):
    """Raised when a model reply is cut off or does not match the stage schema."""


def describe_json_error(error: json.JSONDecodeError, text: str, parts: int = 1) -> str:
    """Where a reply stopped being JSON, without quoting the model's text."""

    detail = f"{error.msg} at character {error.pos} of {len(text)}"
    return f"{detail}, in {parts} text parts" if parts > 1 else detail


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

    def __init__(self, settings: Settings, profile=None) -> None:
        """`profile` (an app.ai.catalog.ModelProfile) picks a comparison model and its reasoning
        setting; without it, the configured models are used with no reasoning parameter."""

        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")
        if profile is not None and profile.provider != "openai":
            raise ValueError(f"{profile.model} is not an OpenAI model.")
        self.settings = settings
        self.profile = profile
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

        payload = evidence.model_dump_json()
        if len(payload) > self.settings.openai_max_input_characters:
            raise ValueError(
                "Evidence payload is too large for the configured API safety limit "
                f"({len(payload)} > {self.settings.openai_max_input_characters} characters)."
            )

        profile = getattr(self, "profile", None)
        if profile is not None:
            model = profile.model
        else:
            model = self.settings.openai_model_critic if critic else self.settings.openai_model_primary
            # A configured model in the catalog gets its reasoning setting (gpt-6.2-sol needs
            # "low"; it rejects "none"). Other models are called without a reasoning parameter.
            profile = MODEL_CATALOG.get(model)
        arguments = {
            "model": model,
            "instructions": instructions,
            "input": payload,
            "text": {"format": type_to_text_format_param(response_type)},
            "max_output_tokens": self.settings.openai_max_output_tokens,
        }
        if profile is not None and profile.reasoning_effort:
            arguments["reasoning"] = {"effort": profile.reasoning_effort}
        self.call_count += 1
        started = time.perf_counter()
        try:
            response = self.client.responses.create(**arguments)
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

        text = response.output_text
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            parts = sum(
                getattr(content, "type", None) == "output_text"
                for item in getattr(response, "output", None) or []
                if getattr(item, "type", None) == "message"
                for content in getattr(item, "content", None) or []
            )
            raise AIOutputError(
                f"The {task} stage returned a reply that is not valid JSON "
                f"({describe_json_error(error, text, parts)}). The run was stopped."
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
