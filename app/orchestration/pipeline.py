from pathlib import Path

import pandas as pd

from app.ai.client import AIClient
from app.ai.cost import (
    CostEstimate,
    UsageHistoryEntry,
    append_usage_history,
    estimate_run_cost,
    load_usage_history,
    token_cost,
)
from app.ai.stages import (
    build_legacy_critic,
    build_legacy_stage_views,
    run_ai_stages,
    run_placeholder_stages,
)
from app.analysis.distributions import build_distribution_analysis
from app.analysis.operations import apply_operational_inputs
from app.analysis.statistics import analyze_duration_column
from app.core.config import Settings
from app.core.grounding import enforce_final_report_grounding
from app.core.models import AIUsageRecord, OperationalInputs, PipelineResult

USAGE_HISTORY_PATH = Path(__file__).resolve().parents[2] / "output" / "usage_history.jsonl"


def run_pipeline(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    ai_client: AIClient | None = None,
    inputs: OperationalInputs | None = None,
) -> PipelineResult:
    evidence = analyze_duration_column(frame, column, unit)
    evidence, visualizations = build_distribution_analysis(frame, column, evidence)
    evidence = apply_operational_inputs(evidence, inputs)
    if ai_client is None:
        analyst_report, interpreter_report, final_report = run_placeholder_stages(evidence)
        usage = []
    else:
        analyst_report, interpreter_report, final_report = run_ai_stages(evidence, ai_client)
        usage = ai_client.usage_records
    final_report = enforce_final_report_grounding(
        final_report, evidence, analyst_report, interpreter_report
    )
    critic = build_legacy_critic(final_report)
    analyst, interpreter = build_legacy_stage_views(analyst_report, interpreter_report)
    return PipelineResult(
        evidence=evidence,
        visualizations=visualizations,
        analyst=analyst,
        interpreter=interpreter,
        critic=critic,
        analyst_report=analyst_report,
        interpreter_report=interpreter_report,
        final_report=final_report,
        ai_enabled=ai_client is not None,
        usage=usage,
    )


def estimate_pipeline_cost(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    settings: Settings,
    history_path: Path = USAGE_HISTORY_PATH,
    inputs: OperationalInputs | None = None,
) -> CostEstimate:
    """Estimate a live run's tokens and cost without calling any model."""

    evidence = analyze_duration_column(frame, column, unit)
    evidence, _ = build_distribution_analysis(frame, column, evidence)
    evidence = apply_operational_inputs(evidence, inputs)
    analyst, interpreter, final_report = run_placeholder_stages(evidence)
    return estimate_run_cost(
        evidence, analyst, interpreter, final_report, settings, load_usage_history(history_path)
    )


def record_pipeline_usage(
    estimate: CostEstimate,
    usage: list[AIUsageRecord],
    settings: Settings,
    history_path: Path = USAGE_HISTORY_PATH,
) -> UsageHistoryEntry | None:
    """Append a live run's actual token usage to the local, untracked history."""

    if not usage:
        return None
    return append_usage_history(history_path, estimate, usage, settings)


def usage_cost_usd(usage: list[AIUsageRecord], settings: Settings) -> float:
    """Cost of recorded usage at the configured per-token prices."""

    return token_cost(
        sum(record.input_tokens for record in usage),
        sum(record.output_tokens for record in usage),
        settings,
    )
