import re
from typing import Any

from pydantic import BaseModel

PATH_PART = re.compile(r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:\[(?P<index>\d+)\])?")


class EvidencePathError(ValueError):
    """Raised when a field path does not resolve against the supplied typed object."""


def resolve_field_path(value: Any, field_path: str) -> Any:
    """Deterministically resolve a dotted path such as ``distribution_fits[0].label``."""

    current = value.model_dump() if isinstance(value, BaseModel) else value
    for raw_part in field_path.split("."):
        match = PATH_PART.fullmatch(raw_part)
        if match is None:
            raise EvidencePathError(f"Invalid field path syntax: {field_path}")
        name = match.group("name")
        if not isinstance(current, dict) or name not in current:
            raise EvidencePathError(f"Field path does not exist: {field_path}")
        current = current[name]
        index = match.group("index")
        if index is not None:
            position = int(index)
            if not isinstance(current, list) or position >= len(current):
                raise EvidencePathError(f"Field path index does not exist: {field_path}")
            current = current[position]
    return current
