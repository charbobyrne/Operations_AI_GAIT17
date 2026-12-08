"""Run the complete sample pipeline from CSV to JSON report."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai.anthropic_client import AnthropicClient
from app.ai.catalog import MODEL_CATALOG, settings_for
from app.ai.client import OpenAIClient
from app.analysis.statistics import describe_exclusions, preview_exclusions
from app.core.config import get_settings
from app.core.models import OperationalInputs
from app.data.csv_loader import load_csv
from app.orchestration.pipeline import (
    estimate_column_review,
    estimate_pipeline_cost,
    record_column_review_usage,
    record_pipeline_usage,
    review_columns,
    run_pipeline,
)

DEFAULT_INPUT = ROOT / "sample_data" / "call_center_calls.csv"
DEFAULT_OUTPUT = ROOT / "output" / "sample_e2e_report.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze the included call-center data and optionally run all OpenAI stages."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="CSV file to analyze")
    parser.add_argument("--column", default="handle_seconds", help="Positive numeric duration column")
    parser.add_argument("--unit", default="seconds", help="Unit displayed in the report")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="JSON report path")
    parser.add_argument("--arrival-rate", type=float, default=None, help="Arrivals per hour (optional)")
    parser.add_argument("--resources", type=int, default=None, help="Parallel resources (optional)")
    parser.add_argument(
        "--peak-hour", type=int, default=None, help="Busiest hour of the day, 0-23 (optional)"
    )
    parser.add_argument(
        "--peak-rate", type=float, default=None, help="Arrivals per hour in the busiest hour (optional)"
    )
    parser.add_argument(
        "--inputs-source",
        choices=["entered", "example", "derived"],
        default="entered",
        help="Where the arrival rate and resources came from; the report words its caveat to match",
    )
    parser.add_argument(
        "--confirm-exclusions",
        action="store_true",
        help="Confirm the unit and the rows validation excludes (required when any are excluded)",
    )
    parser.add_argument(
        "--column-review",
        action="store_true",
        help="Start with AI 1, the column review (the app's standard OpenAI flow). --column and "
        "--unit are your review of its suggestion; the run's three calls share one client.",
    )
    parser.add_argument(
        "--model",
        choices=sorted(MODEL_CATALOG),
        default=None,
        help="T1 comparison only: run both stages on this catalog model (one bounded run). "
        "Its usage is not added to the cost-calibration history.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use deterministic placeholders even when OPENAI_API_KEY is configured",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.input.exists():
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 2

    settings = get_settings()
    profile = MODEL_CATALOG[args.model] if args.model else None
    if profile is not None:
        settings = settings_for(profile, settings)
    key_name = "ANTHROPIC_API_KEY" if profile and profile.provider == "anthropic" else "OPENAI_API_KEY"
    key = settings.anthropic_api_key if key_name == "ANTHROPIC_API_KEY" else settings.openai_api_key
    if args.offline and args.column_review:
        print("--column-review needs a live model; it cannot run with --offline.", file=sys.stderr)
        return 2
    if not args.offline and not key:
        print(
            f"{key_name} is missing. Copy .env.example to .env and add your key, "
            "or rerun with --offline.",
            file=sys.stderr,
        )
        return 2

    frame = load_csv(args.input.read_bytes())
    summary, _ = preview_exclusions(frame, args.column)
    print(
        f"Rows: {len(frame)}; to analyze: {len(frame) - summary.total}; "
        f"to exclude: {describe_exclusions(summary)}; unit: {args.unit}"
    )
    if summary.total and not args.confirm_exclusions:
        print("Rows would be excluded. Review them, then rerun with --confirm-exclusions.")
        return 2
    inputs = OperationalInputs(
        arrival_rate_per_hour=args.arrival_rate,
        resource_count=args.resources,
        arrival_rate_source=args.inputs_source,
        resource_count_source=args.inputs_source,
        peak_hour=args.peak_hour,
        peak_arrival_rate_per_hour=args.peak_rate,
    )
    if args.offline:
        client = None
    elif profile is not None and profile.provider == "anthropic":
        client = AnthropicClient(settings, profile)
    else:
        client = OpenAIClient(settings, profile)
    estimate = None
    column_review = None
    if client is not None:
        estimate = estimate_pipeline_cost(frame, args.column, args.unit, settings, inputs=inputs)
        calls = "two calls"
        about, most = estimate.estimated_cost_usd, estimate.maximum_cost_usd
        if args.column_review:
            first = estimate_column_review(frame, settings)
            calls = "three calls"
            about, most = about + first.estimated_cost_usd, most + first.maximum_cost_usd
        print(f"Estimated cost: about ${about:.4f}, at most ${most:.4f} ({calls}, no retries).")
    if args.column_review:
        print("AI 1: reviewing the columns...")
        try:
            column_review, dropped = review_columns(frame, client)
        finally:
            if profile is None:
                record_column_review_usage(
                    frame, client.usage_records, settings, completed=column_review is not None
                )
        print(
            f"AI 1 suggests: duration column {column_review.duration_column or 'none'} "
            f"({column_review.duration_unit}); arrival timestamps "
            f"{column_review.arrival_time_column or 'none'}; resource IDs "
            f"{column_review.resource_id_column or 'none'}."
        )
        for item in dropped:
            print(f"Ignored a suggestion: {item}.")
        if (column_review.duration_column, column_review.duration_unit) != (args.column, args.unit):
            print(f"Your review (--column, --unit) differs: {args.column} in {args.unit} is used.")

    print(f"Analyzing {len(frame)} rows from {args.input.name}...")
    model_name = profile.model if profile else settings.openai_model_primary
    print(
        "Running deterministic demo stages..."
        if args.offline
        else f"Calling the Interpreter and Critic stages on {model_name}..."
    )
    result = run_pipeline(
        frame,
        args.column,
        args.unit,
        ai_client=client,
        inputs=inputs,
        exclusions_confirmed=args.confirm_exclusions,
        column_review=column_review,
    )
    # Comparison runs use other tokenizers and prices; they must not calibrate the app's estimate.
    if estimate is not None and profile is None:
        record_pipeline_usage(estimate, result.usage, settings, completed=result.ai_completed)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result.model_dump(), indent=2), encoding="utf-8")

    print(f"Valid rows: {result.evidence.row_count_valid}")
    print(f"Excluded rows: {result.evidence.exclusions.total}")
    print(f"Mean: {result.evidence.statistics.mean:.2f} {args.unit}")
    print(f"Report schema: {result.final_report.schema_version}")
    print(f"Report status: {result.final_report.run_status.value}")
    print(f"Grounding passed: {result.final_report.grounding.passed}")
    if result.usage:
        print(f"API tokens: {sum(record.total_tokens for record in result.usage)}")
        if profile is not None:
            cost = sum(
                record.input_tokens * profile.price_input_per_million
                + record.output_tokens * profile.price_output_per_million
                for record in result.usage
            ) / 1_000_000
            print(f"Actual cost at {profile.model} prices: ${cost:.4f}")
    if result.ai_fallback:
        print(f"AI text withheld: {result.ai_fallback}")
    print(f"Report written to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
