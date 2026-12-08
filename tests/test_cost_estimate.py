"""Cost estimates and usage history; no model is called and no credits are spent."""

import json
from pathlib import Path

import pandas as pd
import pytest

from app.ai.cost import (
    CALIBRATION_RATIO_BOUNDS,
    PIPELINE_STAGE_TASKS,
    UsageHistoryEntry,
    calibration_ratios,
    load_usage_history,
    token_cost,
)
from app.core.config import Settings
from app.core.models import AIUsageRecord
from app.orchestration.pipeline import (
    estimate_pipeline_cost,
    record_column_review_usage,
    record_pipeline_usage,
    usage_cost_usd,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        openai_api_key="",
        openai_model_primary="fake-model",
        openai_model_critic="fake-model",
        openai_price_input_per_million=1.0,
        openai_price_output_per_million=4.0,
    )


@pytest.fixture
def frame() -> pd.DataFrame:
    return pd.read_csv(ROOT / "evaluation" / "datasets" / "clean_lognormal.csv")


def usage(input_tokens: int, output_tokens: int, calls: int = 2) -> list[AIUsageRecord]:
    return [
        AIUsageRecord(
            task=PIPELINE_STAGE_TASKS[index] if calls == 2 else f"stage_{index}",
            model="fake-model",
            input_tokens=input_tokens // calls,
            output_tokens=output_tokens // calls,
            total_tokens=(input_tokens + output_tokens) // calls,
        )
        for index in range(calls)
    ]


def test_token_cost_uses_configured_prices(settings: Settings) -> None:
    assert token_cost(1_000_000, 1_000_000, settings) == pytest.approx(5.0)
    assert usage_cost_usd(usage(3_000, 300), settings) == pytest.approx(0.0042)


def test_estimate_covers_interpreter_and_critic_within_limits(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    estimate = estimate_pipeline_cost(frame, "duration", "minutes", settings, tmp_path / "h.jsonl")

    assert [stage.task for stage in estimate.stages] == ["interpreter", "critic"]
    assert estimate.calibration_runs == 0
    assert 0 < estimate.estimated_input_tokens <= estimate.maximum_input_tokens
    assert 0 < estimate.estimated_output_tokens <= estimate.maximum_output_tokens
    assert all(
        stage.maximum_output_tokens <= settings.openai_max_output_tokens for stage in estimate.stages
    )
    assert 0 < estimate.estimated_cost_usd < estimate.maximum_cost_usd
    assert not estimate.exceeds_input_limit


def test_estimate_depends_on_summary_not_row_count(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    history = tmp_path / "h.jsonl"
    small = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)
    large = estimate_pipeline_cost(
        pd.concat([frame] * 4, ignore_index=True), "duration", "minutes", settings, history
    )

    ratio = large.estimated_input_tokens / small.estimated_input_tokens
    assert 0.95 < ratio < 1.05


def test_recorded_runs_calibrate_later_estimates(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    history = tmp_path / "usage_history.jsonl"
    first = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)
    raw_input = sum(stage.estimated_input_tokens for stage in first.stages)
    raw_output = sum(stage.estimated_output_tokens for stage in first.stages)

    entry = record_pipeline_usage(
        first, usage(raw_input * 3 // 2, raw_output), settings, history, completed=True
    )
    second = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)

    assert entry is not None and entry.completed
    assert second.calibration_runs == 1
    assert second.input_ratio == pytest.approx(1.5, rel=0.01)
    assert second.estimated_input_tokens > first.estimated_input_tokens


def test_history_stores_token_counts_only(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    history = tmp_path / "usage_history.jsonl"
    estimate = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)

    record_pipeline_usage(estimate, usage(3_000, 600), settings, history)

    stored = json.loads(history.read_text(encoding="utf-8").splitlines()[0])
    assert set(stored) == {
        "recorded_at",
        "models",
        "calls",
        "completed",
        "estimated_input_tokens",
        "estimated_output_tokens",
        "actual_input_tokens",
        "actual_output_tokens",
        "actual_cost_usd",
        "stage_latency_seconds",
        "pipeline_version",
        "stage_tasks",
        "stage_input_tokens",
        "stage_output_tokens",
    }
    assert "duration" not in json.dumps(stored)


def test_offline_and_partial_runs_do_not_calibrate(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    history = tmp_path / "usage_history.jsonl"
    estimate = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)

    assert record_pipeline_usage(estimate, [], settings, history) is None
    record_pipeline_usage(estimate, usage(9_000, 900, calls=1), settings, history, completed=True)
    record_pipeline_usage(estimate, usage(9_000, 900), settings, history, completed=False)

    entries = load_usage_history(history)
    assert len(entries) == 2 and not any(entry.completed for entry in entries)
    assert calibration_ratios(entries) == (1.0, 1.0, 0)


def test_calibration_ratio_is_bounded() -> None:
    entry = UsageHistoryEntry(
        recorded_at="2026-12-04T00:00:00+00:00",
        models=["fake-model"],
        calls=3,
        completed=True,
        estimated_input_tokens=100,
        estimated_output_tokens=100,
        actual_input_tokens=100_000,
        actual_output_tokens=1,
        actual_cost_usd=0.0,
        pipeline_version="2",
        stage_tasks=list(PIPELINE_STAGE_TASKS),
    )

    input_ratio, output_ratio, runs = calibration_ratios([entry])

    assert (input_ratio, output_ratio, runs) == (
        CALIBRATION_RATIO_BOUNDS[1],
        CALIBRATION_RATIO_BOUNDS[0],
        1,
    )


def test_corrupt_history_lines_are_skipped(tmp_path: Path) -> None:
    history = tmp_path / "usage_history.jsonl"
    history.write_text("not json\n{}\n", encoding="utf-8")

    assert load_usage_history(history) == []


def test_runs_of_the_old_pipeline_do_not_calibrate() -> None:
    entry = UsageHistoryEntry(
        recorded_at="2026-12-07T00:00:00+00:00",
        models=["fake-model"],
        calls=3,
        completed=True,
        estimated_input_tokens=100,
        estimated_output_tokens=100,
        actual_input_tokens=300,
        actual_output_tokens=300,
        actual_cost_usd=0.0,
    )

    assert calibration_ratios([entry]) == (1.0, 1.0, 0)


def test_column_review_usage_is_recorded_but_never_calibrates(
    settings: Settings, frame: pd.DataFrame, tmp_path: Path
) -> None:
    history = tmp_path / "usage_history.jsonl"
    review_usage = [
        AIUsageRecord(
            task="data_analyst", model="fake-model", input_tokens=900, output_tokens=200, total_tokens=1_100
        )
    ]

    entry = record_column_review_usage(frame, review_usage, settings, history_path=history, completed=True)
    estimate = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)

    assert entry is not None and entry.completed and entry.stage_tasks == ["data_analyst"]
    assert entry.actual_cost_usd == pytest.approx(token_cost(900, 200, settings))
    assert len(load_usage_history(history)) == 1
    assert estimate.calibration_runs == 0
    assert record_column_review_usage(frame, [], settings, history_path=history) is None


def test_runs_of_another_model_do_not_calibrate(settings: Settings, frame: pd.DataFrame, tmp_path: Path) -> None:
    history = tmp_path / "usage_history.jsonl"
    estimate = estimate_pipeline_cost(frame, "duration", "minutes", settings, history)
    record_pipeline_usage(estimate, usage(9_000, 900), settings, history, completed=True)
    assert estimate_pipeline_cost(frame, "duration", "minutes", settings, history).calibration_runs == 1

    switched = settings.model_copy(
        update={"openai_model_primary": "gpt-6.2-sol", "openai_model_critic": "gpt-6.2-sol"}
    )
    assert estimate_pipeline_cost(frame, "duration", "minutes", switched, history).calibration_runs == 0
