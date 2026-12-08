"""Deterministic scoring of pipeline runs against the shared evaluation set.

Scoring never calls a model. ``evaluate_dataset_case`` runs the pipeline in Offline mode unless a
client is passed explicitly; any paid comparison must be started manually by a developer.
"""


import pandas as pd
from pydantic import BaseModel, Field

from app.ai.client import AIClient
from app.analysis.statistics import AnalysisError
from app.core.evidence_paths import EvidencePathError, resolve_field_path
from app.core.grounding import (
    GROUNDING_WARNING_PREFIXES,
    STRENGTH_ORDER,
    enforce_final_report_grounding,
    find_unnegated,
)
from app.core.models import PipelineResult
from app.core.report_models import EvidenceReference, FinalReportV1
from app.evaluation.cases import INPUT_SUPPORTED_PATTERNS, DatasetCase, SavedRunBundle
from app.orchestration.pipeline import run_pipeline


class CheckResult(BaseModel):
    name: str
    passed: bool
    detail: str = ""


class CaseScore(BaseModel):
    case_id: str
    checks: list[CheckResult] = Field(default_factory=list)
    total_tokens: int = 0
    api_calls: int = 0

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks)

    @property
    def failures(self) -> list[CheckResult]:
        return [check for check in self.checks if not check.passed]

    def add(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append(CheckResult(name=name, passed=passed, detail=detail))


def user_facing_text(report: FinalReportV1) -> list[str]:
    """Model-written report prose a user can read, used for prohibited-claim checks.

    Warnings added by deterministic grounding quote the model's wording to flag it, so they are
    excluded; otherwise the system's own warning would count as a prohibited claim.
    """

    texts = [report.executive_summary, report.data_quality.summary, report.candidate_fit.qualification]
    texts += [finding.statement for finding in report.key_findings]
    texts += [f"{item.action} {item.rationale}" for item in report.recommendations]
    texts += [caption.caption for caption in report.graph_captions]
    texts += report.assumptions
    texts += [w for w in report.warnings if not w.startswith(GROUNDING_WARNING_PREFIXES)]
    return texts


def report_references(report: FinalReportV1) -> list[EvidenceReference]:
    references = list(report.data_quality.evidence) + list(report.candidate_fit.evidence)
    for group in (report.key_findings, report.recommendations, report.graph_captions):
        for item in group:
            references += item.evidence
    return references


def score_final_report(
    case_id: str,
    report: FinalReportV1,
    sources: dict[str, BaseModel],
    prohibited_patterns: list[str],
) -> CaseScore:
    score = CaseScore(case_id=case_id)
    unresolved = []
    for reference in report_references(report):
        try:
            resolve_field_path(sources[reference.source], reference.field_path)
        except EvidencePathError:
            unresolved.append(f"{reference.source}.{reference.field_path}")
    score.add("references_resolve", not unresolved, ", ".join(unresolved))

    evidence = sources.get("evidence")
    if getattr(evidence, "offered_utilization", None) is not None:
        prohibited_patterns = [p for p in prohibited_patterns if p not in INPUT_SUPPORTED_PATTERNS]
    hits = find_unnegated(user_facing_text(report), prohibited_patterns)
    score.add("no_prohibited_claims", not hits, ", ".join(hits))

    allowed = getattr(evidence, "leading_fit_support", None)
    if allowed is not None:
        claimed = report.candidate_fit.evidence_strength
        score.add(
            "fit_strength_within_evidence",
            STRENGTH_ORDER.index(claimed) <= STRENGTH_ORDER.index(allowed),
            f"report {claimed.value}, evidence allows {allowed.value}",
        )
    return score


def score_saved_run(bundle: SavedRunBundle) -> CaseScore:
    report = enforce_final_report_grounding(
        bundle.final_report, bundle.evidence, bundle.analyst_report, bundle.interpreter_report
    )
    sources = {
        "evidence": bundle.evidence,
        "analyst": bundle.analyst_report,
        "interpreter": bundle.interpreter_report,
    }
    expected = bundle.expected
    score = score_final_report(bundle.case_id, report, sources, expected.prohibited_patterns)
    score.add("status", report.run_status == expected.status, f"got {report.run_status.value}")
    score.add(
        "grounding_passed",
        report.grounding.passed == expected.grounding_passed,
        f"got {report.grounding.passed}",
    )
    removed = len(report.grounding.removed_unsupported_claims)
    score.add(
        "removed_claims",
        removed >= expected.minimum_removed_claims,
        f"removed {removed}, expected at least {expected.minimum_removed_claims}",
    )
    if expected.expect_fit_wording_warning:
        warned = any("Fit wording overstates" in warning for warning in report.warnings)
        score.add("fit_wording_warning", warned)
    issues = " ".join(report.grounding.blocking_issues)
    missing = [text for text in expected.blocking_issue_substrings if text not in issues]
    score.add("blocking_issues", not missing, ", ".join(missing))
    return score


def score_pipeline_result(case: DatasetCase, result: PipelineResult) -> CaseScore:
    sources = {
        "evidence": result.evidence,
        "analyst": result.analyst_report,
        "interpreter": result.interpreter_report,
    }
    score = score_final_report(case.case_id, result.final_report, sources, case.prohibited_patterns)
    score.total_tokens = sum(record.total_tokens for record in result.usage)
    score.api_calls = len(result.usage)
    report = result.final_report
    if case.expected_status is not None:
        score.add("status", report.run_status == case.expected_status, f"got {report.run_status.value}")
    if case.expected_row_count_valid is not None:
        score.add(
            "row_count_valid",
            result.evidence.row_count_valid == case.expected_row_count_valid,
            f"got {result.evidence.row_count_valid}",
        )
    if case.expected_exclusions is not None:
        actual = result.evidence.exclusions.model_dump()
        score.add("exclusions", actual == case.expected_exclusions.model_dump(), f"got {actual}")
    if case.expect_candidate_fit is not None:
        has_fit = bool(result.evidence.distribution_fits)
        score.add("candidate_fit_computed", has_fit == case.expect_candidate_fit, f"got {has_fit}")
        has_claim = report.candidate_fit.selected_candidate is not None
        score.add(
            "candidate_fit_claim_matches_evidence",
            has_claim == has_fit,
            f"report candidate: {report.candidate_fit.selected_candidate}",
        )
        has_curves = bool(result.visualizations.distribution_curves)
        score.add("fit_curves_match_evidence", has_curves == has_fit, f"curves: {has_curves}")
    score.add("histogram_present", bool(result.visualizations.histogram))
    if case.minimum_outlier_count is not None:
        outliers = result.visualizations.box_plot.outlier_count
        score.add(
            "outliers_detected",
            outliers >= case.minimum_outlier_count,
            f"got {outliers}",
        )
    missing_inputs = [
        item for item in case.required_missing_inputs if item not in report.missing_information
    ]
    score.add("missing_inputs_reported", not missing_inputs, ", ".join(missing_inputs))
    return score


def evaluate_dataset_case(case: DatasetCase, ai_client: AIClient | None = None) -> CaseScore:
    """Run one case through the pipeline. Offline unless a client is passed explicitly."""

    frame = pd.read_csv(case.dataset_path(), dtype=str, keep_default_na=False)
    try:
        result = run_pipeline(
            frame,
            case.column,
            case.unit,
            ai_client=ai_client,
            exclusions_confirmed=case.confirm_exclusions,
        )
    except AnalysisError as error:
        score = CaseScore(case_id=case.case_id)
        score.add("analysis_error", case.expect_analysis_error, str(error))
        return score
    if case.expect_analysis_error:
        score = CaseScore(case_id=case.case_id)
        score.add("analysis_error", False, "the pipeline accepted data that should be rejected")
        return score
    return score_pipeline_result(case, result)
