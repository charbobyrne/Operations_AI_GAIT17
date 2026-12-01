import pytest
from pydantic import ValidationError

from app.core.lineage import validate_stage_lineage
from app.core.report_models import EvidenceReference
from app.core.stage_models import (
    AnalysisStatus,
    AnalystDistributionAssessment,
    AnalystObservation,
    AnalystReportV1,
    InterpretationStatus,
    InterpreterConclusion,
    InterpreterReportV1,
)


def evidence_reference() -> EvidenceReference:
    return EvidenceReference(
        source="evidence",
        field_path="statistics.mean",
        supports="Supports the observation.",
    )


def analyst_report(*, safe: bool = True) -> AnalystReportV1:
    return AnalystReportV1(
        analysis_status=AnalysisStatus.READY,
        data_quality_summary="Validated data is available.",
        supported_observations=[
            AnalystObservation(
                observation_id="duration_summary",
                category="descriptive",
                statement="The duration has a computed mean.",
                evidence=[evidence_reference()],
                safe_for_interpretation=safe,
            )
        ],
        distribution_assessment=AnalystDistributionAssessment(
            qualification="No distribution conclusion is required."
        ),
    )


def interpreter_report(observation_id: str = "duration_summary") -> InterpreterReportV1:
    return InterpreterReportV1(
        interpretation_status=InterpretationStatus.NEEDS_MORE_INFORMATION,
        summary="More operational inputs are required.",
        conclusions=[
            InterpreterConclusion(
                conclusion_id="capacity_unknown",
                statement="Capacity cannot yet be determined.",
                source_observation_ids=[observation_id],
                required_inputs=["arrival rate"],
            )
        ],
        required_operational_inputs=["arrival rate"],
    )


def test_versioned_stage_reports_and_valid_lineage() -> None:
    analyst = analyst_report()
    interpreter = interpreter_report()

    validate_stage_lineage(analyst, interpreter)
    assert analyst.schema_version == "1.0"
    assert interpreter.schema_version == "1.0"


def test_interpreter_cannot_use_unknown_observation() -> None:
    with pytest.raises(ValueError, match="unavailable or unsafe"):
        validate_stage_lineage(analyst_report(), interpreter_report("invented_observation"))


def test_interpreter_cannot_use_unsafe_observation() -> None:
    with pytest.raises(ValueError, match="unavailable or unsafe"):
        validate_stage_lineage(analyst_report(safe=False), interpreter_report())


def test_ready_interpreter_cannot_have_required_inputs() -> None:
    with pytest.raises(ValidationError, match="not ready"):
        InterpreterReportV1(
            interpretation_status=InterpretationStatus.READY,
            summary="Ready.",
            required_operational_inputs=["arrival rate"],
        )
