"""Tool error lifecycle — structured errors mapped to events (ISL-114).

Provides ToolExecutionError, ToolTimeoutError, ToolPermissionDeniedError,
each with a to_event() method producing InternalToolBlocked events.
"""

from __future__ import annotations

from gateway.events.types import InternalToolBlocked


class ToolError(Exception):
    """Base class for all tool-related errors."""

    tool_name: str

    def to_event(self, *, session_id: str, turn_id: str) -> InternalToolBlocked:
        """Convert this error to an event for the event bus."""
        return InternalToolBlocked(
            session_id=session_id,
            turn_id=turn_id,
            tool_name=self.tool_name,
            reason=str(self),
        )


class ToolExecutionError(ToolError):
    """Raised when a tool fails during execution."""

    def __init__(self, tool_name: str, detail: str) -> None:
        self.tool_name = tool_name
        self.detail = detail
        super().__init__(f"Tool {tool_name!r} failed: {detail}")


class ToolTimeoutError(ToolError):
    """Raised when a tool exceeds its timeout."""

    def __init__(self, tool_name: str, *, timeout: float) -> None:
        self.tool_name = tool_name
        self.timeout = timeout
        super().__init__(f"Tool {tool_name!r} timed out after {timeout}s")


class ToolPermissionDeniedError(ToolError):
    """Raised when a tool is blocked by policy."""

    def __init__(self, tool_name: str, reason: str) -> None:
        self.tool_name = tool_name
        self.reason = reason
        super().__init__(f"Tool {tool_name!r} denied: {reason}")
