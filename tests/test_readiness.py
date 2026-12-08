"""Deterministic readiness and robustness rules found in the 2026-12-07 audit; Offline only."""

import numpy as np
import pandas as pd
import pytest

from app.analysis.operations import format_percent
from app.core.models import OperationalInputs
from app.core.report_models import RunStatus
from app.orchestration.pipeline import run_pipeline

INPUTS = OperationalInputs(arrival_rate_per_hour=6, resource_count=2)
RNG = np.random.default_rng(7)


def status(frame: pd.DataFrame, inputs: OperationalInputs = INPUTS, unit: str = "minutes"):
    result = run_pipeline(frame, "d", unit, inputs=inputs)
    return result.final_report.run_status, result.final_report.missing_information, result


@pytest.mark.parametrize(
    ("frame", "expected_text"),
    [
        (pd.DataFrame({"d": [4.0, 5.0, 6.0]}), "at least 30 valid durations"),
        (pd.DataFrame({"d": [5.0] * 50}), "fitted service-time distribution"),
        (
            pd.DataFrame({"d": list(RNG.gamma(2, 3, 40)) + ["x"] * 20}),
            "rows excluded by validation",
        ),
    ],
)
def test_data_problems_block_ready_status(frame: pd.DataFrame, expected_text: str) -> None:
    run_status, missing, _ = status(frame)

    assert run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert any(expected_text in item for item in missing)


def test_clean_data_with_inputs_is_ready() -> None:
    run_status, missing, _ = status(pd.DataFrame({"d": RNG.gamma(4, 2, 200)}))

    assert run_status == RunStatus.READY_FOR_SIMULATION_INPUT
    assert missing == []


def test_implausible_utilization_asks_to_confirm_unit_and_inputs() -> None:
    # Durations around 8 hours with 6 arrivals per hour and 2 resources: far above 300%.
    run_status, missing, result = status(pd.DataFrame({"d": RNG.gamma(4, 2, 200)}), unit="hours")

    assert result.evidence.offered_utilization > 3
    assert run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert any("duration unit and inputs" in item for item in missing)


def test_infinite_values_are_excluded_not_fatal() -> None:
    frame = pd.DataFrame({"d": list(RNG.gamma(4, 2, 60)) + [np.inf, -np.inf]})

    result = run_pipeline(frame, "d", "minutes")

    assert result.evidence.exclusions.non_finite == 2
    assert result.evidence.row_count_valid == 60


def test_outliers_are_counted_in_evidence_and_observations() -> None:
    frame = pd.DataFrame({"d": list(RNG.exponential(5, 300)) + [1e6, 2e6]})

    result = run_pipeline(frame, "d", "minutes")

    assert result.evidence.outlier_count >= 2
    ids = [item.observation_id for item in result.analyst_report.supported_observations]
    assert "outliers" in ids


def test_small_utilization_is_never_shown_as_zero() -> None:
    assert format_percent(0.00001) == "<0.1%"
    assert format_percent(0.725) == "72.5%"


def test_week_long_mean_in_seconds_needs_unit_confirmation_even_without_inputs() -> None:
    # Clinic visits stored in milliseconds but read as seconds: about 11 days per visit.
    frame = pd.DataFrame({"d": RNG.lognormal(np.log(900_000), 0.35, 200)})

    run_status, missing, _ = status(frame, inputs=OperationalInputs(), unit="seconds")

    assert run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert any("implausibly long for durations recorded in seconds" in item for item in missing)


def test_long_durations_in_hours_are_not_questioned() -> None:
    frame = pd.DataFrame({"d": RNG.lognormal(np.log(300), 0.3, 200)})

    run_status, missing, _ = status(frame, inputs=OperationalInputs(arrival_rate_per_hour=1, resource_count=400), unit="hours")

    assert not any("implausibly long" in item for item in missing)
    assert run_status == RunStatus.READY_FOR_SIMULATION_INPUT


@pytest.mark.parametrize(("rate", "overloaded"), [(15.0, True), (6.0, False)])
def test_overload_caveat_is_shown_only_when_demand_exceeds_resources(rate: float, overloaded: bool) -> None:
    from app.core.report_builder import OVERLOAD_CAVEAT

    frame = pd.DataFrame({"d": RNG.gamma(4.0, 2.5, 200)})  # mean about 10 minutes

    run_status, _, result = status(frame, inputs=OperationalInputs(arrival_rate_per_hour=rate, resource_count=2))

    assert (OVERLOAD_CAVEAT in result.final_report.warnings) is overloaded
    assert run_status == RunStatus.READY_FOR_SIMULATION_INPUT


def test_mixed_processes_that_fail_the_fit_check_are_not_ready() -> None:
    frame = pd.DataFrame(
        {"d": np.concatenate([RNG.normal(0.7, 0.13, 330), RNG.normal(3.2, 0.5, 170)]).clip(min=0.2)}
    )

    run_status, missing, result = status(frame)

    assert result.evidence.distribution_fits[0].ks_pvalue < 0.01
    assert run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert any("fails the goodness-of-fit check" in item for item in missing)


def test_small_sample_blocker_states_how_many_more_rows_are_needed() -> None:
    _, missing, _ = status(pd.DataFrame({"d": RNG.gamma(4, 2, 24)}))

    assert any("only 24 available; 6 more needed" in item for item in missing)


def test_one_unit_error_gives_one_blocker_and_a_unit_doubt_fact() -> None:
    from app.analysis.operations import UNIT_DOUBT_FACT

    # Milliseconds read as seconds: both the mean and the utilization checks fire.
    frame = pd.DataFrame({"d": RNG.lognormal(np.log(900_000), 0.35, 200)})

    run_status, missing, result = status(
        frame, inputs=OperationalInputs(arrival_rate_per_hour=8, resource_count=3), unit="seconds"
    )

    unit_items = [item for item in missing if "duration unit" in item]
    assert len(unit_items) == 1
    assert "implausibly long" in unit_items[0] and "implausibly high" in unit_items[0]
    assert UNIT_DOUBT_FACT in result.evidence.known_facts
    assert run_status == RunStatus.NEEDS_MORE_INFORMATION


def test_milliseconds_are_a_supported_unit() -> None:
    frame = pd.DataFrame({"d": RNG.lognormal(np.log(900_000), 0.35, 200)})  # about 15 minutes

    run_status, missing, result = status(
        frame, inputs=OperationalInputs(arrival_rate_per_hour=8, resource_count=3), unit="milliseconds"
    )

    assert 0.5 < result.evidence.offered_utilization < 1
    assert missing == []
    assert run_status == RunStatus.READY_FOR_SIMULATION_INPUT


def test_large_percentages_and_statistics_are_readable() -> None:
    from app.analysis.statistics import format_number

    assert format_percent(773.476382) == "77,347.6%"
    assert format_number(988035.64) == "988,036"
    assert format_number(10.369) == "10.37"


def test_negative_lower_fence_is_not_shown() -> None:
    frame = pd.DataFrame({"d": list(RNG.exponential(5, 300)) + [200.0, 300.0]})

    result = run_pipeline(frame, "d", "minutes")

    fact = next(f for f in result.evidence.known_facts if "box-plot fences" in f)
    assert "fences (above " in fact and "below" not in fact


@pytest.mark.parametrize(
    ("rate_source", "resource_source", "expected"),
    [
        (
            "example",
            "example",
            ("an arrival rate and a resource count for this process (the current values are "
            "Quick fill examples)"),
        ),
        (
            "example",
            "entered",
            "an arrival rate for this process (the current value is a Quick fill example)",
        ),
        (
            "derived",
            "example",
            "a resource count for this process (the current value is a Quick fill example)",
        ),
    ],
)
def test_quick_fill_example_inputs_are_never_ready(
    rate_source: str, resource_source: str, expected: str
) -> None:
    inputs = OperationalInputs(
        arrival_rate_per_hour=6,
        resource_count=2,
        arrival_rate_source=rate_source,
        resource_count_source=resource_source,
    )

    run_status, missing, result = status(pd.DataFrame({"d": RNG.gamma(4, 2, 200)}), inputs=inputs)

    assert run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert missing == [expected]
    assert result.evidence.offered_utilization is not None  # the analysis still runs


@pytest.mark.parametrize("source", ["entered", "derived"])
def test_entered_or_derived_inputs_can_be_ready(source: str) -> None:
    inputs = OperationalInputs(
        arrival_rate_per_hour=6,
        resource_count=2,
        arrival_rate_source=source,
        resource_count_source=source,
    )

    run_status, missing, _ = status(pd.DataFrame({"d": RNG.gamma(4, 2, 200)}), inputs=inputs)

    assert run_status == RunStatus.READY_FOR_SIMULATION_INPUT
    assert missing == []
