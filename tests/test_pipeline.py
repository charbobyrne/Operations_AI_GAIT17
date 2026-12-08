"""Pipeline orchestration with a fake AI client; no model is called and no credits are spent."""

import pandas as pd
import pytest
from pydantic import BaseModel

from app.ai.client import AIOutputError
from app.core.ai_contracts import (
    CriticIssue,
    CriticReviewV1,
    DraftAction,
    DraftConclusion,
    InterpreterDraftV1,
)
from app.core.models import AIUsageRecord, OperationalInputs
from app.core.report_builder import INPUTS_CAVEAT, computed_summary, repeats_caveat
from app.core.report_models import RecommendationPriority, RunStatus
from app.orchestration.pipeline import run_pipeline

FRAME = pd.DataFrame({"duration": [1.0, 2.0, 2.5, 3.0, 4.0, 5.5, 6.0, 8.0, 9.5, 12.0] * 4})

DRAFT = InterpreterDraftV1(
    summary="Durations are summarized; arrival and resource data are still needed.",
    conclusions=[
        DraftConclusion(
            conclusion_id="inputs_needed",
            statement="Capacity cannot be judged from durations alone.",
            source_observation_ids=["simulation_readiness"],
        ),
        DraftConclusion(
            conclusion_id="typical_duration",
            statement="The mean duration is the computed statistic.",
            source_observation_ids=["duration_summary"],
        ),
    ],
    next_actions=[
        DraftAction(
            action_id="collect_inputs",
            priority=RecommendationPriority.HIGH,
            action="Collect arrival rate and resource count.",
            rationale="They are required for simulation.",
            source_conclusion_ids=["inputs_needed"],
        )
    ],
    assumptions=["Durations are recorded in minutes."],
)


class FakeAIClient:
    def __init__(
        self,
        draft: InterpreterDraftV1 = DRAFT,
        review: CriticReviewV1 | None = None,
        fail_task: str | None = None,
    ) -> None:
        self.draft = draft
        self.review = review or CriticReviewV1(verdict="pass")
        self.fail_task = fail_task
        self.tasks: list[str] = []
        self.usage_records: list[AIUsageRecord] = []

    def generate(self, *, task: str, response_type: type[BaseModel], **_) -> BaseModel:
        self.tasks.append(task)
        self.usage_records.append(
            AIUsageRecord(task=task, model="fake-model", input_tokens=10, output_tokens=5, total_tokens=15)
        )
        if task == self.fail_task:
            raise AIOutputError(f"The {task} stage reached the output limit.")
        if response_type is InterpreterDraftV1:
            return self.draft
        if response_type is CriticReviewV1:
            return self.review
        raise AssertionError(f"Unexpected response type for {task}: {response_type}")


def test_offline_pipeline_builds_every_report() -> None:
    result = run_pipeline(FRAME, "duration", "minutes")

    assert result.analyst.stage == "Data analyst"
    assert result.interpreter.stage == "Interpreter"
    assert result.final_report.schema_version == "1.0"
    assert result.final_report.run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert "no bottleneck" in result.final_report.executive_summary.lower()
    assert result.usage == [] and result.critic_review is None


def test_live_pipeline_makes_two_calls_and_uses_ai_text() -> None:
    client = FakeAIClient()

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=client)

    assert client.tasks == ["interpreter", "critic"]
    assert len(result.usage) == 2
    assert result.ai_completed
    assert result.final_report.executive_summary == DRAFT.summary
    assert [f.finding_id for f in result.final_report.key_findings] == [
        "inputs_needed",
        "typical_duration",
    ]
    assert result.final_report.grounding.passed


def test_status_is_decided_by_code_not_by_ai_text() -> None:
    draft = DRAFT.model_copy(update={"summary": "Ready for simulation input."})

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(draft=draft))

    assert result.final_report.run_status == RunStatus.NEEDS_MORE_INFORMATION
    assert result.final_report.missing_information == ["arrival rate", "number of resources"]


def test_critic_removal_drops_claim_and_actions_that_depend_on_it() -> None:
    review = CriticReviewV1(
        verdict="revise",
        issues=[CriticIssue(target_id="inputs_needed", problem="Unsupported.", fix="remove")],
    )

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(review=review))

    report = result.final_report
    assert [f.finding_id for f in report.key_findings] == ["typical_duration"]
    assert report.recommendations == []
    claims = report.grounding.removed_unsupported_claims
    assert any("Critic removed 'inputs_needed'" in claim for claim in claims)
    assert any("collect_inputs" in claim for claim in claims)


def test_critic_caution_and_summary_removal() -> None:
    review = CriticReviewV1(
        verdict="revise",
        issues=[
            CriticIssue(target_id="summary", problem="Overstates the data.", fix="remove"),
            CriticIssue(target_id="typical_duration", problem="Needs the unit.", fix="caution"),
        ],
        cautions=["Arrival data are not measured."],
    )

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(review=review))

    report = result.final_report
    assert report.executive_summary == computed_summary(result.evidence)
    assert any("Needs the unit" in warning for warning in report.warnings)
    assert any("Arrival data are not measured" in warning for warning in report.warnings)


def test_critic_block_withholds_ai_text() -> None:
    review = CriticReviewV1(
        verdict="block",
        issues=[CriticIssue(target_id="summary", problem="Invents a bottleneck.", fix="remove")],
    )

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(review=review))

    assert result.final_report.executive_summary == computed_summary(result.evidence)
    assert result.ai_fallback and not result.ai_completed
    assert any("unsafe" in warning for warning in result.final_report.warnings)


@pytest.mark.parametrize("failing", ["interpreter", "critic"])
def test_failed_stage_shows_computed_report_and_keeps_usage(failing: str) -> None:
    client = FakeAIClient(fail_task=failing)

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=client)

    assert result.final_report.executive_summary == computed_summary(result.evidence)
    assert "output limit" in result.ai_fallback
    assert len(result.usage) == len(client.tasks)
    assert any("withheld" in warning for warning in result.final_report.warnings)


def test_citation_of_unknown_observation_is_removed_not_fatal() -> None:
    draft = DRAFT.model_copy(
        update={
            "conclusions": [
                DraftConclusion(
                    conclusion_id="invented",
                    statement="The second agent is the bottleneck.",
                    source_observation_ids=["agent_bottleneck"],
                ),
                DRAFT.conclusions[1],
            ],
            "next_actions": [],
        }
    )

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(draft=draft))

    assert [f.finding_id for f in result.final_report.key_findings] == ["typical_duration"]
    assert any("agent_bottleneck" in claim for claim in result.final_report.grounding.removed_unsupported_claims)
    assert result.ai_completed


def test_text_cut_off_at_its_limit_is_ended_cleanly_and_reported() -> None:
    cut = (
        "Use the lognormal distribution with the given parameters as the input for simulating "
        "handle times, while considering that this is only the '"
    )
    action = DRAFT.next_actions[0].model_copy(update={"action": cut})
    draft = DRAFT.model_copy(update={"next_actions": [action]})

    result = run_pipeline(FRAME, "duration", "minutes", ai_client=FakeAIClient(draft=draft))

    recommendation = result.final_report.recommendations[0].action
    assert recommendation.endswith("…") and "only the '" not in recommendation
    assert any("reached their length limit" in w for w in result.final_report.warnings)


INPUTS = OperationalInputs(arrival_rate_per_hour=60, resource_count=5)

# Real cautions from the 2026-12-07 live run; both restate caveats the report already shows.
REPEATED_CAUTIONS = [
    (
        "The leading tested candidate distribution is selected by AIC but is not confirmed as "
        "the true process distribution."
    ),
    (
        "Offered utilization is calculated using user-supplied arrival rate and resource count, "
        "not measured data."
    ),
]


def test_critic_cautions_that_repeat_report_caveats_are_dropped() -> None:
    review = CriticReviewV1(verdict="pass", cautions=REPEATED_CAUTIONS)

    result = run_pipeline(
        FRAME, "duration", "minutes", ai_client=FakeAIClient(review=review), inputs=INPUTS
    )

    warnings = result.final_report.warnings
    assert not any(warning.startswith("Critic caution") for warning in warnings)
    assert warnings.count(INPUTS_CAVEAT) == 1
    assert result.critic_review.cautions == REPEATED_CAUTIONS


def test_new_critic_caution_is_kept_alongside_the_inputs_caveat() -> None:
    review = CriticReviewV1(
        verdict="pass", cautions=["Handle times may differ by shift; the sample covers one week."]
    )

    result = run_pipeline(
        FRAME, "duration", "minutes", ai_client=FakeAIClient(review=review), inputs=INPUTS
    )

    assert "Critic caution: Handle times may differ by shift" in " ".join(result.final_report.warnings)
    assert INPUTS_CAVEAT in result.final_report.warnings


def test_short_cautions_are_never_treated_as_repeats() -> None:
    assert not repeats_caveat("Critic caution: not measured.", [INPUTS_CAVEAT])


def test_caution_that_merges_two_caveats_is_a_repeat() -> None:
    from app.core.report_builder import EXAMPLE_INPUTS_CAVEAT, OVERLOAD_CAVEAT

    caution = (
        "Critic caution: Operational inputs for arrival rate and resources are example values "
        "and not measured data, so utilization and overload indications depend on these."
    )

    assert repeats_caveat(caution, [EXAMPLE_INPUTS_CAVEAT, OVERLOAD_CAVEAT])
    assert not repeats_caveat(
        "Critic caution: The mean is sensitive to two long outliers above 40 minutes.",
        [EXAMPLE_INPUTS_CAVEAT, OVERLOAD_CAVEAT],
    )


def test_prompts_describe_inputs_by_their_recorded_source() -> None:
    from app.ai.stages import COMMON_RULES, CRITIC_INSTRUCTIONS

    assert "supplied by the user" not in COMMON_RULES
    assert "arrival_rate_source" in COMMON_RULES and "resource_count_source" in COMMON_RULES
    assert "never subtract or add" in COMMON_RULES
    assert "Never use a caution to praise" in CRITIC_INSTRUCTIONS


def test_live_clinic_cautions_are_repeats_but_new_points_are_kept() -> None:
    from app.analysis.operations import UNIT_DOUBT_FACT
    from app.core.report_builder import DERIVED_INPUTS_CAVEAT

    shown = [
        DERIVED_INPUTS_CAVEAT,
        UNIT_DOUBT_FACT,
        ("confirmation of the duration unit and inputs (a mean of 11.4 days is implausibly long "
        "for durations recorded in seconds; offered utilization of 77,347.6% is implausibly high)"),
    ]

    # Both cautions came from the live clinic rerun on 2026-12-07.
    assert repeats_caveat(
        "Critic caution: The arrival rate and resource count are derived, not directly measured, "
        "and may not reflect true operational capacity.",
        shown,
    )
    assert repeats_caveat(
        "Critic caution: The offered utilization is very high, but its interpretation is "
        "uncertain due to unconfirmed duration units.",
        shown,
    )
    for new_point in [
        "Seven visits exceed 2,000,000 ms and may be data entry errors.",
        "Handle times may differ by shift; the sample covers one week.",
    ]:
        assert not repeats_caveat(f"Critic caution: {new_point}", shown)


# Example caveats a semicolon-export report shows with Quick fill inputs at 207% utilization.
SEMICOLON_SHOWN = [
    ("Offered utilization uses example values for the arrival rate and resource count (Quick "
    "fill), not figures for this process."),
    ("Demand exceeds the supplied resources: offered utilization is at or above 100%, so arrivals "
    "outpace service and a simulated queue would keep growing."),
    ("Weibull is the leading tested candidate (weak support), not proof of the process "
    "distribution. Weibull ranks first, but Gamma is within 4 AIC and remains plausible."),
    ("an arrival rate and a resource count for this process (the current values are Quick fill "
    "examples)"),
]


@pytest.mark.parametrize(
    "caution",
    [
        # Rephrased repeats from the live runs on 2026-12-07.
        ("Offered utilization is based on example inputs and may not reflect actual capacity "
        "constraints."),
        ("The leading tested candidate distribution is selected from fitted models but is not "
        "confirmed as the true distribution."),
        "Leading distribution candidate is moderate support only, not a confirmed fit.",
        "Arrival rate and resource count are example values; demand exceeds resources at 207%.",
    ],
)
def test_rephrased_cautions_on_covered_topics_are_repeats(caution: str) -> None:
    assert repeats_caveat(f"Critic caution: {caution}", SEMICOLON_SHOWN)


@pytest.mark.parametrize(
    "caution",
    [
        "Handle times may differ by shift; the sample covers one week.",
        "The mean is sensitive to two long outliers above 40 minutes.",
        "The arrival rate assumes steady demand; peaks may differ by hour.",
        # One covered topic plus one new point is kept, so the new point is not lost.
        "Inputs are example values; the mean is sensitive to two long outliers.",
    ],
)
def test_cautions_with_a_new_point_are_kept(caution: str) -> None:
    assert not repeats_caveat(f"Critic caution: {caution}", SEMICOLON_SHOWN)


def test_cautions_aimed_at_a_claim_are_only_dropped_by_shared_words() -> None:
    caution = "Offered utilization is based on example inputs and may not reflect actual capacity."

    assert repeats_caveat(f"Critic caution: {caution}", SEMICOLON_SHOWN)
    assert not repeats_caveat(f"Critic caution on 'c3': {caution}", SEMICOLON_SHOWN)


def openai_client_with_fake_sdk():
    """A real OpenAIClient, with its limits, over a fake SDK that answers by schema name."""

    from types import SimpleNamespace

    from app.ai.client import OpenAIClient
    from app.core.ai_contracts import ColumnReviewV1
    from app.core.config import Settings

    replies = {
        "ColumnReviewV1": ColumnReviewV1(duration_column="duration", duration_unit="minutes"),
        "InterpreterDraftV1": DRAFT,
        "CriticReviewV1": CriticReviewV1(verdict="pass"),
    }
    calls: list[str] = []

    def create(**kwargs):
        name = kwargs["text"]["format"]["name"]
        calls.append(name)
        return SimpleNamespace(
            status="completed",
            incomplete_details=None,
            output_text=replies[name].model_dump_json(),
            output=[],
            usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15),
        )

    client = OpenAIClient.__new__(OpenAIClient)
    client.settings = Settings(openai_api_key="test-key")
    client.profile = None
    client.client = SimpleNamespace(responses=SimpleNamespace(create=create))
    client.usage_records = []
    client.call_count = 0
    return client, calls


def test_column_review_and_run_share_one_limit_of_three_calls() -> None:
    from app.orchestration.pipeline import review_columns

    client, calls = openai_client_with_fake_sdk()
    review, dropped = review_columns(FRAME, client)
    result = run_pipeline(FRAME, "duration", "minutes", ai_client=client, column_review=review)

    assert calls == ["ColumnReviewV1", "InterpreterDraftV1", "CriticReviewV1"]
    assert dropped == [] and result.ai_completed
    assert [record.task for record in result.usage] == ["data_analyst", "interpreter", "critic"]
    assert result.column_review == review
    note = "AI 1 suggested the duration column 'duration' in minutes; the user reviewed and kept it."
    assert result.evidence.column_review_note == note
    assert note in result.evidence.known_facts
    assert note in result.final_report.data_quality.summary
    # The limit covers the whole run: a fourth call on the same client is refused before the SDK.
    with pytest.raises(RuntimeError, match="call budget exhausted"):
        review_columns(FRAME, client)
    assert len(calls) == 3


@pytest.mark.parametrize(
    ("suggested", "unit", "expected"),
    [
        (
            ("duration", "seconds"),
            "minutes",
            ("AI 1 suggested the duration column 'duration' in seconds; the user reviewed it and "
            "chose 'duration' in minutes."),
        ),
        (
            (None, "unknown"),
            "minutes",
            "AI 1 suggested no duration column; the user reviewed it and chose 'duration' in minutes.",
        ),
    ],
)
def test_column_review_note_records_the_users_change(suggested, unit, expected) -> None:
    from app.core.ai_contracts import ColumnReviewV1
    from app.orchestration.pipeline import describe_column_review

    review = ColumnReviewV1(duration_column=suggested[0], duration_unit=suggested[1])

    assert describe_column_review(review, "duration", unit) == expected


def test_run_usage_history_leaves_out_the_column_review(tmp_path) -> None:
    from app.ai.cost import load_usage_history
    from app.core.config import Settings
    from app.orchestration.pipeline import estimate_pipeline_cost, record_pipeline_usage

    settings = Settings(openai_api_key="test-key")
    history = tmp_path / "usage_history.jsonl"
    estimate = estimate_pipeline_cost(FRAME, "duration", "minutes", settings, history)
    usage = [
        AIUsageRecord(task=task, model="fake-model", input_tokens=10, output_tokens=5, total_tokens=15)
        for task in ("data_analyst", "interpreter", "critic")
    ]

    record_pipeline_usage(estimate, usage, settings, history, completed=True)

    entry = load_usage_history(history)[0]
    assert entry.stage_tasks == ["interpreter", "critic"] and entry.completed
