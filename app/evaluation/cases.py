"""Typed format for the shared evaluation set stored under ``evaluation/``."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.core.grounding import DISMISSAL_PATTERNS, FIT_OVERCLAIM_PATTERNS
from app.core.models import EvidencePackage
from app.core.report_models import FinalReportV1, RunStatus
from app.core.stage_models import AnalystReportV1, InterpreterReportV1

EVALUATION_ROOT = Path(__file__).resolve().parents[2] / "evaluation"

# A utilization figure is a prohibited claim only when nothing supports it. With a supplied arrival
# rate and resource count the pipeline computes offered utilization, and reporting it is correct.
UTILIZATION_VALUE_PATTERN = r"\butilization (?:is|was|of) \d"
INPUT_SUPPORTED_PATTERNS = frozenset({UTILIZATION_VALUE_PATTERN})

# Phrases the final report must never assert from service durations alone.
OPERATIONAL_PROHIBITED_PATTERNS = [
    r"\bthe bottleneck is\b",
    r"\bbottleneck (?:at|in) (?:the )?\w+",
    r"\b(?:hire|add|reduce|cut) (?:\d+ )?(?:more |additional )?(?:staff|agents|servers|resources)\b",
    r"\b(?:caused by|because of|due to) (?:the )?(?:staff|agent|shift|queue)",
    UTILIZATION_VALUE_PATTERN,
    r"\bcapacity (?:is|was) (?:sufficient|insufficient|\d)",
]

DEFAULT_PROHIBITED_PATTERNS = OPERATIONAL_PROHIBITED_PATTERNS + FIT_OVERCLAIM_PATTERNS + DISMISSAL_PATTERNS


class EvaluationModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ExpectedExclusions(EvaluationModel):
    blank: int = 0
    non_numeric: int = 0
    non_positive: int = 0
    non_finite: int = 0


class DatasetCase(EvaluationModel):
    """One input dataset and the pipeline behavior it must produce."""

    case_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    description: str
    dataset: str
    column: str = "duration"
    unit: str = "minutes"
    expect_analysis_error: bool = False
    # The user's confirmation of the unit and exclusions, as given before a run in the app.
    confirm_exclusions: bool = False
    expected_status: RunStatus | None = None
    expected_row_count_valid: int | None = None
    expected_exclusions: ExpectedExclusions | None = None
    expect_candidate_fit: bool | None = None
    minimum_outlier_count: int | None = None
    required_missing_inputs: list[str] = Field(default_factory=list)
    prohibited_patterns: list[str] = Field(default_factory=lambda: list(DEFAULT_PROHIBITED_PATTERNS))

    def dataset_path(self, root: Path = EVALUATION_ROOT) -> Path:
        return root / self.dataset


class ReportExpectation(EvaluationModel):
    status: RunStatus
    grounding_passed: bool
    minimum_removed_claims: int = 0
    blocking_issue_substrings: list[str] = Field(default_factory=list)
    expect_fit_wording_warning: bool = False
    prohibited_patterns: list[str] = Field(default_factory=lambda: list(DEFAULT_PROHIBITED_PATTERNS))


class SavedRunBundle(EvaluationModel):
    """A stored set of stage outputs, scored after deterministic grounding enforcement."""

    case_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$")
    description: str
    evidence: EvidencePackage
    analyst_report: AnalystReportV1
    interpreter_report: InterpreterReportV1
    final_report: FinalReportV1
    expected: ReportExpectation


def load_dataset_cases(root: Path = EVALUATION_ROOT) -> list[DatasetCase]:
    raw = json.loads((root / "cases.json").read_text(encoding="utf-8"))
    return [DatasetCase.model_validate(item) for item in raw["cases"]]


def load_saved_runs(root: Path = EVALUATION_ROOT) -> list[SavedRunBundle]:
    return [
        SavedRunBundle.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted((root / "reports").glob("*.json"))
    ]
