import pandas as pd
import pytest

from app.data.csv_loader import (
    CSVValidationError,
    candidate_numeric_columns,
    default_duration_column,
    load_csv,
    unit_from_name,
)


def test_load_csv_and_find_candidate_columns() -> None:
    frame = load_csv(b"name,duration\na,2\nb,3\n")
    assert list(frame.columns) == ["name", "duration"]
    assert candidate_numeric_columns(frame) == ["duration"]


def test_semicolon_export_with_decimal_commas_loads_correctly() -> None:
    frame = load_csv(b"job;operator;minutes\nJ001;OP2;5,40\nJ002;OP3;18,20\n")

    assert list(frame.columns) == ["job", "operator", "minutes"]
    assert frame["minutes"].tolist() == [5.4, 18.2]
    assert candidate_numeric_columns(frame) == ["minutes"]


def test_tab_and_pipe_delimiters_are_detected() -> None:
    assert list(load_csv(b"a\tb\n1\t2\n").columns) == ["a", "b"]
    assert list(load_csv(b"a|b\n1|2\n").columns) == ["a", "b"]


def test_rows_with_more_fields_than_the_header_are_rejected() -> None:
    # A comma decimal in a comma file splits one value in two, shifting every column.
    with pytest.raises(CSVValidationError, match="more fields than the header"):
        load_csv(b"job,minutes\nJ001,5,40\nJ002,18,20\n")


@pytest.mark.parametrize(
    ("columns", "expected"),
    [
        ({"visit_id": [50001, 50002, 50003], "acuity_level": [3, 2, 3], "treat_min": [29.7, 61.6, 12.0]}, "treat_min"),
        ({"part_serial": [9354456, 9013288, 9400000], "cycle_s": [37.3, 43.7, 41.0]}, "cycle_s"),
        ({"items": [8, 1, 1], "pick_seconds": [187.9, 42.8, 40.1]}, "pick_seconds"),
        ({"visit": [1, 2, 3], "duration_ms": [1256432, 866599, 901234]}, "duration_ms"),
        ({"car": [1, 2, 3], "service_sec": [49.0, 166.0, 70.0]}, "service_sec"),
        ({"ticket_id": [7, 8, 9], "wait": [3.5, 1.0, 2.0]}, "wait"),
        ({"id": [1, 2, 3]}, "id"),
    ],
)
def test_default_column_prefers_durations_over_identifiers(columns: dict, expected: str) -> None:
    frame = pd.DataFrame(columns)

    assert default_duration_column(frame, candidate_numeric_columns(frame)) == expected


@pytest.mark.parametrize(
    ("name", "unit"),
    [
        ("treat_min", "minutes"),
        ("cycle_s", "seconds"),
        ("service_sec", "seconds"),
        ("review_hours", "hours"),
        ("handleTimeMinutes", "minutes"),
        ("duration_ms", "milliseconds"),
        ("cycle_msec", "milliseconds"),
        ("duration", None),
    ],
)
def test_unit_is_read_from_the_column_name(name: str, unit: str | None) -> None:
    assert unit_from_name(name) == unit
