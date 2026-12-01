import pytest
from pydantic import ValidationError

from app.core.report_models import (
    CandidateFitConclusion,
    DataQualityConclusion,
    EvidenceReference,
    FinalReportV1,
    GroundingDecision,
    RunStatus,
)


def build_report(**updates: object) -> FinalReportV1:
    reference = EvidenceReference(
        source="evidence",
        field_path="statistics.mean",
        supports="Supports the reported mean.",
    )
    values: dict[str, object] = {
        "run_status": RunStatus.NEEDS_MORE_INFORMATION,
        "executive_summary": "The sample supports descriptive analysis only.",
        "data_quality": DataQualityConclusion(
            usable_for_descriptive_analysis=True,
            summary="Validated rows are available.",
            evidence=[reference],
        ),
        "candidate_fit": CandidateFitConclusion(
            qualification="A candidate fit is not proof of the true distribution."
        ),
        "missing_information": ["arrival rate"],
        "grounding": GroundingDecision(passed=True, summary="All displayed claims are grounded."),
    }
    values.update(updates)
    return FinalReportV1(**values)


def test_final_report_v1_is_strict_and_versioned() -> None:
    report = build_report()

    assert report.schema_version == "1.0"
    assert report.run_status == RunStatus.NEEDS_MORE_INFORMATION
    with pytest.raises(ValidationError):
        FinalReportV1(**report.model_dump(), unexpected="not allowed")


def test_failed_grounding_must_block_report() -> None:
    with pytest.raises(ValidationError, match="must block"):
        build_report(grounding=GroundingDecision(passed=False, summary="Unsupported claim found."))


def test_ready_report_cannot_have_missing_inputs() -> None:
    with pytest.raises(ValidationError, match="not ready"):
        build_report(run_status=RunStatus.READY_FOR_SIMULATION_INPUT)
