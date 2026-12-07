"""AI 1 context building and data-derived inputs; no model is called."""

import pandas as pd
import pytest

from app.analysis.columns import (
    MAX_CELL_CHARACTERS,
    SAMPLE_ROWS,
    estimate_inputs_from_columns,
    keep_known_columns,
    profile_columns,
)
from app.core.ai_contracts import ColumnReviewV1

FRAME = pd.DataFrame(
    {
        "started_at": pd.date_range("2026-01-01 08:00", periods=11, freq="30min").astype(str),
        "agent": ["a", "b", "c", "a", "b", "c", "a", "b", "c", "a", "b"],
        "duration": [5.0, 6.0, 4.0, 7.0, 5.5, 6.5, 4.5, 5.0, 6.0, 7.5, 5.0],
        "notes": ["x" * 200] * 11,
    }
)


def test_profile_is_bounded_and_truncates_cells() -> None:
    context = profile_columns(FRAME, user_note="n" * 2_000)

    assert len(context.sample_rows) == SAMPLE_ROWS
    assert all(len(value) <= MAX_CELL_CHARACTERS for row in context.sample_rows for value in row.values())
    assert len(context.user_note) == 500
    profile = {item.name: item for item in context.columns}
    assert profile["duration"].numeric_share == 1.0
    assert profile["agent"].distinct_values == 3


def test_arrival_rate_and_resources_come_from_the_data() -> None:
    suggestion = estimate_inputs_from_columns(FRAME, "started_at", "agent")

    # 11 arrivals, 10 gaps over 5 hours.
    assert suggestion.arrival_rate_per_hour == pytest.approx(2.0)
    assert suggestion.resource_count == 3
    assert any("not how many worked at the same time" in note for note in suggestion.notes)


def test_unreadable_timestamps_give_no_rate() -> None:
    suggestion = estimate_inputs_from_columns(FRAME, "notes", None)

    assert suggestion.arrival_rate_per_hour is None
    assert suggestion.resource_count is None


def test_suggested_columns_missing_from_the_file_are_dropped() -> None:
    review = ColumnReviewV1(duration_column="duration", arrival_time_column="arrived")

    kept, dropped = keep_known_columns(review, FRAME)

    assert kept.duration_column == "duration"
    assert kept.arrival_time_column is None
    assert dropped == ["arrival time column 'arrived' is not a column in the file"]
