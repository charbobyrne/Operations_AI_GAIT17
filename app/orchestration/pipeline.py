from pathlib import Path

import pandas as pd
from openai import OpenAIError

from app.ai.client import AIClient, AIOutputError
from app.ai.cost import (
    CostEstimate,
    UsageHistoryEntry,
    append_usage_history,
    estimate_column_review_cost,
    estimate_run_cost,
    load_usage_history,
    token_cost,
)
from app.ai.output_budget import finish_cut_off_text
from app.ai.stages import (
    build_legacy_critic,
    build_legacy_stage_views,
    run_column_review,
    run_critic,
    run_interpreter,
)
from app.analysis.columns import keep_known_columns, profile_columns
from app.analysis.distributions import build_distribution_analysis
from app.analysis.operations import apply_operational_inputs, assess_readiness
from app.analysis.statistics import analyze_duration_column, describe_exclusions
from app.core.ai_contracts import ColumnReviewV1
from app.core.config import Settings
from app.core.grounding import enforce_final_report_grounding
from app.core.models import (
    AIUsageRecord,
    EvidencePackage,
    OperationalInputs,
    PipelineResult,
    VisualizationData,
)
from app.core.report_builder import (
    apply_critic_review,
    build_analyst_report,
    build_final_report,
    build_interpreter_report,
    computed_interpreter_draft,
)

USAGE_HISTORY_PATH = Path(__file__).resolve().parents[2] / "output" / "usage_history.jsonl"

# A failed AI stage never stops the run: the computed explanation is shown instead.
AI_STAGE_FAILURES = (AIOutputError, OpenAIError, RuntimeError, ValueError)
MAX_FALLBACK_REASON = 300
COLUMN_REVIEW_TASK = "data_analyst"


def describe_column_review(review: ColumnReviewV1, column: str, unit: str) -> str:
    """What AI 1 suggested for the duration column and unit, and what the user confirmed."""

    suggested_unit = review.duration_unit if review.duration_unit != "unknown" else "an unknown unit"
    if review.duration_column is None:
        suggestion = "AI 1 suggested no duration column"
    else:
        suggestion = f"AI 1 suggested the duration column '{review.duration_column}' in {suggested_unit}"
    if review.duration_column == column and review.duration_unit == unit:
        return f"{suggestion}; the user reviewed and kept it."
    return f"{suggestion}; the user reviewed it and chose '{column}' in {unit}."


def build_evidence(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    inputs: OperationalInputs | None = None,
    exclusions_confirmed: bool = False,
    column_review: ColumnReviewV1 | None = None,
) -> tuple[EvidencePackage, VisualizationData]:
    """All deterministic analysis: statistics, fits, supplied inputs, and readiness."""

    evidence = analyze_duration_column(frame, column, unit)
    if column_review is not None:
        note = describe_column_review(column_review, column, unit)
        evidence = evidence.model_copy(
            update={"column_review_note": note, "known_facts": [*evidence.known_facts, note]}
        )
    if exclusions_confirmed:
        evidence = evidence.model_copy(
            update={
                "exclusions_confirmed": True,
                "known_facts": [
                    *evidence.known_facts,
                    (f"Before the run, the user confirmed the unit ({unit}) and the excluded rows "
                    f"({describe_exclusions(evidence.exclusions)})."),
                ],
            }
        )
    evidence, visualizations = build_distribution_analysis(frame, column, evidence)
    evidence = apply_operational_inputs(evidence, inputs)
    return assess_readiness(evidence), visualizations


def run_pipeline(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    ai_client: AIClient | None = None,
    inputs: OperationalInputs | None = None,
    exclusions_confirmed: bool = False,
    column_review: ColumnReviewV1 | None = None,
) -> PipelineResult:
    """One analysis run. With a client that already made the AI 1 column review, the run's usage
    covers all three calls, and the client's limit of three calls applies to the whole run."""

    evidence, visualizations = build_evidence(
        frame, column, unit, inputs, exclusions_confirmed, column_review
    )
    analyst_report = build_analyst_report(evidence)
    interpreter_report, removed = build_interpreter_report(
        evidence, analyst_report, computed_interpreter_draft(evidence)
    )
    warnings: list[str] = []
    review = None
    fallback = None

    if ai_client is None:
        warnings.append("Offline mode: the explanation was written by code; no AI stage ran.")
    else:
        try:
            draft, shortened = finish_cut_off_text(
                run_interpreter(evidence, analyst_report, ai_client)
            )
            ai_interpreter, ai_removed = build_interpreter_report(evidence, analyst_report, draft)
            review, shortened_by_critic = finish_cut_off_text(
                run_critic(evidence, ai_interpreter, ai_client)
            )
            shortened += shortened_by_critic
        except AI_STAGE_FAILURES as error:
            fallback = str(error)[:MAX_FALLBACK_REASON]
            warnings.append(
                f"AI text was withheld because a stage failed ({fallback}). "
                "The explanation shown was written by code."
            )
        else:
            if review.verdict == "block":
                fallback = "The Critic judged the AI explanation unsafe."
                removed = [f"Critic blocked the explanation: {issue.problem}" for issue in review.issues]
                warnings.append(
                    "The Critic judged the AI explanation unsafe, so it was withheld. "
                    "The explanation shown was written by code."
                )
            else:
                interpreter_report, critic_removed, critic_warnings = apply_critic_review(
                    evidence, analyst_report, ai_interpreter, review
                )
                removed = ai_removed + critic_removed
                warnings += critic_warnings
                if shortened:
                    warnings.append(
                        f"{shortened} AI-written item(s) reached their length limit and were ended "
                        "at the last complete sentence or word."
                    )

    final_report = build_final_report(evidence, interpreter_report, removed, warnings)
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
        usage=list(ai_client.usage_records) if ai_client is not None else [],
        critic_review=review,
        column_review=column_review,
        ai_fallback=fallback,
    )


def review_columns(
    frame: pd.DataFrame, client: AIClient, user_note: str = ""
) -> tuple[ColumnReviewV1, list[str]]:
    """AI 1: one bounded call that suggests column roles; unknown column names are dropped."""

    review = run_column_review(profile_columns(frame, user_note), client)
    return keep_known_columns(review, frame)


def estimate_column_review(frame: pd.DataFrame, settings: Settings, user_note: str = "") -> CostEstimate:
    """Estimate the optional AI 1 call without calling any model."""

    return estimate_column_review_cost(profile_columns(frame, user_note), settings)


def estimate_pipeline_cost(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    settings: Settings,
    history_path: Path = USAGE_HISTORY_PATH,
    inputs: OperationalInputs | None = None,
) -> CostEstimate:
    """Estimate a live run's tokens and cost without calling any model."""

    evidence, _ = build_evidence(frame, column, unit, inputs)
    return estimate_run_cost(evidence, settings, load_usage_history(history_path))


def record_pipeline_usage(
    estimate: CostEstimate,
    usage: list[AIUsageRecord],
    settings: Settings,
    history_path: Path = USAGE_HISTORY_PATH,
    completed: bool = False,
) -> UsageHistoryEntry | None:
    """Append a live run's actual token usage to the local, untracked history.

    `completed` must be true only when every AI stage succeeded; only such runs calibrate.
    """

    # AI 1 is recorded on its own when it runs, so its call is left out of the run's entry.
    usage = [record for record in usage if record.task != COLUMN_REVIEW_TASK]
    if not usage:
        return None
    return append_usage_history(history_path, estimate, usage, settings, completed=completed)


def record_column_review_usage(
    frame: pd.DataFrame,
    usage: list[AIUsageRecord],
    settings: Settings,
    user_note: str = "",
    history_path: Path = USAGE_HISTORY_PATH,
    completed: bool = False,
) -> UsageHistoryEntry | None:
    """Append the optional column review's token usage to the same local history.

    Its entry lists the task "data_analyst", so it never calibrates the analysis estimate.
    """

    if not usage:
        return None
    estimate = estimate_column_review(frame, settings, user_note)
    return append_usage_history(history_path, estimate, usage, settings, completed=completed)


def usage_cost_usd(usage: list[AIUsageRecord], settings: Settings) -> float:
    """Cost of recorded usage at the configured per-token prices."""

    return token_cost(
        sum(record.input_tokens for record in usage),
        sum(record.output_tokens for record in usage),
        settings,
    )
