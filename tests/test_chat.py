import pandas as pd
import pytest

from app.chat.grounding import ChatGroundingError, resolve_field_path
from app.chat.models import ChatAnswer, ChatCitation, ChatGroundingContext, ChatMessage
from app.chat.service import ReportChatService
from app.orchestration.pipeline import run_pipeline


class FakeLocalChatClient:
    def __init__(self, answer: ChatAnswer) -> None:
        self.response = answer
        self.calls = 0
        self.context: ChatGroundingContext | None = None

    def health_check(self) -> bool:
        return True

    def answer(self, context: ChatGroundingContext) -> ChatAnswer:
        self.calls += 1
        self.context = context
        return self.response


def pipeline_result():
    return run_pipeline(pd.DataFrame({"duration": [10, 20, 30, 40, 50]}), "duration", "seconds")


def grounded_answer(path: str = "statistics.mean") -> ChatAnswer:
    return ChatAnswer(
        answer="The observed mean is available in the deterministic evidence.",
        citations=[
            ChatCitation(
                source="evidence",
                field_path=path,
                explanation="This field contains the computed mean.",
            )
        ],
    )


def test_local_client_turns_off_qwen3_thinking_in_one_bounded_call() -> None:
    from types import SimpleNamespace

    from app.chat.client import DockerModelRunnerClient

    client = DockerModelRunnerClient(
        base_url="http://localhost:12434/engines/v1",
        model="ai/qwen3",
        timeout_seconds=5,
        max_output_tokens=600,
    )
    requests = []

    def create(**kwargs):
        requests.append(kwargs)
        message = SimpleNamespace(content=grounded_answer().model_dump_json())
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    client.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    client.answer(SimpleNamespace(model_dump_json=lambda: "{}"))

    assert len(requests) == 1
    assert requests[0]["messages"][0]["content"].endswith("/no_think")
    assert requests[0]["max_tokens"] == 600


def test_chat_makes_one_call_and_bounds_history() -> None:
    client = FakeLocalChatClient(grounded_answer())
    service = ReportChatService(
        client,
        max_input_characters=30_000,
        max_history_messages=2,
        max_question_characters=100,
    )
    history = [
        ChatMessage(role="user", content="First"),
        ChatMessage(role="assistant", content="Second"),
        ChatMessage(role="user", content="Third"),
    ]

    answer = service.ask(pipeline_result(), "What is the mean?", history)

    assert answer.citations[0].field_path == "statistics.mean"
    assert client.calls == 1
    assert client.context is not None
    assert [message.content for message in client.context.conversation] == ["Second", "Third"]


def test_chat_rejects_nonexistent_citation_without_retry() -> None:
    client = FakeLocalChatClient(grounded_answer("statistics.invented"))
    service = ReportChatService(
        client,
        max_input_characters=30_000,
        max_history_messages=2,
        max_question_characters=100,
    )

    with pytest.raises(ChatGroundingError, match="does not exist"):
        service.ask(pipeline_result(), "What is the mean?", [])
    assert client.calls == 1


def test_chat_rejects_oversized_question_before_model_call() -> None:
    client = FakeLocalChatClient(grounded_answer())
    service = ReportChatService(
        client,
        max_input_characters=30_000,
        max_history_messages=2,
        max_question_characters=10,
    )

    with pytest.raises(ValueError, match="character safety limit"):
        service.ask(pipeline_result(), "This question is too long", [])
    assert client.calls == 0


def test_field_path_resolver_supports_list_indices() -> None:
    result = pipeline_result()
    value = resolve_field_path(result.final_report, "key_findings[0].statement")
    assert isinstance(value, str)
