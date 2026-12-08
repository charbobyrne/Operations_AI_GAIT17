"""Feasibility test (P4): one Critic call on an explanation with two planted unsupported claims.

Manually started only. It makes exactly one bounded OpenAI call (the Critic), with SDK retries
disabled and the limits in app/core/config.py, and never loops. It is not recorded in the usage
history, because it is not a standard pipeline run and must not calibrate the cost estimate.

    python scripts/run_planted_claim_check.py --output output/p4_planted.json
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai.client import OpenAIClient
from app.core.config import get_settings
from app.data.csv_loader import load_csv
from app.evaluation.feasibility import PLANTED_CLAIMS, run_planted_claim_check
from app.orchestration.pipeline import usage_cost_usd

DATASET = ROOT / "evaluation" / "datasets" / "packing_times_feasibility.csv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "p4_planted.json")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.openai_api_key:
        print("OPENAI_API_KEY is missing; this check needs one live Critic call.", file=sys.stderr)
        return 2

    client = OpenAIClient(settings)
    frame = load_csv(DATASET.read_bytes())
    print("Planted claims:", ", ".join(PLANTED_CLAIMS))
    print("Calling the Critic once...")
    result = run_planted_claim_check(frame, "pack_minutes", "minutes", client)

    tokens = sum(record.total_tokens for record in client.usage_records)
    cost = usage_cost_usd(client.usage_records, settings)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        **result.model_dump(mode="json"),
        "passed": result.passed,
        "usage": [record.model_dump(mode="json") for record in client.usage_records],
    }
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Verdict: {result.review.verdict}")
    print(f"Removed: {result.caught}; cautioned only: {result.cautioned}; missed: {result.missed}")
    print(f"Passed: {result.passed}")
    print(f"Calls: {len(client.usage_records)}; tokens: {tokens:,}; about ${cost:.4f}")
    print(f"Written to: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
