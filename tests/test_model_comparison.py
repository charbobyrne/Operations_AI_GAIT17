"""Offline checks for the T1 comparison clients. Fake SDKs only: no network, no API credits."""

from types import SimpleNamespace

import anthropic
import httpx
import pytest
from pydantic import BaseModel

from app.ai.anthropic_client import AnthropicClient
from app.ai.catalog import MODEL_CATALOG, settings_for
from app.ai.client import AIOutputError, OpenAIClient
from app.core.config import Settings
from app.core.models import AIStageResult


class SmallEvidence(BaseModel):
    value: int = 1


VALID_REPLY = AIStageResult(stage="test", summary="safe").model_dump_json()


def fake_settings() -> Settings:
    return Settings(openai_api_key="test-key", anthropic_api_key="test-key")


class FakeMessages:
    def __init__(self, text: str = VALID_REPLY, stop_reason: str = "end_turn", error=None) -> None:
        self.calls: list[dict] = []
        self.text = text
        self.stop_reason = stop_reason
        self.error = error

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="text", text=self.text)],
            usage=SimpleNamespace(input_tokens=12, output_tokens=7),
        )


def make_claude(model: str = "claude-haiku-5-5", **fake) -> AnthropicClient:
    client = AnthropicClient(fake_settings(), MODEL_CATALOG[model])
    client.client = SimpleNamespace(messages=FakeMessages(**fake))
    return client


def generate_once(client) -> AIStageResult:
    return client.generate(
        task="test",
        instructions="Use supplied evidence only.",
        evidence=SmallEvidence(),
        response_type=AIStageResult,
    )


def test_catalog_holds_both_providers_and_the_current_model() -> None:
    providers = {profile.provider for profile in MODEL_CATALOG.values()}
    assert providers == {"openai", "anthropic"}
    assert len(MODEL_CATALOG) == 7
    assert MODEL_CATALOG["gpt-4.1-mini"].reasoning_effort is None


def test_settings_for_changes_prices_but_no_safety_limit() -> None:
    base = fake_settings()
    priced = settings_for(MODEL_CATALOG["claude-opus-5-5"], base)
    assert priced.openai_price_output_per_million == 20.0
    for limit in (
        "openai_max_calls_per_run",
        "openai_max_output_tokens",
        "openai_max_input_characters",
        "openai_timeout_seconds",
    ):
        assert getattr(priced, limit) == getattr(base, limit)


def test_claude_client_has_no_retries_and_a_finite_timeout() -> None:
    client = AnthropicClient(fake_settings(), MODEL_CATALOG["claude-haiku-5-5"])
    assert client.client.max_retries == 0
    assert client.client.timeout == fake_settings().openai_timeout_seconds


def test_claude_client_requires_its_own_key_and_provider() -> None:
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        AnthropicClient(
            Settings(openai_api_key="test-key", anthropic_api_key=""), MODEL_CATALOG["claude-haiku-5-5"]
        )
    with pytest.raises(ValueError, match="not an Anthropic model"):
        AnthropicClient(fake_settings(), MODEL_CATALOG["gpt-6-luna"])


def test_claude_request_caps_output_and_uses_the_stage_schema() -> None:
    client = make_claude()
    result = generate_once(client)
    call = client.client.messages.calls[0]
    assert result.summary == "safe"
    assert call["model"] == "claude-haiku-5-5"
    assert call["max_tokens"] == 1000
    assert call["system"] == "Use supplied evidence only."
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert call["thinking"] == {"type": "disabled"}
    assert client.usage_records[0].total_tokens == 19


@pytest.mark.parametrize(
    ("model", "thinking", "effort"),
    [
        ("claude-haiku-5-5", {"type": "disabled"}, None),
        ("claude-sonnet-5-5", {"type": "between_tools"}, None),
        ("claude-opus-5-5", None, "low"),
    ],
)
def test_claude_thinking_settings_per_model(model, thinking, effort) -> None:
    client = make_claude(model)
    generate_once(client)
    call = client.client.messages.calls[0]
    assert call.get("thinking") == thinking
    assert call["output_config"].get("effort") == effort


def test_claude_call_budget_blocks_fourth_call_before_network() -> None:
    client = make_claude()
    for _ in range(3):
        generate_once(client)
    with pytest.raises(RuntimeError, match="call budget exhausted"):
        generate_once(client)
    assert len(client.client.messages.calls) == 3


def test_claude_oversized_input_is_rejected_before_network() -> None:
    client = make_claude()
    client.settings = client.settings.model_copy(update={"openai_max_input_characters": 5})
    with pytest.raises(ValueError, match="too large"):
        generate_once(client)
    assert client.client.messages.calls == []


@pytest.mark.parametrize(
    ("stop_reason", "message"), [("refusal", "declined"), ("max_tokens", "output limit")]
)
def test_claude_refusal_and_truncation_stop_the_stage_once(stop_reason, message) -> None:
    client = make_claude(stop_reason=stop_reason)
    with pytest.raises(AIOutputError, match=message):
        generate_once(client)
    assert len(client.client.messages.calls) == 1
    assert len(client.usage_records) == 1


def test_claude_invalid_json_and_schema_mismatch_stop_the_stage() -> None:
    with pytest.raises(AIOutputError, match="not valid JSON"):
        generate_once(make_claude(text="not json"))
    with pytest.raises(AIOutputError, match="does not match its schema"):
        generate_once(make_claude(text='{"stage": "test"}'))


def test_claude_api_errors_are_wrapped_without_retry() -> None:
    request = httpx.Request("POST", "https://example.invalid/v1/messages")
    timeout = anthropic.APITimeoutError(request=request)
    client = make_claude(error=timeout)
    with pytest.raises(AIOutputError, match="timeout"):
        generate_once(client)
    assert len(client.client.messages.calls) == 1

    rejected = anthropic.BadRequestError(
        "bad", response=httpx.Response(400, request=request), body=None
    )
    client = make_claude(error=rejected)
    with pytest.raises(AIOutputError, match="HTTP 400"):
        generate_once(client)
    assert len(client.client.messages.calls) == 1


class FakeResponses:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            status="completed",
            incomplete_details=None,
            output_text=VALID_REPLY,
            usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15),
        )


def make_openai(model: str | None) -> OpenAIClient:
    profile = MODEL_CATALOG[model] if model else None
    client = OpenAIClient(fake_settings(), profile)
    client.client = SimpleNamespace(responses=FakeResponses())
    return client


@pytest.mark.parametrize(
    ("model", "expected_model", "reasoning"),
    [
        (None, "gpt-6.2-sol", {"effort": "low"}),  # the default model, reasoning from the catalog
        ("gpt-4.1-mini", "gpt-4.1-mini", None),
        ("gpt-6-luna", "gpt-6-luna", {"effort": "none"}),
        ("gpt-6.1-terra", "gpt-6.1-terra", {"effort": "none"}),
        ("gpt-6.2-sol", "gpt-6.2-sol", {"effort": "low"}),
    ],
)
def test_openai_profile_sets_model_and_reasoning(model, expected_model, reasoning) -> None:
    client = make_openai(model)
    generate_once(client)
    call = client.client.responses.calls[0]
    assert call["model"] == expected_model
    assert call.get("reasoning") == reasoning
    assert call["max_output_tokens"] == 1000


def test_openai_client_rejects_a_claude_profile() -> None:
    with pytest.raises(ValueError, match="not an OpenAI model"):
        OpenAIClient(fake_settings(), MODEL_CATALOG["claude-haiku-5-5"])


def test_comparison_scoring_reads_a_saved_run_offline(tmp_path) -> None:
    import pandas as pd

    from app.evaluation.cases import load_dataset_cases
    from app.evaluation.comparison import comparison_markdown, load_comparison_runs
    from app.orchestration.pipeline import run_pipeline

    case = next(case for case in load_dataset_cases() if case.case_id == "clean_lognormal")
    frame = pd.read_csv(case.dataset_path(), dtype=str, keep_default_na=False)
    result = run_pipeline(frame, case.column, case.unit, ai_client=None)
    (tmp_path / "gpt-6-luna__clean.json").write_text(result.model_dump_json(), encoding="utf-8")
    (tmp_path / "unknown-model__clean.json").write_text(result.model_dump_json(), encoding="utf-8")

    rows = load_comparison_runs(tmp_path)

    assert [row.model for row in rows] == ["gpt-6-luna"]
    assert rows[0].completed is False  # offline: no model calls were made
    assert rows[0].checks_passed == rows[0].checks_total
    assert rows[0].cost_usd == 0
    assert "| gpt-6-luna | clean r1 |" in comparison_markdown(rows)


def test_json_errors_say_where_parsing_stopped_without_quoting_the_reply() -> None:
    with pytest.raises(AIOutputError, match=r"Extra data at character 2 of 4\)") as caught:
        generate_once(make_claude(text="{}{}"))
    assert "{}" not in str(caught.value)

    client = make_openai("gpt-6-luna")
    part = SimpleNamespace(type="output_text", text="{}")
    client.client.responses.create = lambda **kwargs: SimpleNamespace(
        status="completed",
        incomplete_details=None,
        output_text="{}{}",
        output=[SimpleNamespace(type="message", content=[part]), SimpleNamespace(type="message", content=[part])],
        usage=SimpleNamespace(input_tokens=1, output_tokens=1, total_tokens=2),
    )
    with pytest.raises(AIOutputError, match="Extra data at character 2 of 4, in 2 text parts"):
        generate_once(client)


def test_wilson_interval_is_wide_for_small_samples_and_bounded() -> None:
    from app.evaluation.comparison import wilson_interval

    low, high = wilson_interval(5, 5)
    assert 0.56 < low < 0.57 and high == 1.0
    low, high = wilson_interval(3, 5)
    assert 0.23 < low < 0.24 and 0.88 < high < 0.89
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_rounds_are_read_from_file_names_and_failures_are_labelled(tmp_path) -> None:
    import pandas as pd

    from app.evaluation.cases import load_dataset_cases
    from app.evaluation.comparison import load_comparison_runs, summarize_models
    from app.orchestration.pipeline import run_pipeline

    case = next(case for case in load_dataset_cases() if case.case_id == "clean_lognormal")
    frame = pd.read_csv(case.dataset_path(), dtype=str, keep_default_na=False)
    result = run_pipeline(frame, case.column, case.unit, ai_client=None)
    failed = result.model_copy(
        update={"ai_fallback": "The critic stage returned a reply that is not valid JSON."}
    )
    for name, run in (("clean", result), ("clean__r2", failed), ("clean__x", result)):
        (tmp_path / f"gpt-6-luna__{name}.json").write_text(run.model_dump_json(), encoding="utf-8")

    rows = load_comparison_runs(tmp_path)

    assert sorted(row.round for row in rows) == [1, 2]
    assert [row.failure_kind for row in rows if row.round == 2] == ["invalid JSON"]
    summary = summarize_models(rows)[0]
    # The offline round-1 run made no calls, so it counts as not completed ("other").
    assert summary.runs == 2 and summary.failure_kinds == {"other": 1, "invalid JSON": 1}


def test_default_client_sends_no_reasoning_for_a_model_outside_the_catalog() -> None:
    settings = Settings(
        openai_api_key="test-key", openai_model_primary="custom-model", openai_model_critic="custom-model"
    )
    client = OpenAIClient(settings)
    client.client = SimpleNamespace(responses=FakeResponses())
    generate_once(client)
    call = client.client.responses.calls[0]
    assert call["model"] == "custom-model" and "reasoning" not in call
