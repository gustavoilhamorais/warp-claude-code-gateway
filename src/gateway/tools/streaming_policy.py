"""Streaming tool-call emission policy (ISL-116).

Controls when tool call chunks are emitted during streaming,
preventing duplicate emissions for the same tool call.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from gateway.tools.outbound import intent_to_sse_chunk

if TYPE_CHECKING:
    from gateway.tools.intent import ToolIntent


class StreamingToolPolicy:
    """Policy for when to emit tool call chunks during streaming."""

    def __init__(self) -> None:
        self._emitted: set[str] = set()

    def should_emit(self, intent: ToolIntent) -> bool:
        """Check if a tool call chunk should be emitted.

        Args:
            intent: The tool intent to check.

        Returns:
            True if the chunk has not been emitted yet.
        """
        return intent.tool_call_id not in self._emitted

    def mark_emitted(self, intent: ToolIntent) -> None:
        """Mark a tool call as emitted.

        Args:
            intent: The tool intent to mark as emitted.
        """
        self._emitted.add(intent.tool_call_id)

    def gate_and_emit(
        self,
        intent: ToolIntent,
        *,
        model: str,
        index: int,
    ) -> dict[str, object] | None:
        """Gate and emit a tool call chunk if not already emitted.

        Args:
            intent: The tool intent to emit.
            model: Model name for the chunk.
            index: Tool call index.

        Returns:
            SSE chunk dict if emitted, None if already emitted.
        """
        if not self.should_emit(intent):
            return None
        self.mark_emitted(intent)
        return intent_to_sse_chunk(intent, model=model, index=index)

    @property
    def emitted_count(self) -> int:
        """Number of tool calls emitted so far."""
        return len(self._emitted)

    def reset(self) -> None:
        """Reset emission tracking state."""
        self._emitted.clear()
