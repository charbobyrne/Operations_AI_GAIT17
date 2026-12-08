"""Fixes for the four High findings of the P1 dataset checks; offline, no model is called."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.analysis.columns import busiest_hour, estimate_inputs_from_columns
from app.analysis.distributions import recording_step
from app.core.models import OperationalInputs
from app.core.report_builder import OVERLOAD_CAVEAT, peak_caveat, repeats_caveat
from app.data.csv_loader import load_csv
from app.orchestration.pipeline import run_pipeline

SCENARIOS = Path(__file__).resolve().parents[1] / "sample_data" / "test_scenarios"


def scenario(name: str) -> pd.DataFrame:
    return load_csv((SCENARIOS / name).read_bytes())


# Clock-text durations ---------------------------------------------------------------------------


def test_clock_text_durations_become_seconds() -> None:
    frame = load_csv(
        b"call,answered_at,talk_time,handle_duration,lap\n"
        b"1,09:00:01,00:02:53,2:30,2:30\n"
        b"2,09:05:10,01:00:00,0:45,0:45\n"
    )

    assert frame["talk_time"].tolist() == [173.0, 3600.0]
    # M:SS needs a duration word in the name; it could otherwise be a time of day.
    assert frame["handle_duration"].tolist() == [150.0, 45.0]
    assert frame["lap"].dtype == object
    # A time-of-day column is never read as a duration.
    assert frame["answered_at"].dtype == object
    assert frame.attrs["clock_columns"] == ["talk_time", "handle_duration"]


def test_mostly_non_clock_values_stay_text() -> None:
    rows = "\n".join(["00:02:53"] + ["pending"] * 9)
    frame = load_csv(f"talk_time\n{rows}\n".encode())

    assert frame["talk_time"].dtype == object
    assert frame.attrs.get("clock_columns", []) == []


def test_blank_cells_keep_a_clock_column_numeric() -> None:
    frame = load_csv(b"id,talk_time\n1,00:01:00\n2,\n3,00:00:30\n")

    assert frame["talk_time"].dtype == float
    assert frame["talk_time"].dropna().tolist() == [60.0, 30.0]


def test_call_log_scenario_offers_talk_time_in_seconds() -> None:
    frame = scenario("call_log_clock_text.csv")

    assert "talk_time" in frame.attrs["clock_columns"]
    result = run_pipeline(frame, "talk_time", "seconds")
    assert result.evidence.row_count_valid == len(frame)


# Durations recorded in whole steps --------------------------------------------------------------


def test_recording_step_found_only_for_rounded_values() -> None:
    rng = np.random.default_rng(5)
    continuous = rng.gamma(4.0, 2.0, 400)

    assert recording_step(pd.Series(np.round(continuous))) == 1.0
    assert recording_step(pd.Series(np.round(continuous * 2) / 2)) == 0.5
    assert recording_step(pd.Series(continuous)) is None
    assert recording_step(pd.Series(np.round(rng.uniform(1, 2, 400), 2))) == 0.01


def test_whole_minute_tellers_pass_the_fit_check() -> None:
    result = run_pipeline(scenario("teller_whole_minutes.csv"), "service_min", "minutes")

    assert result.evidence.recording_step == 1.0
    assert result.evidence.distribution_fits[0].ks_pvalue >= 0.01
    assert any("recorded in steps of 1 minutes" in fact for fact in result.evidence.known_facts)


def test_rounding_does_not_hide_a_real_misfit() -> None:
    bimodal = np.concatenate(
        [np.random.default_rng(8).normal(3, 0.3, 300), np.random.default_rng(9).normal(15, 1, 300)]
    )
    frame = pd.DataFrame({"d": np.round(bimodal[bimodal > 0])})

    result = run_pipeline(frame, "d", "minutes")

    assert result.evidence.distribution_fits[0].ks_pvalue < 0.01
    assert any("even after allowing for durations recorded in steps of 1" in item
               for item in result.evidence.missing_information)


# Fits that generate values below the observed minimum -------------------------------------------


def test_changeovers_with_a_minimum_time_are_warned() -> None:
    result = run_pipeline(scenario("changeover_minimum_minutes.csv"), "changeover_min", "minutes")

    assert "below the shortest observed duration" in result.evidence.simulation_inputs[0].caution


def test_below_minimum_warning_reaches_the_report() -> None:
    result = run_pipeline(scenario("changeover_minimum_minutes.csv"), "changeover_min", "minutes")

    warning = next(w for w in result.final_report.warnings if "below the shortest" in w)
    assert warning.startswith("The Lognormal simulation input generates 3.8% of values below")


def test_data_without_a_minimum_time_is_not_warned() -> None:
    result = run_pipeline(scenario("loan_review_hours_small.csv"), "review_hours", "hours")

    assert all("below the shortest" not in spec.caution for spec in result.evidence.simulation_inputs)
    assert not any("below the shortest" in w for w in result.final_report.warnings)


def test_critic_caution_about_the_minimum_is_a_repeat() -> None:
    caveat = (
        "The Lognormal simulation input generates 3.8% of values below the shortest observed "
        "duration (25.3 minutes); if the process has a minimum time, those values are impossible."
    )
    caution = "Critic caution: The fitted input can simulate durations below the minimum observed."

    assert repeats_caveat(caution, [caveat])


# Arrival peaks ----------------------------------------------------------------------------------


def test_kitchen_lunch_peak_is_found() -> None:
    suggestion = estimate_inputs_from_columns(scenario("kitchen_lunch_peak.csv"), "placed_at", None)

    assert suggestion.peak_hour == 12
    assert suggestion.peak_arrival_rate_per_hour == pytest.approx(59.0)
    assert "peak from 12:00 to 13:00 at 59 per hour" in suggestion.arrival_rate_note


def test_steady_poisson_arrivals_show_no_peak() -> None:
    gaps = np.random.default_rng(3).exponential(1 / 20, 2000)  # hours, 20 per hour
    times = pd.Series(pd.Timestamp("2026-01-05") + pd.to_timedelta(np.cumsum(gaps), unit="h"))

    assert busiest_hour(times) is None


def test_peak_reaches_the_report_as_a_caveat() -> None:
    frame = scenario("kitchen_lunch_peak.csv")
    inputs = OperationalInputs(
        arrival_rate_per_hour=5.867,
        resource_count=2,
        arrival_rate_source="derived",
        peak_hour=12,
        peak_arrival_rate_per_hour=59.0,
    )

    result = run_pipeline(frame, "prep_min", "minutes", inputs=inputs)

    assert result.evidence.peak_offered_utilization > 1
    caveat = peak_caveat(result.evidence)
    assert caveat in result.final_report.warnings
    assert "from 12:00 to 13:00" in caveat
    assert "demand exceeds the resources at that hour" in caveat
    assert any(fact.startswith("Arrivals are not steady") for fact in result.evidence.known_facts)
    # The peak is a caveat, not a blocker.
    assert not any("peak" in item for item in result.evidence.missing_information)


def test_no_peak_without_both_inputs() -> None:
    inputs = OperationalInputs(peak_hour=12, peak_arrival_rate_per_hour=59.0)

    result = run_pipeline(scenario("kitchen_lunch_peak.csv"), "prep_min", "minutes", inputs=inputs)

    assert result.evidence.peak_offered_utilization is None


def test_critic_caution_about_the_peak_is_a_repeat() -> None:
    caveat = (
        "Arrivals are not steady: in the busiest hour, from 12:00 to 13:00, they average 59 per "
        "hour, and offered "
        "utilization is 211.0%, so demand exceeds the resources at that hour. The average rate "
        "hides this; simulate arrivals by hour of day rather than one constant rate."
    )
    caution = "Critic caution: The lunch rush drives utilization far higher than the average."

    assert repeats_caveat(caution, [caveat])
    assert not repeats_caveat(caution, [OVERLOAD_CAVEAT])
