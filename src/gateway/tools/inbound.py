"""Inbound result routing and injection (ISL-118).

Routes tool results from OpenAI format back to internal representation
and provides injection payloads for transport.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from gateway.events.types import ToolResultReceived


@dataclass
class ToolResult:
    """Parsed tool result from an OpenAI-format tool message."""

    tool_call_id: str
    content: str
    tool_name: str = ""
    is_error: bool = False

    def to_injection_payload(self) -> dict[str, object]:
        """Convert to a payload suitable for transport injection.

        Returns:
            Dict with role, tool_call_id, and content.
        """
        return {
            "role": "tool",
            "tool_call_id": self.tool_call_id,
            "content": self.content,
        }

    def to_event(self, *, session_id: str, turn_id: str) -> ToolResultReceived:
        """Convert to a ToolResultReceived event.

        Args:
            session_id: Session ID for the event.
            turn_id: Turn ID for the event.

        Returns:
            A ToolResultReceived event.
        """
        return ToolResultReceived(
            session_id=session_id,
            turn_id=turn_id,
            tool_name=self.tool_name,
            result=self.content,
        )


def parse_tool_result(msg: dict[str, object]) -> ToolResult | None:
    """Parse a single message dict as a tool result.

    Args:
        msg: Message dict in OpenAI format.

    Returns:
        A ToolResult if the message is a tool result, None otherwise.
    """
    role = msg.get("role")
    if role != "tool":
        return None

    tool_call_id = str(msg.get("tool_call_id", ""))
    content = str(msg.get("content", ""))
    is_error = content.startswith("Error:")

    return ToolResult(
        tool_call_id=tool_call_id,
        content=content,
        is_error=is_error,
    )


def extract_tool_results(
    messages: list[dict[str, object]],
) -> list[ToolResult]:
    """Extract all tool results from a message list.

    Args:
        messages: List of message dicts in OpenAI format.

    Returns:
        List of parsed ToolResult objects.
    """
    results: list[ToolResult] = []
    for msg in messages:
        result = parse_tool_result(msg)
        if result is not None:
            results.append(result)
    return results


def build_injection_content(results: list[ToolResult]) -> str:
    """Build a JSON string for injection into transport.

    Args:
        results: List of tool results to inject.

    Returns:
        JSON string of injection payloads.
    """
    payloads = [r.to_injection_payload() for r in results]
    return json.dumps(payloads)
