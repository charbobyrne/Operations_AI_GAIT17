"""Small, hard-bounded contracts for what each model call is allowed to write.

Models write only these. Code turns them into the richer versioned reports
(`AnalystReportV1`, `InterpreterReportV1`, `FinalReportV1`). Every list and string has a hard
limit, so the largest valid reply fits within the per-call output-token cap. A test checks this
guarantee.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.core.report_models import RecommendationPriority, ReportModel

Identifier = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,31}$", max_length=32)]
ShortText = Annotated[str, Field(min_length=1, max_length=160)]


class DraftConclusion(ReportModel):
    conclusion_id: Identifier
    statement: str = Field(min_length=1, max_length=200)
    source_observation_ids: list[Identifier] = Field(min_length=1, max_length=2)


class DraftAction(ReportModel):
    action_id: Identifier
    priority: RecommendationPriority
    action: str = Field(min_length=1, max_length=140)
    rationale: str = Field(min_length=1, max_length=140)
    source_conclusion_ids: list[Identifier] = Field(min_length=1, max_length=2)


class InterpreterDraftV1(ReportModel):
    """AI 2: a plain-language explanation of computed evidence, with assumptions labeled."""

    schema_version: Literal["1.0"] = "1.0"
    summary: str = Field(min_length=1, max_length=400)
    conclusions: list[DraftConclusion] = Field(default_factory=list, max_length=3)
    next_actions: list[DraftAction] = Field(default_factory=list, max_length=2)
    assumptions: list[ShortText] = Field(default_factory=list, max_length=2)


class CriticIssue(ReportModel):
    target_id: Identifier = Field(description="A conclusion_id, an action_id, or 'summary'.")
    problem: ShortText
    fix: Literal["remove", "caution"]


class CriticReviewV1(ReportModel):
    """AI 3: corrections, cautions, and unsupported claims to remove before display."""

    schema_version: Literal["1.0"] = "1.0"
    verdict: Literal["pass", "revise", "block"]
    issues: list[CriticIssue] = Field(default_factory=list, max_length=4)
    cautions: list[ShortText] = Field(default_factory=list, max_length=2)


class ColumnRole(ReportModel):
    column: str = Field(min_length=1, max_length=80)
    meaning: str = Field(min_length=1, max_length=100)


class ColumnReviewV1(ReportModel):
    """AI 1: provisional column meanings, quality flags, and questions for the user."""

    schema_version: Literal["1.0"] = "1.0"
    duration_column: str | None = Field(default=None, max_length=80)
    duration_unit: Literal["milliseconds", "seconds", "minutes", "hours", "unknown"] = "unknown"
    arrival_time_column: str | None = Field(default=None, max_length=80)
    resource_id_column: str | None = Field(default=None, max_length=80)
    column_meanings: list[ColumnRole] = Field(default_factory=list, max_length=5)
    quality_flags: list[ShortText] = Field(default_factory=list, max_length=3)
    questions_for_user: list[ShortText] = Field(default_factory=list, max_length=2)


class ColumnProfile(BaseModel):
    """Computed profile of one CSV column, sent to AI 1 instead of the whole file."""

    name: str
    numeric_share: float
    distinct_values: int
    examples: list[str]


class ColumnContext(BaseModel):
    row_count: int
    columns: list[ColumnProfile]
    sample_rows: list[dict[str, str]] = Field(default_factory=list)
    user_note: str = ""
