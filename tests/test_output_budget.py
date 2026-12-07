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
