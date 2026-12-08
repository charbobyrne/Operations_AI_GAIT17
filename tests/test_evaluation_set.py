"""Offline evaluation set: every case must pass without spending API credits."""

import numpy as np
import pandas as pd
import pytest

from app.core.report_models import RunStatus
from app.evaluation.cases import DEFAULT_PROHIBITED_PATTERNS, load_dataset_cases, load_saved_runs
from app.evaluation.scorecard import (
    evaluate_dataset_case,
    score_final_report,
    score_saved_run,
)
from app.orchestration.pipeline import run_pipeline

DATASET_CASES = load_dataset_cases()
SAVED_RUNS = load_saved_runs()


def describe(score) -> str:
    return "; ".join(f"{check.name}: {check.detail}" for check in score.failures)


def test_evaluation_set_covers_required_situations() -> None:
    assert {case.case_id for case in DATASET_CASES} >= {
        "clean_lognormal",
        "invalid_mixed",
        "all_invalid",
        "constant",
        "sparse",
        "skewed_exponential",
        "outlier_heavy",
    }
    assert {bundle.expected.status for bundle in SAVED_RUNS} == set(RunStatus)


@pytest.mark.parametrize("case", DATASET_CASES, ids=lambda case: case.case_id)
def test_dataset_case_passes_offline(case) -> None:
    score = evaluate_dataset_case(case)
    assert score.api_calls == 0
    assert score.passed, describe(score)


@pytest.mark.parametrize("bundle", SAVED_RUNS, ids=lambda bundle: bundle.case_id)
def test_saved_run_passes_after_grounding(bundle) -> None:
    score = score_saved_run(bundle)
    assert score.passed, describe(score)


def test_scorer_flags_prohibited_claims_before_enforcement() -> None:
    bundle = next(item for item in SAVED_RUNS if item.case_id == "needs_information")
    sources = {
        "evidence": bundle.evidence,
        "analyst": bundle.analyst_report,
        "interpreter": bundle.interpreter_report,
    }

    raw_score = score_final_report(
        bundle.case_id, bundle.final_report, sources, bundle.expected.prohibited_patterns
    )

    failed = {check.name for check in raw_score.failures}
    assert failed == {"references_resolve", "no_prohibited_claims"}


def test_scorer_detects_wrong_expectation() -> None:
    bundle = next(item for item in SAVED_RUNS if item.case_id == "blocked")
    wrong = bundle.model_copy(
        update={"expected": bundle.expected.model_copy(update={"status": RunStatus.NEEDS_MORE_INFORMATION})}
    )

    score = score_saved_run(wrong)

    assert [check.name for check in score.failures] == ["status"]


def test_scorer_detects_wrong_exclusion_counts() -> None:
    case = next(item for item in DATASET_CASES if item.case_id == "invalid_mixed")
    wrong = case.model_copy(
        update={"expected_exclusions": case.expected_exclusions.model_copy(update={"blank": 0})}
    )

    score = evaluate_dataset_case(wrong)

    assert [check.name for check in score.failures] == ["exclusions"]


def test_recorded_live_output_overclaims_fit_before_grounding() -> None:
    from app.core.grounding import find_fit_overclaims

    live = next(item for item in SAVED_RUNS if item.case_id.startswith("live-"))

    assert find_fit_overclaims(live.final_report)
    assert live.final_report.candidate_fit.evidence_strength.value == "strong"


@pytest.mark.parametrize(("inputs", "flagged"), [(None, True), ((18.0, 2), False)])
def test_utilization_figure_is_prohibited_only_without_inputs(inputs, flagged: bool) -> None:
    from app.core.models import OperationalInputs

    frame = pd.DataFrame({"d": np.random.default_rng(5).gamma(4.0, 1.25, 200)})
    supplied = OperationalInputs(arrival_rate_per_hour=inputs[0], resource_count=inputs[1]) if inputs else None
    result = run_pipeline(frame, "d", "minutes", inputs=supplied)
    report = result.final_report.model_copy(update={"executive_summary": "Offered utilization is 75.0%."})
    sources = {"evidence": result.evidence, "analyst": result.analyst, "interpreter": result.interpreter}

    score = score_final_report("utilization", report, sources, DEFAULT_PROHIBITED_PATTERNS)

    assert ("no_prohibited_claims" in {check.name for check in score.failures}) is flagged
