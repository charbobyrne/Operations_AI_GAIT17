from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.models import EvidencePackage
from app.core.report_models import FinalReportV1
from app.core.stage_models import AnalystReportV1, InterpreterReportV1


class ChatModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChatMessage(ChatModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4_000)


class ChatCitation(ChatModel):
    source: Literal["evidence", "analyst", "interpreter", "final_report"]
    field_path: str = Field(min_length=1, max_length=180)
    explanation: str = Field(min_length=1, max_length=300)


class ChatAnswer(ChatModel):
    answer: str = Field(min_length=1, max_length=4_000)
    citations: list[ChatCitation] = Field(min_length=1, max_length=10)
    limitations: list[str] = Field(default_factory=list, max_length=10)


class ChatGroundingContext(ChatModel):
    evidence: EvidencePackage
    analyst: AnalystReportV1
    interpreter: InterpreterReportV1
    final_report: FinalReportV1
    conversation: list[ChatMessage] = Field(default_factory=list, max_length=20)
    question: str = Field(min_length=1, max_length=2_000)
