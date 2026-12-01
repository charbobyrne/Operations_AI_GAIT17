from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReportModel(BaseModel):
    """Strict base class for versioned report-contract models."""

    model_config = ConfigDict(extra="forbid")


class RunStatus(StrEnum):
    READY_FOR_SIMULATION_INPUT = "ready_for_simulation_input"
    NEEDS_MORE_INFORMATION = "needs_more_information"
    BLOCKED = "blocked"


class EvidenceStrength(StrEnum):
    NOT_ASSESSED = "not_assessed"
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"


class RecommendationPriority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EvidenceReference(ReportModel):
    """Pointer to a field supplied to the output agent, never free-form evidence."""

    source: Literal["evidence", "analyst", "interpreter"]
    field_path: str = Field(min_length=1, max_length=160)
    supports: str = Field(min_length=1, max_length=240)


class SupportedFinding(ReportModel):
    finding_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    statement: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)


class DataQualityConclusion(ReportModel):
    usable_for_descriptive_analysis: bool
    summary: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)


class CandidateFitConclusion(ReportModel):
    selected_candidate: str | None = Field(default=None, max_length=80)
    evidence_strength: EvidenceStrength = EvidenceStrength.NOT_ASSESSED
    qualification: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(default_factory=list, max_length=8)


class ReportRecommendation(ReportModel):
    recommendation_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    priority: RecommendationPriority
    action: str = Field(min_length=1, max_length=400)
    rationale: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)


class GraphCaption(ReportModel):
    graph_id: Literal["distribution_density", "cumulative_fit", "box_plot", "data_quality"]
    caption: str = Field(min_length=1, max_length=400)
    evidence: list[EvidenceReference] = Field(min_length=1, max_length=8)


class GroundingDecision(ReportModel):
    passed: bool
    summary: str = Field(min_length=1, max_length=500)
    removed_unsupported_claims: list[str] = Field(default_factory=list, max_length=20)
    blocking_issues: list[str] = Field(default_factory=list, max_length=20)


class FinalReportV1(ReportModel):
    """Public contract produced by the Output and Grounding Agent."""

    schema_version: Literal["1.0"] = "1.0"
    run_status: RunStatus
    executive_summary: str = Field(min_length=1, max_length=900)
    data_quality: DataQualityConclusion
    key_findings: list[SupportedFinding] = Field(default_factory=list, max_length=12)
    candidate_fit: CandidateFitConclusion
    assumptions: list[str] = Field(default_factory=list, max_length=20)
    missing_information: list[str] = Field(default_factory=list, max_length=20)
    warnings: list[str] = Field(default_factory=list, max_length=20)
    recommendations: list[ReportRecommendation] = Field(default_factory=list, max_length=12)
    graph_captions: list[GraphCaption] = Field(default_factory=list, max_length=4)
    grounding: GroundingDecision

    @model_validator(mode="after")
    def status_matches_grounding(self) -> "FinalReportV1":
        if self.run_status == RunStatus.BLOCKED and self.grounding.passed:
            raise ValueError("A blocked report cannot have a passing grounding decision.")
        if not self.grounding.passed and self.run_status != RunStatus.BLOCKED:
            raise ValueError("A failed grounding decision must block the report.")
        if self.run_status == RunStatus.READY_FOR_SIMULATION_INPUT and self.missing_information:
            raise ValueError("A report with missing information is not ready for simulation input.")
        return self
