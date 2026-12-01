import re
from typing import Any

from pydantic import BaseModel

from app.chat.models import ChatAnswer, ChatGroundingContext

PATH_PART = re.compile(r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:\[(?P<index>\d+)\])?")


class ChatGroundingError(ValueError):
    """Raised when a local-model answer cannot be traced to supplied context."""


def resolve_field_path(value: Any, field_path: str) -> Any:
    current = value.model_dump() if isinstance(value, BaseModel) else value
    for raw_part in field_path.split("."):
        match = PATH_PART.fullmatch(raw_part)
        if match is None:
            raise ChatGroundingError(f"Invalid citation path syntax: {field_path}")
        name = match.group("name")
        if not isinstance(current, dict) or name not in current:
            raise ChatGroundingError(f"Citation path does not exist: {field_path}")
        current = current[name]
        index = match.group("index")
        if index is not None:
            position = int(index)
            if not isinstance(current, list) or position >= len(current):
                raise ChatGroundingError(f"Citation index does not exist: {field_path}")
            current = current[position]
    return current


def validate_chat_answer(answer: ChatAnswer, context: ChatGroundingContext) -> None:
    sources = {
        "evidence": context.evidence,
        "analyst": context.analyst,
        "interpreter": context.interpreter,
        "final_report": context.final_report,
    }
    for citation in answer.citations:
        resolve_field_path(sources[citation.source], citation.field_path)
