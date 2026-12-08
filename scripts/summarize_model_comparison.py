"""Score saved T1 comparison runs offline and print a Markdown table. Never calls a model."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.evaluation.comparison import comparison_markdown, load_comparison_runs, summarize_models


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "output" / "t1")
    parser.add_argument("--json", type=Path, default=None, help="Also write per-model summaries as JSON")
    args = parser.parse_args()
    rows = load_comparison_runs(args.folder)
    if not rows:
        print(f"No saved runs named <model>__<case>.json in {args.folder}", file=sys.stderr)
        return 2
    print(comparison_markdown(rows), end="")
    if args.json is not None:
        summaries = [summary.model_dump() for summary in summarize_models(rows)]
        args.json.write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
