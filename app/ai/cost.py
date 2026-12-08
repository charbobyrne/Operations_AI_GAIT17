"""Pre-run token and cost estimates for the bounded OpenAI stages.

Nothing here calls a model. Estimates size the exact payloads the client would send, using
computed stand-ins for the model replies. They are calibrated against actual usage recorded from
earlier complete live runs of the same pipeline version on this machine. The maximum output of
each stage is the worst-case size of its contract, never more than the per-call cap.
"""

import json
import math
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from app.ai.output_budget import worst_case_tokens
from app.ai.stages import (
    COLUMN_REVIEW_INSTRUCTIONS,
    CRITIC_INSTRUCTIONS,
    INTERPRETER_INSTRUCTIONS,
    CritiqueContext,
    InterpretationContext,
)
from app.core.ai_contracts import (
    ColumnContext,
    ColumnReviewV1,
    CriticReviewV1,
    InterpreterDraftV1,
)
from app.core.config import Settings
from app.core.models import AIUsageRecord, EvidencePackage
from app.core.report_builder import (
    build_analyst_report,
    build_interpreter_report,
    computed_interpreter_draft,
)

# Typical characters per token for English and JSON; the ceiling uses a conservative ratio.
CHARS_PER_TOKEN = 4.0
CONSERVATIVE_CHARS_PER_TOKEN = 3.0
CALL_OVERHEAD_TOKENS = 50
# Before any calibration, assume a reply uses this share of its contract's worst case.
TYPICAL_SHARE_OF_WORST_CASE = 0.5
CALIBRATION_WINDOW = 20
MAX_HISTORY_LINES = 200
CALIBRATION_RATIO_BOUNDS = (0.25, 4.0)
# Version 2: code-built reports with the Interpreter and Critic stages.
PIPELINE_VERSION = "2"


class StageEstimate(BaseModel):
    task: str
    model: str
    payload_characters: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    maximum_input_tokens: int
    maximum_output_tokens: int
    exceeds_input_limit: bool = False


class CostEstimate(BaseModel):
    stages: list[StageEstimate]
    estimated_input_tokens: int
    estimated_output_tokens: int
    estimated_cost_usd: float
    maximum_input_tokens: int
    maximum_output_tokens: int
    maximum_cost_usd: float
    calibration_runs: int = 0
    input_ratio: float = 1.0
    output_ratio: float = 1.0
    price_input_per_million: float
    price_output_per_million: float

    @property
    def exceeds_input_limit(self) -> bool:
        return any(stage.exceeds_input_limit for stage in self.stages)


class UsageHistoryEntry(BaseModel):
    recorded_at: str
    models: list[str]
    calls: int
    completed: bool
    estimated_input_tokens: int
    estimated_output_tokens: int
    actual_input_tokens: int
    actual_output_tokens: int
    actual_cost_usd: float
    stage_latency_seconds: list[float] = []
    pipeline_version: str = "1"
    stage_tasks: list[str] = []
    stage_input_tokens: list[int] = []
    stage_output_tokens: list[int] = []


def token_cost(input_tokens: int, output_tokens: int, settings: Settings) -> float:
    return (
        input_tokens * settings.openai_price_input_per_million
        + output_tokens * settings.openai_price_output_per_million
    ) / 1_000_000


def _tokens(characters: int, chars_per_token: float = CHARS_PER_TOKEN) -> int:
    return math.ceil(characters / chars_per_token)


def _estimate_stage(
    task: str,
    model: str,
    instructions: str,
    payload: BaseModel,
    response_type: type[BaseModel],
    settings: Settings,
) -> StageEstimate:
    payload_characters = len(payload.model_dump_json())
    fixed_characters = len(instructions) + len(json.dumps(response_type.model_json_schema()))
    input_tokens = _tokens(payload_characters + fixed_characters) + CALL_OVERHEAD_TOKENS
    maximum_input = (
        _tokens(settings.openai_max_input_characters + fixed_characters, CONSERVATIVE_CHARS_PER_TOKEN)
        + CALL_OVERHEAD_TOKENS
    )
    maximum_output = min(worst_case_tokens(response_type), settings.openai_max_output_tokens)
    return StageEstimate(
        task=task,
        model=model,
        payload_characters=payload_characters,
        estimated_input_tokens=input_tokens,
        estimated_output_tokens=math.ceil(maximum_output * TYPICAL_SHARE_OF_WORST_CASE),
        maximum_input_tokens=maximum_input,
        maximum_output_tokens=maximum_output,
        exceeds_input_limit=payload_characters > settings.openai_max_input_characters,
    )


# Only full analysis runs calibrate; column reviews are recorded but estimated separately.
PIPELINE_STAGE_TASKS = ("interpreter", "critic")


def calibration_ratios(history: list[UsageHistoryEntry]) -> tuple[float, float, int]:
    """Actual/estimated token ratios from recent complete runs of the current pipeline."""

    completed = [
        entry
        for entry in history
        if entry.completed
        and entry.pipeline_version == PIPELINE_VERSION
        and tuple(entry.stage_tasks) == PIPELINE_STAGE_TASKS
    ][-CALIBRATION_WINDOW:]
    estimated_in = sum(entry.estimated_input_tokens for entry in completed)
    estimated_out = sum(entry.estimated_output_tokens for entry in completed)
    if not completed or estimated_in <= 0 or estimated_out <= 0:
        return 1.0, 1.0, 0
    low, high = CALIBRATION_RATIO_BOUNDS
    input_ratio = min(high, max(low, sum(e.actual_input_tokens for e in completed) / estimated_in))
    output_ratio = min(high, max(low, sum(e.actual_output_tokens for e in completed) / estimated_out))
    return input_ratio, output_ratio, len(completed)


def _combine(stages: list[StageEstimate], settings: Settings, history: list[UsageHistoryEntry]) -> CostEstimate:
    # Only runs of the configured models calibrate: another model writes a different number of
    # tokens for the same evidence (gpt-6.2-sol also reasons), so its ratios would mislead.
    models = {settings.openai_model_primary, settings.openai_model_critic}
    history = [entry for entry in history if set(entry.models) <= models]
    input_ratio, output_ratio, runs = calibration_ratios(history)
    maximum_input = sum(stage.maximum_input_tokens for stage in stages)
    maximum_output = sum(stage.maximum_output_tokens for stage in stages)
    estimated_input = min(
        maximum_input, round(sum(s.estimated_input_tokens for s in stages) * input_ratio)
    )
    estimated_output = min(
        maximum_output, round(sum(s.estimated_output_tokens for s in stages) * output_ratio)
    )
    return CostEstimate(
        stages=stages,
        estimated_input_tokens=estimated_input,
        estimated_output_tokens=estimated_output,
        estimated_cost_usd=token_cost(estimated_input, estimated_output, settings),
        maximum_input_tokens=maximum_input,
        maximum_output_tokens=maximum_output,
        maximum_cost_usd=token_cost(maximum_input, maximum_output, settings),
        calibration_runs=runs,
        input_ratio=input_ratio,
        output_ratio=output_ratio,
        price_input_per_million=settings.openai_price_input_per_million,
        price_output_per_million=settings.openai_price_output_per_million,
    )


def estimate_run_cost(
    evidence: EvidencePackage,
    settings: Settings,
    history: list[UsageHistoryEntry] | None = None,
) -> CostEstimate:
    """Estimate the Interpreter and Critic calls of one analysis run."""

    analyst = build_analyst_report(evidence)
    interpreter, _ = build_interpreter_report(evidence, analyst, computed_interpreter_draft(evidence))
    stages = [
        _estimate_stage(
            "interpreter", settings.openai_model_primary, INTERPRETER_INSTRUCTIONS,
            InterpretationContext(evidence=evidence, analyst=analyst), InterpreterDraftV1, settings,
        ),
        _estimate_stage(
            "critic", settings.openai_model_critic, CRITIC_INSTRUCTIONS,
            CritiqueContext(evidence=evidence, interpreter=interpreter), CriticReviewV1, settings,
        ),
    ]
    return _combine(stages, settings, history or [])


def estimate_column_review_cost(context: ColumnContext, settings: Settings) -> CostEstimate:
    """Estimate the optional AI 1 column review; it is not calibrated."""

    stage = _estimate_stage(
        "data_analyst", settings.openai_model_primary, COLUMN_REVIEW_INSTRUCTIONS,
        context, ColumnReviewV1, settings,
    )
    return _combine([stage], settings, [])


def load_usage_history(path: Path) -> list[UsageHistoryEntry]:
    """Read the most recent history entries; unreadable lines are skipped."""

    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()[-MAX_HISTORY_LINES:]
    entries = []
    for line in lines:
        try:
            entries.append(UsageHistoryEntry.model_validate_json(line))
        except ValueError:
            continue
    return entries


def append_usage_history(
    path: Path,
    estimate: CostEstimate,
    usage: list[AIUsageRecord],
    settings: Settings,
    completed: bool = False,
) -> UsageHistoryEntry:
    """Record one live run's estimate and actual usage. Stores token counts only."""

    actual_input = sum(record.input_tokens for record in usage)
    actual_output = sum(record.output_tokens for record in usage)
    entry = UsageHistoryEntry(
        recorded_at=datetime.now(UTC).isoformat(timespec="seconds"),
        models=sorted({record.model for record in usage}),
        calls=len(usage),
        completed=completed and len(usage) == len(estimate.stages),
        estimated_input_tokens=sum(stage.estimated_input_tokens for stage in estimate.stages),
        estimated_output_tokens=sum(stage.estimated_output_tokens for stage in estimate.stages),
        actual_input_tokens=actual_input,
        actual_output_tokens=actual_output,
        actual_cost_usd=token_cost(actual_input, actual_output, settings),
        stage_latency_seconds=[record.latency_seconds for record in usage],
        pipeline_version=PIPELINE_VERSION,
        stage_tasks=[record.task for record in usage],
        stage_input_tokens=[record.input_tokens for record in usage],
        stage_output_tokens=[record.output_tokens for record in usage],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(entry.model_dump_json() + "\n")
    return entry
