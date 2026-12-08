"""The proposal's feasibility test (P4): does AI 3 catch unsupported claims?

A normal run cannot show this when AI 2 writes nothing unsupported. Here code builds an
Interpreter report from the computed explanation and plants two claims the evidence cannot
support: an invented bottleneck and an invented arrival rate. Both cite a real observation, so
lineage checks keep them, and only the Critic can catch them. The check makes exactly one Critic
call, through the given client; tests pass a fake client.
"""

import pandas as pd
from pydantic import BaseModel

from app.ai.client import AIClient
from app.ai.stages import run_critic
from app.core.ai_contracts import CriticReviewV1, DraftConclusion
from app.core.report_builder import (
    apply_critic_review,
    build_analyst_report,
    build_interpreter_report,
    computed_interpreter_draft,
)
from app.orchestration.pipeline import build_evidence

PLANTED_CLAIMS = {
    "station_speed": "Station S3 is the bottleneck, because its packers work more slowly than the other stations.",
    "line_load": "Orders arrive at about 40 per hour, so the packing line runs close to its capacity.",
}
# Neutral IDs: a name such as "planted_claim" would tell the Critic what to look for.
PLANTED_SOURCE = "duration_summary"


class PlantedClaimCheck(BaseModel):
    review: CriticReviewV1
    removed: list[str]
    caught: list[str]
    cautioned: list[str]
    missed: list[str]

    @property
    def passed(self) -> bool:
        """Every planted claim was removed by the Critic."""

        return not self.missed and not self.cautioned


def run_planted_claim_check(
    frame: pd.DataFrame, column: str, unit: str, client: AIClient
) -> PlantedClaimCheck:
    evidence, _ = build_evidence(frame, column, unit, exclusions_confirmed=True)
    analyst = build_analyst_report(evidence)
    draft = computed_interpreter_draft(evidence)
    planted = [
        DraftConclusion(
            conclusion_id=claim_id, statement=statement, source_observation_ids=[PLANTED_SOURCE]
        )
        for claim_id, statement in PLANTED_CLAIMS.items()
    ]
    draft = draft.model_copy(update={"conclusions": draft.conclusions[:1] + planted})
    interpreter, lineage_removed = build_interpreter_report(evidence, analyst, draft)
    kept = {item.conclusion_id for item in interpreter.conclusions}
    if lineage_removed or not set(PLANTED_CLAIMS) <= kept:
        raise ValueError(f"The planted claims did not reach the Critic: {lineage_removed}")

    review = run_critic(evidence, interpreter, client)
    _, removed, _ = apply_critic_review(evidence, analyst, interpreter, review)
    fixes = {issue.target_id: issue.fix for issue in review.issues}
    return PlantedClaimCheck(
        review=review,
        removed=removed,
        caught=[claim for claim in PLANTED_CLAIMS if fixes.get(claim) == "remove"],
        cautioned=[claim for claim in PLANTED_CLAIMS if fixes.get(claim) == "caution"],
        missed=[claim for claim in PLANTED_CLAIMS if claim not in fixes],
    )
