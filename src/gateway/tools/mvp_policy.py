"""One-tool-at-a-time MVP policy (ISL-112).

Only allows one tool call per turn. Additional calls are queued
and can be drained one at a time via drain_next().
"""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.tools.intent import ToolIntent


class MvpToolPolicy:
    """Policy that only allows one tool call per turn, queuing the rest."""

    def __init__(self) -> None:
        self._queue: deque[ToolIntent] = deque()

    def apply(
        self, intents: list[ToolIntent]
    ) -> tuple[list[ToolIntent], list[ToolIntent]]:
        """Apply the one-at-a-time policy.

        Args:
            intents: List of tool intents to process.

        Returns:
            Tuple of (allowed, queued) tool intents.
            At most one intent is allowed per call.
        """
        if not intents:
            return [], []

        allowed = [intents[0]]
        queued = intents[1:]
        self._queue.extend(queued)
        return allowed, queued

    def drain_next(self) -> list[ToolIntent]:
        """Drain the next queued tool intent.

        Returns:
            A list with at most one ToolIntent, or empty if queue is empty.
        """
        if self._queue:
            return [self._queue.popleft()]
        return []

    @property
    def has_queued(self) -> bool:
        """Whether there are queued tool intents waiting."""
        return len(self._queue) > 0

    def reset(self) -> None:
        """Clear the queue."""
        self._queue.clear()
