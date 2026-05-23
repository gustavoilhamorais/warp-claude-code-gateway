"""Canonicalize messages for consistent hashing (ISL-96).

Applies deterministic normalizations:
- Lowercase roles
- Strip/collapse whitespace in content
- Sort tool calls by function name
"""

from __future__ import annotations

import re
from typing import cast

from gateway.compat.types import TurnMessage


def canonicalize_messages(
    messages: list[TurnMessage],
) -> list[TurnMessage]:
    """Return a new list of canonicalized copies; originals are untouched."""
    return [_canonicalize_one(m) for m in messages]


def _canonicalize_one(msg: TurnMessage) -> TurnMessage:
    content = msg.content
    if content is not None:
        content = content.strip()
        content = re.sub(r"\s+", " ", content)

    tool_calls = msg.tool_calls
    if tool_calls is not None:
        tool_calls = _sort_tool_calls(tool_calls)

    return TurnMessage(
        role=msg.role.lower(),
        content=content,
        tool_call_id=msg.tool_call_id,
        tool_calls=tool_calls,
    )


def _sort_tool_calls(
    tool_calls: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Sort tool calls by function name if available."""

    def _sort_key(tc: dict[str, object]) -> str:
        fn: object = tc.get("function")
        if isinstance(fn, dict):
            # fn is dict[Unknown, Unknown] after isinstance;
            # cast to known type for strict mode.
            fn_typed: dict[str, object] = cast("dict[str, object]", fn)
            name: object = fn_typed.get("name")
            if isinstance(name, str):
                return name
        return ""

    return sorted(tool_calls, key=_sort_key)
