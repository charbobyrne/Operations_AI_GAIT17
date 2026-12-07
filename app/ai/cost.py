"""Pre-run token and cost estimates for the three bounded OpenAI stages.

Nothing here calls a model. Estimates size the exact payloads the client would send, using
Offline stage reports as stand-ins for the upstream model outputs, and are calibrated against
actual usage recorded from earlier live runs on this machine.
"""

import json
import math
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from app.ai.stages import (
    ANALYST_INSTRUCTIONS,
    INTERPRETER_INSTRUCTIONS,
    OUTPUT_INSTRUCTIONS,
    CritiqueContext,
    InterpretationContext,
)
from app.core.config import Settings
from app.core.models import AIUsageRecord, EvidencePackage
from app.core.report_models import FinalReportV1
from app.core.stage_models import AnalystReportV1, InterpreterReportV1

# Typical characters per token for English and JSON; the ceiling uses a conservative ratio.
CHARS_PER_TOKEN = 4.0
CONSERVATIVE_CHARS_PER_TOKEN = 3.0
CALL_OVERHEAD_TOKENS = 50
CALIBRATION_WINDOW = 20
MAX_HISTORY_LINES = 200
CALIBRATION_RATIO_BOUNDS = (0.25, 4.0)
STAGE_CALLS = 3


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
    proxy_output: BaseModel,
    settings: Settings,
) -> StageEstimate:
    payload_characters = len(payload.model_dump_json(indent=2))
    fixed_characters = len(instructions) + len(json.dumps(response_type.model_json_schema()))
    input_tokens = _tokens(payload_characters + fixed_characters) + CALL_OVERHEAD_TOKENS
    maximum_input = (
        _tokens(settings.openai_max_input_characters + fixed_characters, CONSERVATIVE_CHARS_PER_TOKEN)
        + CALL_OVERHEAD_TOKENS
    )
    output_tokens = min(_tokens(len(proxy_output.model_dump_json())), settings.openai_max_output_tokens)
    return StageEstimate(
        task=task,
        model=model,
        payload_characters=payload_characters,
        estimated_input_tokens=input_tokens,
        estimated_output_tokens=output_tokens,
        maximum_input_tokens=maximum_input,
        maximum_output_tokens=settings.openai_max_output_tokens,
        exceeds_input_limit=payload_characters > settings.openai_max_input_characters,
    )


def calibration_ratios(history: list[UsageHistoryEntry]) -> tuple[float, float, int]:
    """Actual/estimated token ratios from the most recent completed live runs."""

    completed = [entry for entry in history if entry.completed][-CALIBRATION_WINDOW:]
    estimated_in = sum(entry.estimated_input_tokens for entry in completed)
    estimated_out = sum(entry.estimated_output_tokens for entry in completed)
    if not completed or estimated_in <= 0 or estimated_out <= 0:
        return 1.0, 1.0, 0
    low, high = CALIBRATION_RATIO_BOUNDS
    input_ratio = min(high, max(low, sum(e.actual_input_tokens for e in completed) / estimated_in))
    output_ratio = min(high, max(low, sum(e.actual_output_tokens for e in completed) / estimated_out))
    return input_ratio, output_ratio, len(completed)


def estimate_run_cost(
    evidence: EvidencePackage,
    proxy_analyst: AnalystReportV1,
    proxy_interpreter: InterpreterReportV1,
    proxy_final: FinalReportV1,
    settings: Settings,
    history: list[UsageHistoryEntry] | None = None,
) -> CostEstimate:
    primary, critic = settings.openai_model_primary, settings.openai_model_critic
    stages = [
        _estimate_stage(
            "data_analyst", primary, ANALYST_INSTRUCTIONS, evidence, AnalystReportV1,
            proxy_analyst, settings,
        ),
        _estimate_stage(
            "interpreter", primary, INTERPRETER_INSTRUCTIONS,
            InterpretationContext(evidence=evidence, analyst=proxy_analyst),
            InterpreterReportV1, proxy_interpreter, settings,
        ),
        _estimate_stage(
            "output_grounding", critic, OUTPUT_INSTRUCTIONS,
            CritiqueContext(evidence=evidence, analyst=proxy_analyst, interpreter=proxy_interpreter),
            FinalReportV1, proxy_final, settings,
        ),
    ]
    input_ratio, output_ratio, runs = calibration_ratios(history or [])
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
) -> UsageHistoryEntry:
    """Record one live run's estimate and actual usage. Stores token counts only."""

    actual_input = sum(record.input_tokens for record in usage)
    actual_output = sum(record.output_tokens for record in usage)
    entry = UsageHistoryEntry(
        recorded_at=datetime.now(UTC).isoformat(timespec="seconds"),
        models=sorted({record.model for record in usage}),
        calls=len(usage),
        completed=len(usage) == STAGE_CALLS,
        estimated_input_tokens=sum(stage.estimated_input_tokens for stage in estimate.stages),
        estimated_output_tokens=sum(stage.estimated_output_tokens for stage in estimate.stages),
        actual_input_tokens=actual_input,
        actual_output_tokens=actual_output,
        actual_cost_usd=token_cost(actual_input, actual_output, settings),
        stage_latency_seconds=[record.latency_seconds for record in usage],
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(entry.model_dump_json() + "\n")
    return entry
