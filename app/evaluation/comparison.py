"""Offline scoring of saved T1 model-comparison runs. It never calls a model.

Each saved run is one `scripts/run_e2e_demo.py --model ...` report, stored as
`output/t1/<model>__<case>.json` (round 1) or `<model>__<case>__r<N>.json` (round N). Every run
is scored by the same code-only checks.
"""

import math
from pathlib import Path

from pydantic import BaseModel

from app.ai.catalog import MODEL_CATALOG
from app.core.grounding import GROUNDING_WARNING_PREFIXES
from app.core.models import PipelineResult
from app.evaluation.cases import DEFAULT_PROHIBITED_PATTERNS
from app.evaluation.scorecard import score_final_report


class ComparisonRow(BaseModel):
    model: str
    case: str
    round: int = 1
    completed: bool
    status: str
    grounding_passed: bool
    checks_passed: int
    checks_total: int
    failed_checks: list[str]
    flagged_wording: int
    removed_claims: int
    critic_verdict: str
    critic_issues: int
    input_tokens: int
    output_tokens: int
    latency_seconds: float
    cost_usd: float
    fallback: str = ""

    @property
    def failure_kind(self) -> str:
        """A short label for why the AI text was withheld, for charts; empty when it completed."""

        if self.completed:
            return ""
        text = self.fallback
        if "not valid JSON" in text:
            return "invalid JSON"
        if "at most" in text and "character" in text:
            return "length limit"
        if "output limit" in text:
            return "token cap"
        if "declined" in text:
            return "refusal"
        return "other"


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a success rate; sound for small samples and 0 or all."""

    if trials == 0:
        return 0.0, 1.0
    rate = successes / trials
    centre = rate + z * z / (2 * trials)
    spread = z * math.sqrt(rate * (1 - rate) / trials + z * z / (4 * trials * trials))
    denominator = 1 + z * z / trials
    return max(0.0, (centre - spread) / denominator), min(1.0, (centre + spread) / denominator)


class ModelSummary(BaseModel):
    model: str
    provider: str
    runs: int
    completed: int
    completion_rate: float
    completion_low: float
    completion_high: float
    cost_per_run_usd: float
    failure_kinds: dict[str, int]


def summarize_models(rows: list[ComparisonRow]) -> list[ModelSummary]:
    summaries = []
    for model, profile in MODEL_CATALOG.items():
        own = [row for row in rows if row.model == model]
        if not own:
            continue
        completed = sum(row.completed for row in own)
        low, high = wilson_interval(completed, len(own))
        kinds: dict[str, int] = {}
        for row in own:
            if row.failure_kind:
                kinds[row.failure_kind] = kinds.get(row.failure_kind, 0) + 1
        summaries.append(
            ModelSummary(
                model=model,
                provider=profile.provider,
                runs=len(own),
                completed=completed,
                completion_rate=completed / len(own),
                completion_low=low,
                completion_high=high,
                cost_per_run_usd=sum(row.cost_usd for row in own) / len(own),
                failure_kinds=kinds,
            )
        )
    return summaries


def score_comparison_run(
    model: str, case: str, result: PipelineResult, round_number: int = 1
) -> ComparisonRow:
    report = result.final_report
    sources = {
        "evidence": result.evidence,
        "analyst": result.analyst_report,
        "interpreter": result.interpreter_report,
    }
    score = score_final_report(case, report, sources, DEFAULT_PROHIBITED_PATTERNS)
    profile = MODEL_CATALOG[model]
    input_tokens = sum(record.input_tokens for record in result.usage)
    output_tokens = sum(record.output_tokens for record in result.usage)
    critic = result.critic_review
    return ComparisonRow(
        model=model,
        case=case,
        round=round_number,
        completed=not result.ai_fallback and len(result.usage) >= 2,
        status=report.run_status.value,
        grounding_passed=report.grounding.passed,
        checks_passed=sum(check.passed for check in score.checks),
        checks_total=len(score.checks),
        failed_checks=[f"{check.name}: {check.detail}" for check in score.failures],
        flagged_wording=sum(w.startswith(GROUNDING_WARNING_PREFIXES) for w in report.warnings),
        removed_claims=len(report.grounding.removed_unsupported_claims),
        critic_verdict=str(getattr(critic.verdict, "value", critic.verdict)) if critic else "none",
        critic_issues=len(critic.issues) if critic else 0,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_seconds=round(sum(record.latency_seconds for record in result.usage), 2),
        cost_usd=(
            input_tokens * profile.price_input_per_million
            + output_tokens * profile.price_output_per_million
        )
        / 1_000_000,
        fallback=result.ai_fallback or "",
    )


def load_comparison_runs(folder: Path) -> list[ComparisonRow]:
    rows = []
    for path in sorted(folder.glob("*__*.json")):
        parts = path.stem.split("__")
        model, case = parts[0], parts[1]
        round_number = 1
        if len(parts) == 3 and parts[2].startswith("r") and parts[2][1:].isdigit():
            round_number = int(parts[2][1:])
        elif len(parts) != 2:
            continue
        if model not in MODEL_CATALOG:
            continue
        result = PipelineResult.model_validate_json(path.read_text(encoding="utf-8"))
        rows.append(score_comparison_run(model, case, result, round_number))
    return rows


def comparison_markdown(rows: list[ComparisonRow]) -> str:
    lines = [
        ("| Model | Case | Completed | Status | Grounding | Checks | Flagged wording | "
        "Removed | Critic | Out tokens | Seconds | Cost USD |"),
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.model} | {row.case} r{row.round} | {'yes' if row.completed else 'no'} | {row.status} | "
            f"{'pass' if row.grounding_passed else 'fail'} | {row.checks_passed}/{row.checks_total} | "
            f"{row.flagged_wording} | {row.removed_claims} | {row.critic_verdict} "
            f"({row.critic_issues}) | {row.output_tokens} | {row.latency_seconds:g} | "
            f"{row.cost_usd:.4f} |"
        )
    lines += [
        "",
        ("| Model | Runs | Completed | Rate (95% CI) | All checks pass | Flagged wording | "
        "Cost per run USD | Failures |"),
        "|---|---|---|---|---|---|---|---|",
    ]
    for summary in summarize_models(rows):
        own = [row for row in rows if row.model == summary.model]
        kinds = ", ".join(f"{kind} {count}" for kind, count in summary.failure_kinds.items()) or "-"
        lines.append(
            f"| {summary.model} | {summary.runs} | {summary.completed} | "
            f"{summary.completion_rate:.0%} ({summary.completion_low:.0%}-{summary.completion_high:.0%}) | "
            f"{sum(r.checks_passed == r.checks_total for r in own)} | "
            f"{sum(r.flagged_wording for r in own)} | {summary.cost_per_run_usd:.4f} | {kinds} |"
        )
    failures = [row for row in rows if row.failed_checks or row.fallback]
    if failures:
        lines += ["", "Failures:"]
        for row in failures:
            details = "; ".join(row.failed_checks + ([row.fallback] if row.fallback else []))
            lines.append(f"- {row.model} / {row.case}: {details}")
    return "\n".join(lines) + "\n"
