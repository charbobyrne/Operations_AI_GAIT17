from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.ai.client import AIOutputError, OpenAIClient
from app.core.config import Settings
from app.core.models import AIStageResult


class SmallEvidence(BaseModel):
    value: int = 1


VALID_REPLY = AIStageResult(stage="test", summary="safe").model_dump_json()


class FakeResponses:
    def __init__(self, output_text: str = VALID_REPLY, status: str = "completed", reason=None) -> None:
        self.calls: list[dict] = []
        self.output_text = output_text
        self.status = status
        self.reason = reason

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            status=self.status,
            incomplete_details=SimpleNamespace(reason=self.reason) if self.reason else None,
            output_text=self.output_text,
            usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15),
        )


class FakeSDK:
    def __init__(self) -> None:
        self.responses = FakeResponses()


def make_client() -> OpenAIClient:
    client = OpenAIClient.__new__(OpenAIClient)
    client.settings = Settings(openai_api_key="test-key")
    client.client = FakeSDK()
    client.usage_records = []
    client.call_count = 0
    return client


def generate_once(client: OpenAIClient) -> AIStageResult:
    return client.generate(
        task="test",
        instructions="Use supplied evidence only.",
        evidence=SmallEvidence(),
        response_type=AIStageResult,
    )


def test_api_call_budget_blocks_fourth_call_before_network() -> None:
    client = make_client()

    for _ in range(3):
        generate_once(client)

    with pytest.raises(RuntimeError, match="call budget exhausted"):
        generate_once(client)

    assert len(client.client.responses.calls) == 3


def test_every_call_has_output_token_cap() -> None:
    client = make_client()

    generate_once(client)

    assert client.client.responses.calls[0]["max_output_tokens"] == 1000


def test_oversized_input_is_rejected_before_network() -> None:
    client = make_client()
    client.settings = Settings(openai_api_key="test-key", openai_max_input_characters=1_000)

    class LargeEvidence(BaseModel):
        value: str

    with pytest.raises(ValueError, match="too large"):
        client.generate(
            task="test",
            instructions="Use supplied evidence only.",
            evidence=LargeEvidence(value="x" * 2_000),
            response_type=AIStageResult,
        )

    assert not client.client.responses.calls


def test_every_call_requests_the_stage_schema() -> None:
    client = make_client()

    generate_once(client)

    text_format = client.client.responses.calls[0]["text"]["format"]
    assert text_format["type"] == "json_schema"
    assert text_format["name"] == "AIStageResult"
    assert text_format["strict"] is True


def test_cut_off_reply_raises_clear_error_and_records_usage() -> None:
    client = make_client()
    client.client.responses = FakeResponses(
        output_text='{"stage": "test", "summ', status="incomplete", reason="max_output_tokens"
    )

    with pytest.raises(AIOutputError, match="1000-token output limit"):
        generate_once(client)

    assert len(client.client.responses.calls) == 1
    assert [record.total_tokens for record in client.usage_records] == [15]


def test_invalid_reply_raises_schema_error_and_records_usage() -> None:
    client = make_client()
    client.client.responses = FakeResponses(output_text='{"unexpected": true}')

    with pytest.raises(AIOutputError, match="does not match its schema"):
        generate_once(client)

    assert len(client.client.responses.calls) == 1
    assert len(client.usage_records) == 1


def test_schema_error_names_fields_without_echoing_reply() -> None:
    client = make_client()
    client.client.responses = FakeResponses(output_text='{"stage": "test", "summary": "secret-ish text", "blocking": "maybe"}')

    with pytest.raises(AIOutputError) as caught:
        generate_once(client)

    assert "blocking" in str(caught.value)
    assert "secret-ish text" not in str(caught.value)


def test_ready_interpreter_with_required_inputs_is_downgraded_and_recorded() -> None:
    import json

    from app.ai.stages import make_interpreter_status_consistent
    from app.core.stage_models import InterpretationStatus, InterpreterReportV1

    reply = {
        "schema_version": "1.0",
        "interpretation_status": "ready",
        "summary": "Durations are summarized.",
        "conclusions": [],
        "required_operational_inputs": ["arrival rate", "number of resources"],
        "assumptions": [],
        "unsupported_questions": [],
        "recommended_next_actions": [],
        "warnings": [],
    }
    client = make_client()
    client.client.responses = FakeResponses(output_text=json.dumps(reply))

    report = client.generate(
        task="interpreter",
        instructions="Use supplied evidence only.",
        evidence=SmallEvidence(),
        response_type=InterpreterReportV1,
        prepare=make_interpreter_status_consistent,
    )

    assert report.interpretation_status == InterpretationStatus.NEEDS_MORE_INFORMATION
    assert any("Status corrected" in warning for warning in report.warnings)
    assert len(client.usage_records) == 1


def test_final_status_correction_only_moves_toward_caution() -> None:
    from app.ai.stages import make_final_status_consistent

    ready_with_gaps = make_final_status_consistent(
        {
            "run_status": "ready_for_simulation_input",
            "missing_information": ["arrival rate"],
            "grounding": {"passed": True},
        }
    )
    assert ready_with_gaps["run_status"] == "needs_more_information"
    assert ready_with_gaps["warnings"]

    failed_but_open = make_final_status_consistent(
        {"run_status": "needs_more_information", "grounding": {"passed": False}}
    )
    assert failed_but_open["run_status"] == "blocked"

    blocked_but_passed = make_final_status_consistent(
        {"run_status": "blocked", "grounding": {"passed": True}}
    )
    assert blocked_but_passed["run_status"] == "blocked"
    assert blocked_but_passed["grounding"]["passed"] is False

    consistent = {"run_status": "needs_more_information", "grounding": {"passed": True}}
    assert make_final_status_consistent(dict(consistent)) == consistent


def test_non_json_reply_raises_clear_error() -> None:
    client = make_client()
    client.client.responses = FakeResponses(output_text="not json")

    with pytest.raises(AIOutputError, match="not valid JSON"):
        generate_once(client)
    assert len(client.usage_records) == 1


def test_timeout_names_stage_and_is_not_retried() -> None:
    import httpx
    from openai import APITimeoutError

    class TimeoutResponses(FakeResponses):
        def create(self, **kwargs):
            self.calls.append(kwargs)
            raise APITimeoutError(request=httpx.Request("POST", "https://api.openai.com/v1/responses"))

    client = make_client()
    client.client.responses = TimeoutResponses()

    with pytest.raises(AIOutputError, match="test stage did not answer within the 60-second timeout"):
        generate_once(client)

    assert len(client.client.responses.calls) == 1
    assert client.usage_records == []


def test_every_call_records_latency() -> None:
    client = make_client()

    generate_once(client)

    assert client.usage_records[0].latency_seconds >= 0


def test_default_timeout_is_bounded_at_sixty_seconds() -> None:
    settings = Settings(_env_file=None)

    assert settings.openai_timeout_seconds == 60
    with pytest.raises(ValueError):
        Settings(_env_file=None, openai_timeout_seconds=61)
