"""Deterministic column profiling and data-derived operational inputs.

`profile_columns` builds the small, bounded context sent to AI 1. It holds column profiles and a
few truncated sample rows, never the whole file. `estimate_inputs_from_columns` computes an arrival
rate and a resource count from columns the user has confirmed. No model is called here.
"""

import warnings

import pandas as pd
from pydantic import BaseModel
from scipy import stats

from app.core.ai_contracts import ColumnContext, ColumnProfile, ColumnReviewV1

MAX_PROFILED_COLUMNS = 40
SAMPLE_ROWS = 5
EXAMPLES_PER_COLUMN = 3
MAX_CELL_CHARACTERS = 40
MAX_NOTE_CHARACTERS = 500
MIN_ARRIVALS = 2
# An average rate hides a rush hour. The busiest hour of the day is reported when it is at least
# 1.5 times the average and too high to be chance: a Poisson test against the average rate, with
# the threshold divided by 24 because the busiest of 24 hours is being picked.
PEAK_RATIO = 1.5
PEAK_PVALUE = 0.001


def _cell(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    return text[:MAX_CELL_CHARACTERS]


def profile_columns(frame: pd.DataFrame, user_note: str = "") -> ColumnContext:
    columns = list(frame.columns[:MAX_PROFILED_COLUMNS])
    profiles = []
    for column in columns:
        series = frame[column]
        numeric = pd.to_numeric(series, errors="coerce")
        examples = [_cell(value) for value in series.dropna().unique()[:EXAMPLES_PER_COLUMN]]
        profiles.append(
            ColumnProfile(
                name=str(column)[:80],
                numeric_share=round(float(numeric.notna().mean()), 3) if len(series) else 0.0,
                distinct_values=int(series.nunique(dropna=True)),
                examples=examples,
            )
        )
    sample = frame[columns].head(SAMPLE_ROWS)
    return ColumnContext(
        row_count=len(frame),
        columns=profiles,
        sample_rows=[
            {str(column)[:80]: _cell(row[column]) for column in columns} for _, row in sample.iterrows()
        ],
        user_note=user_note.strip()[:MAX_NOTE_CHARACTERS],
    )


def keep_known_columns(review: ColumnReviewV1, frame: pd.DataFrame) -> tuple[ColumnReviewV1, list[str]]:
    """Drop suggested column names that are not in the file, and report them."""

    names = {str(column) for column in frame.columns}
    dropped = []
    updates = {}
    for field in ("duration_column", "arrival_time_column", "resource_id_column"):
        value = getattr(review, field)
        if value is not None and value not in names:
            dropped.append(f"{field.replace('_', ' ')} '{value}' is not a column in the file")
            updates[field] = None
    return review.model_copy(update=updates), dropped


class SuggestedInputs(BaseModel):
    arrival_rate_per_hour: float | None = None
    resource_count: int | None = None
    notes: list[str] = []
    # The caveat behind each estimate, kept apart so it can travel with that value into a report.
    arrival_rate_note: str | None = None
    resource_count_note: str | None = None
    peak_arrival_rate_per_hour: float | None = None
    peak_hour: int | None = None


def busiest_hour(times: pd.Series) -> tuple[int, float] | None:
    """The hour of day whose arrival rate clearly exceeds the average, with that rate; else None."""

    hours = times.dt.floor("h")
    span = pd.date_range(hours.min(), hours.max(), freq="h")
    if len(span) < 2:
        return None
    counts = hours.value_counts().reindex(span, fill_value=0)
    by_hour = counts.groupby(counts.index.hour)
    means, totals, observed = by_hour.mean(), by_hour.sum(), by_hour.size()
    peak = int(means.idxmax())
    average = float(counts.mean())
    chance = stats.poisson.sf(int(totals[peak]) - 1, average * int(observed[peak]))
    if means[peak] < PEAK_RATIO * average or chance >= PEAK_PVALUE / 24:
        return None
    return peak, round(float(means[peak]), 4)


def estimate_inputs_from_columns(
    frame: pd.DataFrame,
    arrival_time_column: str | None,
    resource_id_column: str | None,
) -> SuggestedInputs:
    """Arrival rate from timestamps and resource count from distinct IDs, with caveats."""

    suggestion = SuggestedInputs()
    if arrival_time_column and arrival_time_column in frame.columns:
        with warnings.catch_warnings():
            # Mixed formats fall back to per-value parsing; unreadable values become NaT.
            warnings.simplefilter("ignore", UserWarning)
            times = pd.to_datetime(frame[arrival_time_column], errors="coerce").dropna()
        span_hours = (times.max() - times.min()).total_seconds() / 3600 if len(times) else 0.0
        if len(times) >= MIN_ARRIVALS and span_hours > 0:
            suggestion.arrival_rate_per_hour = round((len(times) - 1) / span_hours, 4)
            suggestion.arrival_rate_note = (
                f"Arrival rate: {len(times)} timestamps in '{arrival_time_column}' over "
                f"{span_hours:,.1f} hours. This averages over the whole period, including quiet "
                "hours."
            )
            peak = busiest_hour(times)
            if peak:
                suggestion.peak_hour, suggestion.peak_arrival_rate_per_hour = peak
                suggestion.arrival_rate_note += (
                    f" Arrivals peak from {peak[0]:02d}:00 to {(peak[0] + 1) % 24:02d}:00 at "
                    f"{peak[1]:g} per hour."
                )
            suggestion.notes.append(suggestion.arrival_rate_note)
        else:
            suggestion.notes.append(
                f"'{arrival_time_column}' has too few readable timestamps for an arrival rate."
            )
    if resource_id_column and resource_id_column in frame.columns:
        distinct = int(frame[resource_id_column].nunique(dropna=True))
        if distinct:
            suggestion.resource_count = distinct
            suggestion.resource_count_note = (
                f"Resources: {distinct} distinct values in '{resource_id_column}'. This counts "
                "everyone who did any work, not how many worked at the same time."
            )
            suggestion.notes.append(suggestion.resource_count_note)
    return suggestion
