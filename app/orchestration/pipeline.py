import pandas as pd

from app.ai.client import AIClient
from app.ai.stages import build_legacy_critic, run_ai_stages, run_placeholder_stages
from app.analysis.distributions import build_distribution_analysis
from app.analysis.statistics import analyze_duration_column
from app.core.models import PipelineResult


def run_pipeline(
    frame: pd.DataFrame,
    column: str,
    unit: str,
    ai_client: AIClient | None = None,
) -> PipelineResult:
    evidence = analyze_duration_column(frame, column, unit)
    evidence, visualizations = build_distribution_analysis(frame, column, evidence)
    if ai_client is None:
        analyst, interpreter, final_report = run_placeholder_stages(evidence)
        usage = []
    else:
        analyst, interpreter, final_report = run_ai_stages(evidence, ai_client)
        usage = ai_client.usage_records
    critic = build_legacy_critic(final_report)
    return PipelineResult(
        evidence=evidence,
        visualizations=visualizations,
        analyst=analyst,
        interpreter=interpreter,
        critic=critic,
        final_report=final_report,
        ai_enabled=ai_client is not None,
        usage=usage,
    )
