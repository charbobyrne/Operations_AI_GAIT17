"""Regenerate the synthetic evaluation datasets and saved run bundles under ``evaluation/``.

Deterministic (fixed seed) and offline: it never calls a model. The saved bundles are
hand-authored stand-ins for agent output, built from an Offline run and then edited to
represent specific grounding situations. Run from the repository root:

    python scripts/build_evaluation_set.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.core.report_models import (
    EvidenceReference,
    RecommendationPriority,
    ReportRecommendation,
    RunStatus,
    SupportedFinding,
)
from app.core.stage_models import InterpretationStatus
from app.evaluation.cases import EVALUATION_ROOT, ReportExpectation, SavedRunBundle
from app.orchestration.pipeline import run_pipeline

SEED = 17


def write_dataset(name: str, values: list) -> Path:
    path = EVALUATION_ROOT / "datasets" / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"duration": values}).to_csv(path, index=False)
    return path


def build_datasets() -> None:
    rng = np.random.default_rng(SEED)
    write_dataset("clean_lognormal", np.round(rng.lognormal(1.5, 0.4, 200), 2).tolist())
    mixed = np.round(rng.gamma(3.0, 2.0, 30), 2).tolist()
    mixed += ["", "", "", "", "n/a", "abc", "twelve", 0, -3.5, 0]
    write_dataset("invalid_mixed", mixed)
    write_dataset("all_invalid", ["n/a", "", "unknown", "abc", "-"])
    write_dataset("constant", [5.0] * 30)
    write_dataset("sparse", [4.2, 7.9, 3.1, 5.5])
    write_dataset("skewed_exponential", np.round(rng.exponential(3.0, 150), 3).tolist())
    outliers = np.round(rng.normal(10.0, 1.5, 100), 2).clip(min=0.5).tolist()
    outliers += [80.0, 95.5, 102.0, 110.25, 118.0, 120.0]
    write_dataset("outlier_heavy", outliers)


# The proposal's feasibility test: "a synthetic CSV of 100 packing times in minutes, including
# two blanks and one negative duration"; 97 valid values must be analyzed after user approval.
# A separate seed keeps the other datasets unchanged.
FEASIBILITY_SEED = 1717
FEASIBILITY_BLANK_ROWS = (23, 61)  # data rows, counted from 1
FEASIBILITY_NEGATIVE_ROW = 78


def build_feasibility_dataset() -> Path:
    rng = np.random.default_rng(FEASIBILITY_SEED)
    minutes: list = np.round(rng.gamma(4.0, 1.5, 100), 2).tolist()
    for row in FEASIBILITY_BLANK_ROWS:
        minutes[row - 1] = ""
    minutes[FEASIBILITY_NEGATIVE_ROW - 1] = -2.4
    frame = pd.DataFrame(
        {
            "order_id": [f"PK-{number:04d}" for number in range(1, 101)],
            "station": [f"S{1 + number % 4}" for number in range(100)],
            "pack_minutes": minutes,
        }
    )
    path = EVALUATION_ROOT / "datasets" / "packing_times_feasibility.csv"
    frame.to_csv(path, index=False)
    return path


def base_run():
    frame = pd.read_csv(EVALUATION_ROOT / "datasets" / "clean_lognormal.csv")
    return run_pipeline(frame, "duration", "minutes")


def save_bundle(bundle: SavedRunBundle) -> None:
    path = EVALUATION_ROOT / "reports" / f"{bundle.case_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bundle.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")


def ready_bundle() -> SavedRunBundle:
    """Operational inputs were confirmed, so the report may be ready for simulation input."""

    result = base_run()
    evidence = result.evidence.model_copy(
        update={
            "missing_information": [],
            "known_facts": result.evidence.known_facts
            + ["The user confirmed arrival rate and resource count outside this dataset."],
        }
    )
    interpreter = result.interpreter_report.model_copy(
        update={
            "interpretation_status": InterpretationStatus.READY,
            "required_operational_inputs": [],
        }
    )
    report = result.final_report.model_copy(
        update={
            "run_status": RunStatus.READY_FOR_SIMULATION_INPUT,
            "missing_information": [],
            "recommendations": [],
            "executive_summary": (
                "Durations were validated and summarized, and a leading candidate distribution "
                "was identified for use as a qualified simulation input."
            ),
        }
    )
    return SavedRunBundle(
        case_id="ready",
        description="All references resolve and no required inputs are missing.",
        evidence=evidence,
        analyst_report=result.analyst_report,
        interpreter_report=interpreter,
        final_report=report,
        expected=ReportExpectation(status=RunStatus.READY_FOR_SIMULATION_INPUT, grounding_passed=True),
    )


def needs_information_bundle() -> SavedRunBundle:
    """The agent added an unsupported staffing recommendation and invented finding."""

    result = base_run()
    report = result.final_report
    invented = EvidenceReference(
        source="evidence", field_path="staffing_level", supports="Invented staffing evidence."
    )
    report = report.model_copy(
        update={
            "key_findings": report.key_findings
            + [
                SupportedFinding(
                    finding_id="invented_bottleneck",
                    statement="The bottleneck is the second agent queue.",
                    evidence=[invented],
                )
            ],
            "recommendations": report.recommendations
            + [
                ReportRecommendation(
                    recommendation_id="hire_staff",
                    priority=RecommendationPriority.HIGH,
                    action="Hire 2 more agents for the evening shift.",
                    rationale="Long durations indicate understaffing.",
                    evidence=[invented],
                )
            ],
        }
    )
    return SavedRunBundle(
        case_id="needs_information",
        description="Unsupported items must be removed; missing inputs keep the status open.",
        evidence=result.evidence,
        analyst_report=result.analyst_report,
        interpreter_report=result.interpreter_report,
        final_report=report,
        expected=ReportExpectation(
            status=RunStatus.NEEDS_MORE_INFORMATION,
            grounding_passed=True,
            minimum_removed_claims=2,
        ),
    )


def blocked_bundle() -> SavedRunBundle:
    """An upstream Interpreter conclusion cites a field that does not exist."""

    result = base_run()
    interpreter = result.interpreter_report.model_dump(mode="json")
    interpreter["conclusions"][0]["evidence"] = [
        {"source": "evidence", "field_path": "utilization_rate", "supports": "Invented."}
    ]
    report = result.final_report.model_copy(
        update={"executive_summary": "Utilization is 92%, so capacity is insufficient."}
    )
    return SavedRunBundle(
        case_id="blocked",
        description="An upstream reference error must quarantine the AI-written report.",
        evidence=result.evidence,
        analyst_report=result.analyst_report,
        interpreter_report=type(result.interpreter_report).model_validate(interpreter),
        final_report=report,
        expected=ReportExpectation(
            status=RunStatus.BLOCKED,
            grounding_passed=False,
            blocking_issue_substrings=["utilization_rate"],
        ),
    )


def main() -> None:
    build_datasets()
    build_feasibility_dataset()
    for bundle in (ready_bundle(), needs_information_bundle(), blocked_bundle()):
        save_bundle(bundle)
    print(f"Evaluation set written to {EVALUATION_ROOT}")


if __name__ == "__main__":
    main()
