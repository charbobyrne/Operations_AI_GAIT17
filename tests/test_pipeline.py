import pandas as pd
from pydantic import BaseModel

from app.core.models import AIUsageRecord
from app.core.report_models import (
    CandidateFitConclusion,
    DataQualityConclusion,
    EvidenceReference,
    FinalReportV1,
    GroundingDecision,
    RunStatus,
)
from app.orchestration.pipeline import run_pipeline


class FakeAIClient:
    def __init__(self) -> None:
        self.tasks: list[str] = []
        self.usage_records: list[AIUsageRecord] = []

    def generate(
        self,
        *,
        task: str,
        instructions: str,
        evidence: BaseModel,
        response_type: type[BaseModel],
        critic: bool = False,
    ) -> BaseModel:
        self.tasks.append(task)
        self.usage_records.append(
            AIUsageRecord(task=task, model="fake-model", input_tokens=10, output_tokens=5, total_tokens=15)
        )
        if response_type is FinalReportV1:
            reference = EvidenceReference(
                source="evidence",
                field_path="statistics",
                supports="Supports the test report.",
            )
            return FinalReportV1(
                run_status=RunStatus.NEEDS_MORE_INFORMATION,
                executive_summary="Completed output grounding.",
                data_quality=DataQualityConclusion(
                    usable_for_descriptive_analysis=True,
                    summary="Test data is usable.",
                    evidence=[reference],
                ),
                candidate_fit=CandidateFitConclusion(
                    qualification="No fit conclusion is needed for this test."
                ),
                missing_information=["arrival rate"],
                grounding=GroundingDecision(passed=True, summary="Grounding passed."),
            )
        return response_type(stage="ignored", summary=f"Completed {task}.", blocking=False)


def test_pipeline_returns_three_stages() -> None:
    result = run_pipeline(pd.DataFrame({"duration": [1, 2, 3]}), "duration", "minutes")
    assert result.analyst.stage == "Data analyst"
    assert result.interpreter.stage == "Interpreter"
    assert result.critic.stage == "Output and grounding"
    assert result.final_report.schema_version == "1.0"
    assert "no bottleneck conclusion" in result.interpreter.summary


def test_pipeline_runs_all_ai_stages_and_records_usage() -> None:
    client = FakeAIClient()
    result = run_pipeline(
        pd.DataFrame({"duration": [1, 2, 3]}),
        "duration",
        "minutes",
        ai_client=client,
    )

    assert client.tasks == ["data_analyst", "interpreter", "output_grounding"]
    assert result.ai_enabled is True
    assert [stage.stage for stage in (result.analyst, result.interpreter, result.critic)] == [
        "Data analyst",
        "Interpreter",
        "Output and grounding",
    ]
    assert sum(record.total_tokens for record in result.usage) == 45
    assert result.final_report.schema_version == "1.0"
