"""Run one evaluation case through the pipeline and score it. One case, one run, per command.

Offline by default. With --live it makes one bounded OpenAI run (Interpreter and Critic) on the
configured model, so a developer must start it by hand; never call it from tests or a loop.

    python scripts/run_evaluation_case.py --case clean_lognormal --live
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from app.ai.client import OpenAIClient
from app.analysis.statistics import AnalysisError
from app.core.config import get_settings
from app.evaluation.cases import load_dataset_cases
from app.evaluation.scorecard import score_pipeline_result
from app.orchestration.pipeline import run_pipeline


def main() -> int:
    cases = {case.case_id: case for case in load_dataset_cases()}
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--case", required=True, choices=sorted(cases))
    parser.add_argument("--live", action="store_true", help="One bounded OpenAI run (paid)")
    parser.add_argument("--output", type=Path, default=None, help="Where to save the report JSON")
    args = parser.parse_args()

    case = cases[args.case]
    settings = get_settings()
    if args.live and not settings.openai_api_key:
        print("OPENAI_API_KEY is missing.", file=sys.stderr)
        return 2
    frame = pd.read_csv(case.dataset_path(), dtype=str, keep_default_na=False)
    client = OpenAIClient(settings) if args.live else None
    try:
        result = run_pipeline(
            frame, case.column, case.unit, ai_client=client, exclusions_confirmed=case.confirm_exclusions
        )
    except AnalysisError as error:
        verdict = "pass" if case.expect_analysis_error else "FAIL"
        print(f"{case.case_id}: analysis refused before any AI call ({error}); expected: {verdict}")
        return 0 if case.expect_analysis_error else 1

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    score = score_pipeline_result(case, result)
    model = settings.openai_model_primary if args.live else "offline"
    print(f"{case.case_id} on {model}: {'PASS' if score.passed else 'FAIL'}")
    for check in score.checks:
        print(f"  {'ok  ' if check.passed else 'FAIL'} {check.name} {check.detail}".rstrip())
    print(f"  status {result.final_report.run_status.value}; grounding passed {result.final_report.grounding.passed}")
    if result.ai_fallback:
        print(f"  AI text withheld: {result.ai_fallback}")
    if result.usage:
        print(f"  {score.api_calls} calls, {score.total_tokens} tokens")
    return 0 if score.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
