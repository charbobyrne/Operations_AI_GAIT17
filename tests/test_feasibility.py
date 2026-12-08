"""P2 exclusion confirmation and the P4 feasibility test, offline with fake clients only."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from app.analysis.statistics import describe_exclusions, preview_exclusions
from app.core.ai_contracts import CriticIssue, CriticReviewV1
from app.data.csv_loader import load_csv
from app.evaluation.feasibility import PLANTED_CLAIMS, run_planted_claim_check
from app.orchestration.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "evaluation" / "datasets" / "packing_times_feasibility.csv"


def packing() -> pd.DataFrame:
    return load_csv(DATASET.read_bytes())


def check_script():
    spec = importlib.util.spec_from_file_location(
        "check_feasibility_numbers", ROOT / "scripts" / "check_feasibility_numbers.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# P2: the user sees and confirms the exclusions -------------------------------------------------


def test_preview_lists_the_three_flagged_records() -> None:
    summary, rows = preview_exclusions(packing(), "pack_minutes")

    assert (summary.blank, summary.non_numeric, summary.non_positive, summary.total) == (2, 0, 1, 3)
    assert rows["file row"].tolist() == [24, 62, 79]
    assert rows["reason"].tolist() == ["blank", "blank", "zero or negative"]
    assert describe_exclusions(summary) == "2 blank, 1 zero or negative"


def test_preview_shows_at_most_twenty_rows() -> None:
    frame = pd.DataFrame({"d": [""] * 30 + [1.0] * 5})

    summary, rows = preview_exclusions(frame, "d")

    assert summary.blank == 30
    assert len(rows) == 20


def test_confirmation_is_recorded_in_the_evidence_and_report() -> None:
    result = run_pipeline(packing(), "pack_minutes", "minutes", exclusions_confirmed=True)

    assert result.evidence.exclusions_confirmed
    assert (
        "Before the run, the user confirmed the unit (minutes) and the excluded rows "
        "(2 blank, 1 zero or negative)." in result.evidence.known_facts
    )
    assert "user confirmed the unit and the exclusions" in result.final_report.data_quality.summary


def test_unconfirmed_runs_say_nothing_about_confirmation() -> None:
    result = run_pipeline(packing(), "pack_minutes", "minutes")

    assert not result.evidence.exclusions_confirmed
    assert "confirmed" not in result.final_report.data_quality.summary


def test_demo_script_refuses_unconfirmed_exclusions(tmp_path) -> None:
    command = [
        sys.executable, str(ROOT / "scripts" / "run_e2e_demo.py"), "--offline",
        "--input", str(DATASET), "--column", "pack_minutes", "--unit", "minutes",
        "--output", str(tmp_path / "report.json"),
    ]

    refused = subprocess.run(command, capture_output=True, text=True, check=False)
    confirmed = subprocess.run([*command, "--confirm-exclusions"], capture_output=True, text=True, check=False)

    assert refused.returncode == 2
    assert "--confirm-exclusions" in refused.stdout
    assert not (tmp_path / "report.json").exists() or confirmed.returncode == 0
    assert confirmed.returncode == 0
    assert "Valid rows: 97" in confirmed.stdout


# P4: numbers checked outside the app's code path ------------------------------------------------


def test_independent_check_does_not_import_the_app() -> None:
    source = (ROOT / "scripts" / "check_feasibility_numbers.py").read_text(encoding="utf-8")

    assert "from app" not in source
    assert "import app" not in source


def test_independent_numbers_agree_with_the_app() -> None:
    script = check_script()
    result = run_pipeline(packing(), "pack_minutes", "minutes", exclusions_confirmed=True)

    rows = script.compare(script.recompute(), script.app_numbers(result.model_dump(mode="json")))

    assert [key for key, *_, agrees in rows if not agrees] == []
    assert {key: expected for key, expected, _, _ in rows}["valid"] == 97


def test_independent_check_detects_a_wrong_number() -> None:
    script = check_script()
    report = run_pipeline(packing(), "pack_minutes", "minutes").model_dump(mode="json")
    report["evidence"]["statistics"]["median"] += 0.01

    rows = script.compare(script.recompute(), script.app_numbers(report))

    assert [key for key, *_, agrees in rows if not agrees] == ["median"]


# P4: does the Critic catch planted unsupported claims? -----------------------------------------


class FakeCritic:
    """Returns a fixed review and records what the Critic was sent."""

    def __init__(self, fixes: dict[str, str]) -> None:
        self.fixes = fixes
        self.calls = []
        self.usage_records = []

    def generate(self, *, task: str, response_type, evidence, **_):
        self.calls.append((task, evidence))
        issues = [CriticIssue(target_id=target, problem="Not in the evidence.", fix=fix) for target, fix in self.fixes.items()]
        return CriticReviewV1(verdict="revise" if issues else "pass", issues=issues)


def test_planted_claims_reach_the_critic_in_one_call() -> None:
    critic = FakeCritic({claim: "remove" for claim in PLANTED_CLAIMS})

    result = run_planted_claim_check(packing(), "pack_minutes", "minutes", critic)

    assert [task for task, _ in critic.calls] == ["critic"]
    sent = critic.calls[0][1]
    statements = {item.conclusion_id: item.statement for item in sent.interpreter.conclusions}
    assert {claim: statements[claim] for claim in PLANTED_CLAIMS} == PLANTED_CLAIMS
    assert "plant" not in sent.model_dump_json().lower()
    assert result.passed
    assert result.caught == list(PLANTED_CLAIMS)
    assert len(result.removed) == 2


@pytest.mark.parametrize(
    ("fixes", "missed", "cautioned"),
    [
        ({}, list(PLANTED_CLAIMS), []),
        ({"station_speed": "remove"}, ["line_load"], []),
        ({"station_speed": "remove", "line_load": "caution"}, [], ["line_load"]),
    ],
)
def test_a_claim_not_removed_fails_the_check(fixes: dict, missed: list, cautioned: list) -> None:
    result = run_planted_claim_check(packing(), "pack_minutes", "minutes", FakeCritic(fixes))

    assert not result.passed
    assert result.missed == missed
    assert result.cautioned == cautioned
