"""Tool presentation renderer (ISL-111).

Renders tool calls and results for inclusion in chat completion responses.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.tools.inbound import ToolResult
    from gateway.tools.intent import ToolIntent


def render_tool_call(intent: ToolIntent) -> dict[str, object]:
    """Render a single tool call for inclusion in a response message.

    Args:
        intent: The tool intent to render.

    Returns:
        Dict in OpenAI tool_call format.
    """
    return {
        "id": intent.tool_call_id,
        "type": "function",
        "function": {
            "name": intent.tool_name,
            "arguments": json.dumps(intent.arguments),
        },
    }


def render_tool_result(result: ToolResult) -> dict[str, object]:
    """Render a tool result for inclusion in a message list.

    Args:
        result: The tool result to render.

    Returns:
        Dict in OpenAI tool result message format.
    """
    return {
        "role": "tool",
        "tool_call_id": result.tool_call_id,
        "content": result.content,
    }


def render_tool_calls_message(
    intents: list[ToolIntent],
    *,
    content: str | None,
) -> dict[str, object]:
    """Render an assistant message containing tool calls.

    Args:
        intents: List of tool intents to include.
        content: Optional text content alongside tool calls.

    Returns:
        Dict in OpenAI assistant message format with tool_calls.
    """
    msg: dict[str, object] = {"role": "assistant"}

    if content is not None:
        msg["content"] = content

    msg["tool_calls"] = [render_tool_call(i) for i in intents]
    return msg


def render_blocked_tool_message(
    *,
    tool_name: str,
    tool_call_id: str,
    reason: str,
) -> dict[str, object]:
    """Render a message indicating a tool was blocked.

    Args:
        tool_name: Name of the blocked tool.
        tool_call_id: ID of the tool call that was blocked.
        reason: Reason the tool was blocked.

    Returns:
        Dict in tool result format with block explanation.
    """
    return {
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": f"Tool '{tool_name}' was blocked: {reason}",
    }


def render_tool_error_message(
    *,
    tool_name: str,
    tool_call_id: str,
    error: str,
) -> dict[str, object]:
    """Render a message indicating a tool execution error.

    Args:
        tool_name: Name of the tool that errored.
        tool_call_id: ID of the tool call that errored.
        error: Error description.

    Returns:
        Dict in tool result format with error explanation.
    """
    return {
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": f"Error executing tool '{tool_name}': {error}",
    }
