"""Continuation loop for tool-use turns (ISL-110).

Loops execution when tool results are received, continuing the turn
until the model produces a final message or max iterations is reached.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

from gateway.events.types import FinalMessage, ToolCallIntention, TurnCompleted

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent
    from gateway.tools.permissions import PermissionPolicy


ToolResultCallback = Callable[[str, dict[str, object]], Awaitable[str]]


class TransportLike(Protocol):
    """Protocol for transport objects used by the continuation loop."""

    async def send_turn(self, turn_id: str, content: str) -> None: ...

    def receive_events(self, turn_id: str) -> AsyncIterator[BaseEvent]: ...


@dataclass
class ContinuationResult:
    """Result of a continuation loop execution."""

    content: str | None = None
    tool_calls: list[dict[str, object]] = field(
        default_factory=lambda: list[dict[str, object]]()
    )
    blocked_tools: list[str] = field(default_factory=lambda: list[str]())
    iterations: int = 0
    max_iterations_reached: bool = False


class ContinuationLoop:
    """Loop that continues turn execution when tool results are received."""

    def __init__(
        self,
        *,
        policy: PermissionPolicy,
        max_iterations: int = 10,
    ) -> None:
        self._policy = policy
        self._max_iterations = max_iterations

    async def run(
        self,
        *,
        transport: TransportLike,
        session_id: str,
        turn_id: str,
        tool_result_callback: ToolResultCallback | None = None,
    ) -> ContinuationResult:
        """Run the continuation loop.

        Args:
            transport: Transport for sending/receiving.
            session_id: Current session ID.
            turn_id: Current turn ID.
            tool_result_callback: Optional callback to get tool results.

        Returns:
            ContinuationResult with final content and metadata.
        """
        result = ContinuationResult()
        iteration = 0

        while iteration < self._max_iterations:
            iteration += 1
            result.iterations = iteration

            pending_tool: ToolCallIntention | None = None
            final_content: str | None = None
            turn_done = False

            async for event in transport.receive_events(turn_id):
                if isinstance(event, FinalMessage):
                    final_content = event.content
                elif isinstance(event, ToolCallIntention):
                    pending_tool = event
                elif isinstance(event, TurnCompleted):
                    turn_done = True

            if final_content is not None:
                result.content = final_content
                return result

            if pending_tool is None or not turn_done:
                return result

            # Check tool permissions
            if not self._policy.check_permission(pending_tool.tool_name):
                result.blocked_tools.append(pending_tool.tool_name)
                return result

            # Execute tool callback if available
            if tool_result_callback is not None:
                tool_result = await tool_result_callback(
                    pending_tool.tool_name,
                    pending_tool.tool_input,
                )
                # Send tool result back as next turn content
                await transport.send_turn(turn_id, tool_result)
            else:
                # No callback, cannot continue
                return result

        result.max_iterations_reached = True
        return result
