"""User-supplied arrival rate and resources; Offline only, no model calls."""

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from app.analysis.operations import missing_operational_inputs, offered_utilization
from app.core.models import OperationalInputs
from app.core.report_models import RunStatus
from app.orchestration.pipeline import estimate_pipeline_cost, run_pipeline

_GAMMA = np.random.default_rng(11).gamma(4.0, 1.25, 200)
# Continuous durations scaled to a mean of exactly 5 minutes, so utilization is easy to check.
FRAME = pd.DataFrame({"duration": _GAMMA * 5.0 / _GAMMA.mean()})


def test_missing_inputs_are_listed_until_both_are_supplied() -> None:
    assert missing_operational_inputs(OperationalInputs()) == ["arrival rate", "number of resources"]
    assert missing_operational_inputs(OperationalInputs(arrival_rate_per_hour=10)) == [
        "number of resources"
    ]
    assert missing_operational_inputs(
        OperationalInputs(arrival_rate_per_hour=10, resource_count=2)
    ) == []


@pytest.mark.parametrize(
    ("mean", "unit", "expected"),
    [(5.0, "minutes", 0.25), (300.0, "seconds", 0.25), (5 / 60, "hours", 0.25)],
)
def test_utilization_converts_duration_units(mean: float, unit: str, expected: float) -> None:
    inputs = OperationalInputs(arrival_rate_per_hour=6, resource_count=2)

    assert offered_utilization(mean, unit, inputs) == pytest.approx(expected, abs=1e-4)


def test_utilization_needs_both_inputs() -> None:
    assert offered_utilization(5.0, "minutes", OperationalInputs(resource_count=2)) is None


@pytest.mark.parametrize("bad", [{"arrival_rate_per_hour": 0}, {"resource_count": 0}])
def test_non_positive_inputs_are_rejected(bad: dict) -> None:
    with pytest.raises(ValidationError):
        OperationalInputs(**bad)


def test_without_inputs_run_still_needs_more_information() -> None:
    result = run_pipeline(FRAME, "duration", "minutes")

    assert result.final_report.run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert result.evidence.offered_utilization is None


def test_supplied_inputs_make_offline_report_ready() -> None:
    inputs = OperationalInputs(arrival_rate_per_hour=18, resource_count=2)

    result = run_pipeline(FRAME, "duration", "minutes", inputs=inputs)

    assert result.evidence.missing_information == []
    assert result.evidence.offered_utilization == pytest.approx(0.75)
    assert result.final_report.run_status == RunStatus.READY_FOR_SIMULATION_INPUT
    assert result.final_report.grounding.passed
    assert any("user supplied" in fact for fact in result.evidence.known_facts)


def test_overloaded_inputs_are_flagged_in_evidence() -> None:
    inputs = OperationalInputs(arrival_rate_per_hour=30, resource_count=2)

    result = run_pipeline(FRAME, "duration", "minutes", inputs=inputs)

    assert result.evidence.offered_utilization == pytest.approx(1.25)
    assert any("grow without limit" in fact for fact in result.evidence.known_facts)
    assert "queue would grow" in result.final_report.executive_summary


def test_estimate_accepts_inputs(tmp_path) -> None:
    from app.core.config import Settings

    settings = Settings(_env_file=None, openai_api_key="")
    inputs = OperationalInputs(arrival_rate_per_hour=18, resource_count=2)

    estimate = estimate_pipeline_cost(
        FRAME, "duration", "minutes", settings, tmp_path / "h.jsonl", inputs=inputs
    )

    assert estimate.estimated_input_tokens > 0


DERIVED_NOTES = [
    ("Arrival rate: 600 timestamps in 'arrived_at' over 110.0 hours. This averages over the whole "
    "period, including quiet hours."),
    ("Resources: 8 distinct values in 'triage_nurse'. This counts everyone who did any work, not "
    "how many worked at the same time."),
]


@pytest.mark.parametrize(
    ("source", "fact", "caveat_start"),
    [
        ("entered", "The user supplied an arrival rate of 18", "Offered utilization uses the user-supplied"),
        ("example", "An example arrival rate of 18", "Offered utilization uses example values"),
        ("derived", "estimated from the file's timestamps", "Offered utilization uses an arrival rate and"),
    ],
)
def test_report_names_where_the_inputs_came_from(source: str, fact: str, caveat_start: str) -> None:
    inputs = OperationalInputs(
        arrival_rate_per_hour=18, resource_count=2, arrival_rate_source=source, resource_count_source=source
    )

    result = run_pipeline(FRAME, "duration", "minutes", inputs=inputs)

    assert any(fact in item for item in result.evidence.known_facts)
    assert result.final_report.warnings[0].startswith(caveat_start)
    assert not any("user-supplied" in w for w in result.final_report.warnings) or source == "entered"


def test_mixed_sources_are_named_separately() -> None:
    inputs = OperationalInputs(
        arrival_rate_per_hour=18, resource_count=2, arrival_rate_source="derived", resource_count_source="entered"
    )

    caveat = run_pipeline(FRAME, "duration", "minutes", inputs=inputs).final_report.warnings[0]

    assert "estimated from the file's timestamps" in caveat
    assert "resource count entered by the user" in caveat


def test_derived_notes_reach_the_report_and_the_ai_evidence() -> None:
    inputs = OperationalInputs(
        arrival_rate_per_hour=18,
        resource_count=2,
        arrival_rate_source="derived",
        resource_count_source="derived",
        notes=DERIVED_NOTES,
    )

    result = run_pipeline(FRAME, "duration", "minutes", inputs=inputs)

    for note in DERIVED_NOTES:
        assert note in result.final_report.warnings
        assert note in result.evidence.known_facts


def test_input_notes_are_bounded() -> None:
    with pytest.raises(ValidationError):
        OperationalInputs(notes=["a", "b", "c"])
    with pytest.raises(ValidationError):
        OperationalInputs(notes=["x" * 301])
