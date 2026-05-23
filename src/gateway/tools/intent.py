"""Tool intent schema, parser, and validator (ISL-115).

Provides ToolIntent dataclass, parsing of tool calls from CC output,
and validation against tool schemas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class ToolIntent:
    """Represents a parsed tool call intention."""

    tool_call_id: str
    tool_name: str
    arguments: dict[str, object] = field(
        default_factory=lambda: dict[str, object]()
    )


def parse_tool_calls(raw_output: str) -> list[ToolIntent]:
    """Parse tool calls from Claude Code JSON output.

    Args:
        raw_output: Raw JSON string potentially containing tool_calls.

    Returns:
        List of parsed ToolIntent objects. Empty if no tool calls found.
    """
    try:
        data = json.loads(raw_output)
    except (json.JSONDecodeError, TypeError):
        return []

    if not isinstance(data, dict):
        return []

    typed_data: dict[str, object] = data  # type: ignore[assignment]
    raw_calls_val: object = typed_data.get("tool_calls")
    if not isinstance(raw_calls_val, list):
        return []

    results: list[ToolIntent] = []
    raw_list: list[object] = raw_calls_val  # type: ignore[assignment]
    for tc_raw in raw_list:
        if not isinstance(tc_raw, dict):
            continue
        tc_typed: dict[str, object] = tc_raw  # type: ignore[assignment]
        intent = parse_tool_call_from_dict(tc_typed)
        results.append(intent)

    return results


def parse_tool_call_from_dict(tc: dict[str, object]) -> ToolIntent:
    """Parse a single tool call dict into a ToolIntent.

    Args:
        tc: A dict in OpenAI tool_call format with id, type, function fields.

    Returns:
        A ToolIntent instance.
    """
    call_id = str(tc.get("id", ""))
    raw_func = tc.get("function")
    func = dict[str, object](raw_func) if isinstance(raw_func, dict) else {}  # type: ignore[arg-type]
    name = str(func.get("name", ""))
    raw_args = func.get("arguments", "{}")

    if isinstance(raw_args, str):
        try:
            arguments: dict[str, object] = json.loads(raw_args)
        except (json.JSONDecodeError, TypeError):
            arguments = {}
    elif isinstance(raw_args, dict):
        arguments = dict[str, object](raw_args)  # type: ignore[arg-type]
    else:
        arguments = {}

    return ToolIntent(
        tool_call_id=call_id,
        tool_name=name,
        arguments=arguments,
    )


def validate_intent(
    intent: ToolIntent,
    schema: dict[str, object] | None,
) -> bool:
    """Validate a tool intent against a tool schema.

    Performs lightweight validation:
    - Name must match schema name (if schema provided)
    - Required parameters must be present

    Args:
        intent: The tool intent to validate.
        schema: Tool schema dict or None (no constraints).

    Returns:
        True if the intent is valid, False otherwise.
    """
    if schema is None:
        return True

    # Check name match
    schema_name = schema.get("name")
    if schema_name is not None and str(schema_name) != intent.tool_name:
        return False

    # Check required parameters
    params: object = schema.get("parameters")
    if isinstance(params, dict):
        params_typed: dict[str, object] = params  # type: ignore[assignment]
        req_raw: object = params_typed.get("required")
        if isinstance(req_raw, list):
            req_list: list[object] = req_raw  # type: ignore[assignment]
            for req_field_obj in req_list:
                if str(req_field_obj) not in intent.arguments:
                    return False

    return True
