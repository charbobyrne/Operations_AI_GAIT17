from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.core.ai_contracts import ColumnReviewV1, CriticReviewV1
from app.core.report_models import EvidenceStrength, FinalReportV1
from app.core.stage_models import AnalystReportV1, InterpreterReportV1


class ExclusionSummary(BaseModel):
    blank: int = 0
    non_numeric: int = 0
    non_positive: int = 0
    non_finite: int = 0

    @property
    def total(self) -> int:
        return self.blank + self.non_numeric + self.non_positive + self.non_finite


class DescriptiveStatistics(BaseModel):
    count: int
    mean: float
    median: float
    standard_deviation: float
    minimum: float
    maximum: float


class DistributionFitResult(BaseModel):
    name: str
    label: str
    parameters: dict[str, float]
    ks_statistic: float
    ks_pvalue: float
    aic: float
    delta_aic: float = 0
    rank: int = 0


class SimulationInputSpec(BaseModel):
    """A fitted candidate restated for simulation tools; built by code, never by a model."""

    rank: int
    distribution: str
    label: str
    unit: str
    mean: float
    standard_deviation: float
    median: float
    parameters: dict[str, float]
    arena: str
    numpy: str
    caution: str


class HistogramBin(BaseModel):
    start: float
    end: float
    count: int
    density: float


class DistributionCurvePoint(BaseModel):
    distribution: str
    label: str
    x: float
    density: float
    cumulative_probability: float


class ECDFPoint(BaseModel):
    x: float
    cumulative_probability: float


class BoxPlotSummary(BaseModel):
    whisker_minimum: float
    first_quartile: float
    median: float
    third_quartile: float
    whisker_maximum: float
    lower_fence: float
    upper_fence: float
    outlier_count: int


class VisualizationData(BaseModel):
    histogram: list[HistogramBin] = Field(default_factory=list)
    distribution_curves: list[DistributionCurvePoint] = Field(default_factory=list)
    ecdf: list[ECDFPoint] = Field(default_factory=list)
    box_plot: BoxPlotSummary


InputSource = Literal["entered", "example", "derived"]
InputNote = Annotated[str, Field(max_length=300)]


class OperationalInputs(BaseModel):
    """Optional queue inputs; they are never derived from the duration data itself.

    Each value records where it came from: typed by the user ("entered"), a Quick fill example
    ("example"), or estimated from the file's timestamp or resource columns ("derived"). Notes
    carry the caveats of a derived value into the report.
    """

    arrival_rate_per_hour: float | None = Field(default=None, gt=0, le=1_000_000)
    resource_count: int | None = Field(default=None, ge=1, le=10_000)
    arrival_rate_source: InputSource = "entered"
    resource_count_source: InputSource = "entered"
    notes: list[InputNote] = Field(default_factory=list, max_length=2)
    # The busiest hour of the day, when the file's timestamps show a clear rush; derived only.
    peak_arrival_rate_per_hour: float | None = Field(default=None, gt=0, le=1_000_000)
    peak_hour: int | None = Field(default=None, ge=0, le=23)


class EvidencePackage(BaseModel):
    column: str
    unit: str
    row_count_original: int
    row_count_valid: int
    exclusions: ExclusionSummary
    statistics: DescriptiveStatistics
    distribution_fits: list[DistributionFitResult] = Field(default_factory=list)
    excluded_percent: float = 0.0
    leading_fit_support: EvidenceStrength = EvidenceStrength.NOT_ASSESSED
    leading_fit_support_reason: str = "No distribution ranking was produced."
    known_facts: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=lambda: ["arrival rate", "number of resources"])
    operational_inputs: OperationalInputs = Field(default_factory=OperationalInputs)
    offered_utilization: float | None = None
    outlier_count: int = 0
    recording_step: float | None = None
    # True when the user confirmed the unit and the exclusions before the run (the proposal's
    # "after user approval"); the app's Run button requires it.
    exclusions_confirmed: bool = False
    # What AI 1 suggested and what the user confirmed, when the column review ran before the run.
    column_review_note: str | None = Field(default=None, max_length=400)
    peak_offered_utilization: float | None = None
    simulation_inputs: list[SimulationInputSpec] = Field(default_factory=list, max_length=2)


class AIStageResult(BaseModel):
    stage: str
    summary: str
    warnings: list[str] = Field(default_factory=list)
    blocking: bool = False


class AIUsageRecord(BaseModel):
    task: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency_seconds: float = 0.0


class PipelineResult(BaseModel):
    evidence: EvidencePackage
    visualizations: VisualizationData
    analyst: AIStageResult
    interpreter: AIStageResult
    critic: AIStageResult
    analyst_report: AnalystReportV1
    interpreter_report: InterpreterReportV1
    final_report: FinalReportV1
    ai_enabled: bool = False
    usage: list[AIUsageRecord] = Field(default_factory=list)
    critic_review: CriticReviewV1 | None = None
    # AI 1's column review, when it ran before this run (the proposal's standard OpenAI flow).
    column_review: ColumnReviewV1 | None = None
    # Why AI text was withheld and replaced by the computed explanation, if it was.
    ai_fallback: str | None = None

    @property
    def ai_completed(self) -> bool:
        return self.ai_enabled and self.ai_fallback is None
