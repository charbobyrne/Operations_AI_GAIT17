"""Worst-case reply size for an AI output contract, computed from its JSON schema.

Used by tests and the cost estimate to prove that the largest valid reply fits the per-call
output-token cap. A string without `maxLength` or a list without `maxItems` is rejected, because
it would make the reply size unbounded.
"""

from typing import Any

from pydantic import BaseModel

# Conservative: compact JSON with English text usually averages about 4 characters per token.
WORST_CASE_CHARS_PER_TOKEN = 3.0
NUMBER_CHARACTERS = 24


class UnboundedContractError(ValueError):
    """Raised when a contract allows a reply of unbounded size."""


def _resolve(schema: dict[str, Any], definitions: dict[str, Any]) -> dict[str, Any]:
    reference = schema.get("$ref")
    if reference:
        return definitions[reference.rsplit("/", 1)[-1]]
    return schema


def _size(schema: dict[str, Any], definitions: dict[str, Any], path: str) -> int:
    schema = _resolve(schema, definitions)
    if "const" in schema:
        return len(str(schema["const"])) + 2
    if "enum" in schema:
        return max(len(str(value)) for value in schema["enum"]) + 2
    options = schema.get("anyOf")
    if options:
        return max(_size(option, definitions, path) for option in options)
    kind = schema.get("type")
    if kind == "string":
        if "maxLength" not in schema:
            raise UnboundedContractError(f"String field '{path}' has no maxLength.")
        return schema["maxLength"] + 2
    if kind in {"integer", "number"}:
        return NUMBER_CHARACTERS
    if kind == "boolean":
        return 5
    if kind == "null":
        return 4
    if kind == "array":
        if "maxItems" not in schema:
            raise UnboundedContractError(f"List field '{path}' has no maxItems.")
        item = _size(schema["items"], definitions, f"{path}[]")
        return 2 + schema["maxItems"] * (item + 1)
    if kind == "object":
        properties = schema.get("properties", {})
        return 2 + sum(
            len(name) + 4 + _size(value, definitions, f"{path}.{name}".strip("."))
            for name, value in properties.items()
        )
    raise UnboundedContractError(f"Field '{path}' has an unsupported schema: {schema}.")


def worst_case_characters(contract: type[BaseModel]) -> int:
    schema = contract.model_json_schema()
    return _size(schema, schema.get("$defs", {}), "")


def worst_case_tokens(contract: type[BaseModel]) -> int:
    return round(worst_case_characters(contract) / WORST_CASE_CHARS_PER_TOKEN)


def _limit_lines(schema: dict[str, Any], definitions: dict[str, Any], path: str) -> list[str]:
    schema = _resolve(schema, definitions)
    if "anyOf" in schema:
        return [line for option in schema["anyOf"] for line in _limit_lines(option, definitions, path)]
    kind = schema.get("type")
    if kind == "string" and "maxLength" in schema and "pattern" not in schema and "enum" not in schema:
        return [f"{path} at most {schema['maxLength']} characters"]
    if kind == "array":
        lines = [f"{path} at most {schema['maxItems']} items"] if "maxItems" in schema else []
        return lines + _limit_lines(schema["items"], definitions, f"{path}[]")
    if kind == "object":
        return [
            line
            for name, value in schema.get("properties", {}).items()
            for line in _limit_lines(value, definitions, f"{path}.{name}".strip("."))
        ]
    return []


def describe_limits(contract: type[BaseModel]) -> str:
    """Plain-text field limits for a prompt, generated from the contract so they never drift."""

    schema = contract.model_json_schema()
    lines = _limit_lines(schema, schema.get("$defs", {}), "")
    return (
        "Field limits: " + "; ".join(lines) + ". Write well inside them, in complete sentences: "
        "text that reaches a limit is cut off mid-sentence."
    )


ELLIPSIS = "…"
MIN_KEPT_SHARE = 0.4


def finish_cut_off(text: str, limit: int) -> str:
    """End text that hit its limit at the last complete sentence, or the last word plus an ellipsis."""

    if len(text) < limit:
        return text
    sentence_end = max(text.rfind(mark) for mark in (". ", "! ", "? "))
    if sentence_end >= limit * MIN_KEPT_SHARE:
        return text[: sentence_end + 1]
    cut = text[: limit - len(ELLIPSIS)].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:'\"-(") + ELLIPSIS


def _finish(value: Any, schema: dict[str, Any], definitions: dict[str, Any]) -> tuple[Any, int]:
    schema = _resolve(schema, definitions)
    if "anyOf" in schema:
        options = [_resolve(option, definitions) for option in schema["anyOf"]]
        typed = [option for option in options if option.get("type") != "null"]
        return _finish(value, typed[0], definitions) if typed and value is not None else (value, 0)
    kind = schema.get("type")
    if kind == "string" and isinstance(value, str) and "maxLength" in schema and "pattern" not in schema:
        finished = finish_cut_off(value, schema["maxLength"])
        return finished, int(finished != value)
    if kind == "array" and isinstance(value, list):
        results = [_finish(item, schema["items"], definitions) for item in value]
        return [item for item, _ in results], sum(count for _, count in results)
    if kind == "object" and isinstance(value, dict):
        total = 0
        for name, field_schema in schema.get("properties", {}).items():
            if name in value:
                value[name], count = _finish(value[name], field_schema, definitions)
                total += count
        return value, total
    return value, 0


def finish_cut_off_text(reply: BaseModel) -> tuple[BaseModel, int]:
    """Return the reply with cut-off strings ended cleanly, and how many were shortened."""

    schema = type(reply).model_json_schema()
    data, count = _finish(reply.model_dump(mode="json"), schema, schema.get("$defs", {}))
    return (type(reply).model_validate(data), count) if count else (reply, 0)
