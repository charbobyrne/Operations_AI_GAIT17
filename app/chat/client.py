import json
from typing import Protocol

from openai import OpenAI

from app.chat.models import ChatAnswer, ChatGroundingContext


class LocalChatClient(Protocol):
    def health_check(self) -> bool: ...

    def answer(self, context: ChatGroundingContext) -> ChatAnswer: ...


class DockerModelRunnerClient:
    """Single-call client for Docker Model Runner's OpenAI-compatible API."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_seconds: float,
        max_output_tokens: int,
    ) -> None:
        self.model = model
        self.max_output_tokens = max_output_tokens
        self.client = OpenAI(
            api_key="not-needed",
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            max_retries=0,
        )

    def health_check(self) -> bool:
        self.client.models.list()
        return True

    def answer(self, context: ChatGroundingContext) -> ChatAnswer:
        response_schema = json.dumps(ChatAnswer.model_json_schema(), separators=(",", ":"))
        completion = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a read-only Operations AI report assistant. Answer only from the "
                        "supplied JSON. Never invent statistics, causes, staffing, capacity, or "
                        "bottlenecks. Do not claim to rerun agents or modify the report. Return one "
                        "JSON object with answer, citations, and limitations. Every answer requires "
                        "at least one citation using an exact source and field_path from the JSON. "
                        f"Follow this JSON Schema exactly: {response_schema}"
                        # Qwen3's switch to skip its hidden reasoning, which otherwise spends
                        # about half of the output budget and can cut the JSON answer short.
                        " /no_think"
                    ),
                },
                {"role": "user", "content": context.model_dump_json()},
            ],
            max_tokens=self.max_output_tokens,
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        content = completion.choices[0].message.content
        if not content:
            raise RuntimeError("The local model returned an empty chat response.")
        return ChatAnswer.model_validate_json(content)
