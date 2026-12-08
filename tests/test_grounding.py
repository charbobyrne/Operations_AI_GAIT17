import pandas as pd
import pytest

from app.core.evidence_paths import EvidencePathError, resolve_field_path
from app.core.grounding import QUARANTINE_SUMMARY, enforce_final_report_grounding
from app.core.models import PipelineResult
from app.core.report_models import (
    EvidenceReference,
    FinalReportV1,
    RunStatus,
    SupportedFinding,
)
from app.orchestration.pipeline import run_pipeline


@pytest.fixture
def offline_result() -> PipelineResult:
    frame = pd.DataFrame({"duration": [1.0, 2.0, 2.5, 3.0, 4.0, 5.5, 6.0, 8.0, 9.5, 12.0]})
    return run_pipeline(frame, "duration", "minutes")


def enforce(result: PipelineResult, report: FinalReportV1) -> FinalReportV1:
    return enforce_final_report_grounding(
        report, result.evidence, result.analyst_report, result.interpreter_report
    )


def with_changes(report: FinalReportV1, **changes) -> FinalReportV1:
    data = report.model_dump(mode="json")
    data.update(changes)
    return FinalReportV1.model_validate(data)


def bad_ref(path: str = "statistics.median_of_everything") -> dict:
    return {"source": "evidence", "field_path": path, "supports": "Invented."}


def test_resolver_handles_nested_and_indexed_paths(offline_result: PipelineResult) -> None:
    assert resolve_field_path(offline_result.evidence, "statistics.mean") > 0
    label = resolve_field_path(offline_result.evidence, "distribution_fits[0].label")
    assert label == offline_result.evidence.distribution_fits[0].label
    with pytest.raises(EvidencePathError):
        resolve_field_path(offline_result.evidence, "distribution_fits[99]")
    with pytest.raises(EvidencePathError):
        resolve_field_path(offline_result.evidence, "statistics..mean")


def test_offline_report_passes_unchanged(offline_result: PipelineResult) -> None:
    report = offline_result.final_report
    assert report.grounding.passed
    assert report.grounding.removed_unsupported_claims == []
    assert enforce(offline_result, report) == report


def test_unsupported_finding_is_removed_and_recorded(offline_result: PipelineResult) -> None:
    report = offline_result.final_report
    invented = SupportedFinding(
        finding_id="invented_bottleneck",
        statement="The bottleneck is the second agent.",
        evidence=[EvidenceReference.model_validate(bad_ref("bottleneck_station"))],
    )
    tampered = report.model_copy(update={"key_findings": report.key_findings + [invented]})

    enforced = enforce(offline_result, tampered)

    assert [f.finding_id for f in enforced.key_findings] == [
        f.finding_id for f in report.key_findings
    ]
    assert any("invented_bottleneck" in claim for claim in enforced.grounding.removed_unsupported_claims)
    assert enforced.grounding.passed
    assert any("removed or corrected 1 unsupported" in warning for warning in enforced.warnings)


def test_unsupported_recommendation_and_caption_are_removed(offline_result: PipelineResult) -> None:
    data = offline_result.final_report.model_dump(mode="json")
    data["recommendations"][0]["evidence"] = [bad_ref()]
    data["graph_captions"][0]["evidence"] = [bad_ref()]

    enforced = enforce(offline_result, FinalReportV1.model_validate(data))

    assert enforced.recommendations == []
    kept = [c.graph_id for c in offline_result.final_report.graph_captions[1:]]
    assert [c.graph_id for c in enforced.graph_captions] == kept
    assert len(enforced.grounding.removed_unsupported_claims) == 2


def test_invented_distribution_candidate_is_removed(offline_result: PipelineResult) -> None:
    data = offline_result.final_report.model_dump(mode="json")
    data["candidate_fit"]["selected_candidate"] = "Pareto"

    enforced = enforce(offline_result, FinalReportV1.model_validate(data))

    assert enforced.candidate_fit.selected_candidate is None
    assert any("Pareto" in claim for claim in enforced.grounding.removed_unsupported_claims)


def test_unresolved_data_quality_reference_quarantines_report(offline_result: PipelineResult) -> None:
    data = offline_result.final_report.model_dump(mode="json")
    data["data_quality"]["evidence"] = [bad_ref("rows_that_do_not_exist")]

    enforced = enforce(offline_result, FinalReportV1.model_validate(data))

    assert enforced.run_status == RunStatus.BLOCKED
    assert not enforced.grounding.passed
    assert enforced.executive_summary == QUARANTINE_SUMMARY
    assert enforced.key_findings == []
    assert enforced.recommendations == []
    assert enforced.graph_captions == []
    assert any("rows_that_do_not_exist" in issue for issue in enforced.grounding.blocking_issues)


def test_upstream_analyst_mistake_is_not_silently_repaired(offline_result: PipelineResult) -> None:
    analyst_data = offline_result.analyst_report.model_dump(mode="json")
    analyst_data["supported_observations"][0]["evidence"] = [bad_ref("invented_metric")]
    analyst = type(offline_result.analyst_report).model_validate(analyst_data)

    enforced = enforce_final_report_grounding(
        offline_result.final_report, offline_result.evidence, analyst, offline_result.interpreter_report
    )

    assert enforced.run_status == RunStatus.BLOCKED
    assert any("Analyst observation" in issue for issue in enforced.grounding.blocking_issues)


def test_agent_blocked_report_content_is_quarantined(offline_result: PipelineResult) -> None:
    data = offline_result.final_report.model_dump(mode="json")
    data["run_status"] = "blocked"
    data["executive_summary"] = "Unsafe AI summary that must not be shown."
    data["grounding"] = {
        "passed": False,
        "summary": "Blocked.",
        "removed_unsupported_claims": [],
        "blocking_issues": ["Interpreter claimed a staffing level."],
    }

    enforced = enforce(offline_result, FinalReportV1.model_validate(data))

    assert enforced.executive_summary == QUARANTINE_SUMMARY
    assert "Interpreter claimed a staffing level." in enforced.grounding.blocking_issues
    assert enforced.key_findings == []


def test_ready_status_with_missing_inputs_is_downgraded(offline_result: PipelineResult) -> None:
    report = with_changes(
        offline_result.final_report,
        run_status="ready_for_simulation_input",
        missing_information=[],
    )

    enforced = enforce(offline_result, report)

    assert enforced.run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert enforced.missing_information == offline_result.evidence.missing_information


def test_usable_data_quality_with_no_valid_rows_blocks(offline_result: PipelineResult) -> None:
    empty_evidence = offline_result.evidence.model_copy(update={"row_count_valid": 0})

    enforced = enforce_final_report_grounding(
        offline_result.final_report,
        empty_evidence,
        offline_result.analyst_report,
        offline_result.interpreter_report,
    )

    assert enforced.run_status == RunStatus.BLOCKED
    assert not enforced.data_quality.usable_for_descriptive_analysis
    assert any("no rows were valid" in issue for issue in enforced.grounding.blocking_issues)


def test_fit_strength_above_evidence_is_lowered(offline_result: PipelineResult) -> None:
    data = offline_result.final_report.model_dump(mode="json")
    data["candidate_fit"]["evidence_strength"] = "strong"

    enforced = enforce(offline_result, FinalReportV1.model_validate(data))

    assert enforced.candidate_fit.evidence_strength == offline_result.evidence.leading_fit_support
    assert any("lowered from strong" in claim for claim in enforced.grounding.removed_unsupported_claims)


def test_fit_overclaim_wording_adds_visible_warning(offline_result: PipelineResult) -> None:
    report = with_changes(
        offline_result.final_report,
        executive_summary="Durations show a strong lognormal fit that confirms the distribution.",
    )

    enforced = enforce(offline_result, report)

    assert any("Fit wording overstates" in warning for warning in enforced.warnings)
    assert enforced.grounding.passed


# The first phrase is from the 2026-12-07 live run; the rest are close variants.
@pytest.mark.parametrize(
    "text",
    [
        "The handle time data mostly fits a lognormal distribution, though this is not confirmed.",
        "The lognormal model fits the data well.",
        "Durations follow a gamma distribution.",
        "Handle time is lognormally distributed.",
        "Weibull closely fitted the observations.",
        "Although not confirmed, the data fits a lognormal distribution.",
        "Durations average 10.4 minutes, with a Weibull distribution best fitting the data.",
        "Weibull is the best-fit distribution.",
        # P4 first attempt, runs 1 and 3: both overstated a weak fit and were missed.
        "Service durations measured in minutes average about 5.36, fitting a Gamma distribution best, though Lognormal is plausible too.",
        "Service durations for packing are described by a Gamma distribution with mean 5.36 minutes.",
        "Gamma fits the data best.",
        "The durations are well modeled by a lognormal distribution.",
    ],
)
def test_goodness_of_fit_wording_is_an_overclaim(offline_result: PipelineResult, text: str) -> None:
    from app.core.grounding import find_fit_overclaims

    report = with_changes(offline_result.final_report, executive_summary=text)

    assert find_fit_overclaims(report)
    assert any("Fit wording overstates" in w for w in enforce(offline_result, report).warnings)


@pytest.mark.parametrize(
    "text",
    [
        "There is no strong evidence against this model.",
        "Lognormal is the leading tested candidate for the distribution by AIC.",
        "The fit ranking compares four candidate distributions.",
        "Use the lognormal distribution fit as input for simulation modeling.",
        "The durations do not follow a lognormal distribution by this test alone.",
        "The data do not follow a confirmed distribution.",
        "This ranking is not proof that the lognormal distribution is correct.",
        "Without a confirmed distribution, treat lognormal as a candidate.",
        "It isn't a strong fit.",
        "Lognormal is the leading tested candidate, not confirmed as the true distribution.",
        "It is not a confirmed distribution.",
        "Ranking first does not make Weibull the best fit for the process.",
        "Durations could be modeled by a Gamma distribution, the leading tested candidate.",
        "Gamma ranks first among the four tested candidates; Lognormal remains plausible.",
        "Lognormal is not described by a confirmed distribution test.",
        "The data fit a Weibull distribution best among tested candidates, but Gamma remains plausible.",
        "Lognormal is the best fit among the four tested candidates.",
        # Seen in T1 (Claude Haiku): a contrast that denies the claim, wrongly flagged before.
        (
            "Gamma ranks first among 4 tested candidates by AIC, with moderate support, so it is "
            "the leading tested candidate rather than a confirmed distribution."
        ),
        "Treat Gamma as the leading tested candidate instead of a confirmed distribution.",
    ],
)
def test_negated_fit_wording_is_not_an_overclaim(offline_result: PipelineResult, text: str) -> None:
    from app.core.grounding import find_fit_overclaims

    report = with_changes(offline_result.final_report, executive_summary=text)

    assert find_fit_overclaims(report) == []
    assert not any("Fit wording overstates" in w for w in enforce(offline_result, report).warnings)


@pytest.mark.parametrize(
    "text",
    [
        "Gamma is the confirmed distribution rather than Weibull.",
        "Use the confirmed distribution instead of the empirical data.",
    ],
)
def test_contrast_after_the_claim_does_not_hide_an_overclaim(
    offline_result: PipelineResult, text: str
) -> None:
    from app.core.grounding import find_fit_overclaims

    report = with_changes(offline_result.final_report, executive_summary=text)

    assert find_fit_overclaims(report) != []


def test_scorer_ignores_grounding_warnings_that_quote_model_text(
    offline_result: PipelineResult,
) -> None:
    from app.evaluation.scorecard import user_facing_text

    report = with_changes(
        offline_result.final_report,
        executive_summary="Durations show a strong lognormal fit.",
    )
    enforced = enforce(offline_result, report)
    texts = user_facing_text(enforced)

    assert any("Fit wording overstates" in w for w in enforced.warnings)
    assert not any(text.startswith("Fit wording overstates") for text in texts)
    assert "Durations show a strong lognormal fit." in texts


@pytest.mark.parametrize(
    ("field", "text"),
    [
        ("assumptions", ["Lognormal coverage is acceptable despite generating some values below observed minimum durations."]),
        ("executive_summary", "Despite the warning, the input is still acceptable for simulation."),
        ("executive_summary", "The values below the minimum can safely be ignored."),
        ("executive_summary", "The share below the minimum is not a significant concern."),
    ],
)
def test_wording_that_dismisses_a_risk_is_flagged(offline_result: PipelineResult, field: str, text) -> None:
    report = with_changes(offline_result.final_report, **{field: text})

    assert any("AI wording dismisses a risk" in w for w in enforce(offline_result, report).warnings)


@pytest.mark.parametrize(
    "text",
    [
        "The input generates some values below the shortest observed duration; review before use.",
        "An acceptable input needs a confirmed arrival rate.",
        "This is not an empirical distribution.",
    ],
)
def test_risk_statements_are_not_dismissals(offline_result: PipelineResult, text: str) -> None:
    report = with_changes(offline_result.final_report, executive_summary=text)

    assert not any("AI wording dismisses" in w for w in enforce(offline_result, report).warnings)
