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
