from enum import StrEnum
from typing import Literal

from pydantic import Field, model_validator

from app.core.report_models import (
    EvidenceReference,
    EvidenceStrength,
    RecommendationPriority,
    ReportModel,
)


class AnalysisStatus(StrEnum):
    READY = "ready"
    LIMITED = "limited"
    BLOCKED = "blocked"


class InterpretationStatus(StrEnum):
    READY = "ready"
    NEEDS_MORE_INFORMATION = "needs_more_information"
    BLOCKED = "blocked"


class AnalystObservation(ReportModel):
    observation_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    category: Literal["data_quality", "descriptive", "distribution", "limitation"]
    statement: str = Field(min_length=1, max_length=500)
    qualification: str = Field(default="", max_length=400)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)
    safe_for_interpretation: bool = True


class AnalystDistributionAssessment(ReportModel):
    selected_candidate: str | None = Field(default=None, max_length=80)
    evidence_strength: EvidenceStrength = EvidenceStrength.NOT_ASSESSED
    qualification: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=8)


class AnalystReportV1(ReportModel):
    """Typed contract produced by the Data Analyst Agent."""

    schema_version: Literal["1.0"] = "1.0"
    analysis_status: AnalysisStatus
    data_quality_summary: str = Field(min_length=1, max_length=600)
    supported_observations: list[AnalystObservation] = Field(default_factory=list, max_length=20)
    distribution_assessment: AnalystDistributionAssessment
    limitations: list[str] = Field(default_factory=list, max_length=20)
    missing_fields: list[str] = Field(default_factory=list, max_length=20)
    warnings: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_observations(self) -> "AnalystReportV1":
        identifiers = [item.observation_id for item in self.supported_observations]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Analyst observation IDs must be unique.")
        references = [
            reference
            for observation in self.supported_observations
            for reference in observation.evidence
        ] + self.distribution_assessment.evidence
        if any(reference.source != "evidence" for reference in references):
            raise ValueError("Analyst evidence references must point to deterministic evidence.")
        if self.analysis_status == AnalysisStatus.READY and not self.supported_observations:
            raise ValueError("A ready analyst report requires at least one supported observation.")
        return self


class InterpreterConclusion(ReportModel):
    conclusion_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    statement: str = Field(min_length=1, max_length=600)
    source_observation_ids: list[str] = Field(min_length=1, max_length=12)
    required_inputs: list[str] = Field(default_factory=list, max_length=20)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=8)


class InterpreterNextAction(ReportModel):
    action_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    priority: RecommendationPriority
    action: str = Field(min_length=1, max_length=400)
    rationale: str = Field(min_length=1, max_length=500)
    source_conclusion_ids: list[str] = Field(min_length=1, max_length=12)


class InterpreterReportV1(ReportModel):
    """Typed contract produced by the Interpreter and Simulation Input Agent."""

    schema_version: Literal["1.0"] = "1.0"
    interpretation_status: InterpretationStatus
    summary: str = Field(min_length=1, max_length=900)
    conclusions: list[InterpreterConclusion] = Field(default_factory=list, max_length=16)
    required_operational_inputs: list[str] = Field(default_factory=list, max_length=20)
    assumptions: list[str] = Field(default_factory=list, max_length=20)
    unsupported_questions: list[str] = Field(default_factory=list, max_length=20)
    recommended_next_actions: list[InterpreterNextAction] = Field(default_factory=list, max_length=12)
    warnings: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_identifiers_and_status(self) -> "InterpreterReportV1":
        conclusion_ids = [item.conclusion_id for item in self.conclusions]
        if len(conclusion_ids) != len(set(conclusion_ids)):
            raise ValueError("Interpreter conclusion IDs must be unique.")
        action_ids = [item.action_id for item in self.recommended_next_actions]
        if len(action_ids) != len(set(action_ids)):
            raise ValueError("Interpreter action IDs must be unique.")
        if (
            self.interpretation_status == InterpretationStatus.READY
            and self.required_operational_inputs
        ):
            raise ValueError("An interpreter report with required inputs is not ready.")
        return self
