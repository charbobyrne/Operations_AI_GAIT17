import math

import numpy as np
import pandas as pd

from app.core.models import DescriptiveStatistics, EvidencePackage, ExclusionSummary


def format_number(value: float) -> str:
    """Readable text for a statistic: 988,036 rather than 9.88e+05, and 10.37 for small values."""

    if abs(value) >= 1000:
        return f"{value:,.0f}"
    return f"{value:.4g}"


class AnalysisError(ValueError):
    """Raised when a selected column cannot produce reliable statistics."""


EXCLUSION_REASONS = {
    "blank": "blank",
    "non_numeric": "not a number",
    "non_positive": "zero or negative",
    "non_finite": "infinite",
}
MAX_EXCLUDED_ROWS_SHOWN = 20


def _validation_masks(frame: pd.DataFrame, column: str) -> tuple[pd.Series, dict[str, pd.Series]]:
    """The numeric values and one mask per exclusion rule; every row fails at most one rule."""

    if column not in frame.columns:
        raise AnalysisError(f"Column '{column}' was not found.")
    source = frame[column]
    numeric = pd.to_numeric(source, errors="coerce")
    blank = source.isna() | source.astype(str).str.strip().eq("")
    non_finite = numeric.notna() & ~np.isfinite(numeric.astype(float))
    return numeric, {
        "blank": blank,
        "non_numeric": numeric.isna() & ~blank,
        "non_positive": numeric.notna() & ~non_finite & numeric.le(0),
        "non_finite": non_finite,
    }


def preview_exclusions(frame: pd.DataFrame, column: str) -> tuple[ExclusionSummary, pd.DataFrame]:
    """What validation will exclude, shown to the user before the run.

    Returns the counts and up to 20 excluded rows with their file row number (the header is
    row 1), the value as read, and the reason.
    """

    _, masks = _validation_masks(frame, column)
    summary = ExclusionSummary(**{name: int(mask.sum()) for name, mask in masks.items()})
    reasons = pd.Series("", index=frame.index)
    for name, mask in masks.items():
        reasons[mask] = EXCLUSION_REASONS[name]
    excluded = reasons[reasons != ""].head(MAX_EXCLUDED_ROWS_SHOWN)
    positions = frame.index.get_indexer(excluded.index)
    rows = pd.DataFrame(
        {
            "file row": positions + 2,
            "value": frame.loc[excluded.index, column].astype(str).str.slice(0, 40).to_numpy(),
            "reason": excluded.to_numpy(),
        }
    )
    return summary, rows


def describe_exclusions(summary: ExclusionSummary) -> str:
    """'2 blank, 1 zero or negative', or 'none'."""

    parts = [
        f"{getattr(summary, name)} {reason}"
        for name, reason in EXCLUSION_REASONS.items()
        if getattr(summary, name)
    ]
    return ", ".join(parts) or "none"


def analyze_duration_column(frame: pd.DataFrame, column: str, unit: str = "minutes") -> EvidencePackage:
    numeric, masks = _validation_masks(frame, column)
    blank_mask, non_numeric_mask = masks["blank"], masks["non_numeric"]
    non_positive_mask, non_finite_mask = masks["non_positive"], masks["non_finite"]
    valid = numeric[numeric.gt(0) & ~non_finite_mask].astype(float)

    if valid.empty:
        raise AnalysisError("The selected column has no positive numeric values.")

    standard_deviation = float(valid.std(ddof=1)) if len(valid) > 1 else 0.0
    values = {
        "mean": float(valid.mean()),
        "median": float(valid.median()),
        "standard_deviation": standard_deviation,
        "minimum": float(valid.min()),
        "maximum": float(valid.max()),
    }
    if not all(math.isfinite(value) for value in values.values()):
        raise AnalysisError("The selected column produced non-finite statistics.")

    exclusions = ExclusionSummary(
        blank=int(blank_mask.sum()),
        non_numeric=int(non_numeric_mask.sum()),
        non_positive=int(non_positive_mask.sum()),
        non_finite=int(non_finite_mask.sum()),
    )
    return EvidencePackage(
        column=column,
        unit=unit,
        row_count_original=len(frame),
        row_count_valid=len(valid),
        exclusions=exclusions,
        statistics=DescriptiveStatistics(count=len(valid), **values),
        excluded_percent=round(100 * exclusions.total / len(frame), 1),
        known_facts=[
            f"{len(valid)} positive numeric observations were analyzed.",
            (f"{exclusions.total} observations ({100 * exclusions.total / len(frame):.1f}%) were "
            "excluded by validation rules."),
        ],
    )
