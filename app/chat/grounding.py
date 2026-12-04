from typing import Any

from app.chat.models import ChatAnswer, ChatGroundingContext
from app.core.evidence_paths import EvidencePathError
from app.core.evidence_paths import resolve_field_path as resolve_core_field_path


class ChatGroundingError(ValueError):
    """Raised when a local-model answer cannot be traced to supplied context."""


def resolve_field_path(value: Any, field_path: str) -> Any:
    try:
        return resolve_core_field_path(value, field_path)
    except EvidencePathError as error:
        raise ChatGroundingError(f"Citation path does not exist: {field_path} ({error})") from error


def validate_chat_answer(answer: ChatAnswer, context: ChatGroundingContext) -> None:
    sources = {
        "evidence": context.evidence,
        "analyst": context.analyst,
        "interpreter": context.interpreter,
        "final_report": context.final_report,
    }
    for citation in answer.citations:
        resolve_field_path(sources[citation.source], citation.field_path)
