"""The largest valid AI reply must fit the per-call output cap; no model is called."""

import pytest
from pydantic import BaseModel, Field

from app.ai.output_budget import UnboundedContractError, worst_case_tokens
from app.core.ai_contracts import ColumnReviewV1, CriticReviewV1, InterpreterDraftV1
from app.core.config import Settings
from app.core.report_models import FinalReportV1


@pytest.mark.parametrize("contract", [ColumnReviewV1, InterpreterDraftV1, CriticReviewV1])
def test_every_ai_contract_fits_the_output_cap(contract: type[BaseModel]) -> None:
    cap = Settings(_env_file=None).openai_max_output_tokens

    assert worst_case_tokens(contract) <= cap


def test_the_former_final_report_contract_was_unbounded() -> None:
    with pytest.raises(UnboundedContractError):
        worst_case_tokens(FinalReportV1)


def test_unbounded_string_or_list_is_rejected() -> None:
    class LooseText(BaseModel):
        text: str

    class LooseList(BaseModel):
        items: list[str] = Field(default_factory=list)

    with pytest.raises(UnboundedContractError, match="text"):
        worst_case_tokens(LooseText)
    with pytest.raises(UnboundedContractError, match="items"):
        worst_case_tokens(LooseList)


# Real replies from the 2026-12-07 live run, cut off by the API at the 140-character limit.
CUT_OFF_ACTIONS = [
    (
        "Use the lognormal distribution with the given parameters as the input for simulating "
        "handle times, while considering that this is only the '"
    ),
    (
        "Incorporate the provided offered utilization of 72.5% into capacity planning and "
        "simulation inputs, noting it is derived from user-supplied,"
    ),
]


def test_prompt_limits_are_generated_from_the_contract() -> None:
    from app.ai.output_budget import describe_limits

    text = describe_limits(InterpreterDraftV1)

    assert "next_actions[].action at most 140 characters" in text
    assert "summary at most 400 characters" in text
    assert "source_observation_ids at most 2 items" in text


@pytest.mark.parametrize("text", CUT_OFF_ACTIONS)
def test_cut_off_text_ends_on_a_whole_word(text: str) -> None:
    from app.ai.output_budget import ELLIPSIS, finish_cut_off

    assert len(text) == 140
    finished = finish_cut_off(text, 140)

    assert finished.endswith(ELLIPSIS)
    assert len(finished) <= 140
    assert not finished.rstrip(ELLIPSIS).endswith((",", "'", " "))


def test_cut_off_text_prefers_the_last_complete_sentence() -> None:
    from app.ai.output_budget import finish_cut_off

    text = ("The mean is computed from valid rows. " * 4)[:140]

    assert finish_cut_off(text, 140).endswith("valid rows.")
    assert finish_cut_off("Short and complete.", 140) == "Short and complete."
