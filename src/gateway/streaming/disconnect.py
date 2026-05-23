"""Client disconnect detection and cancellation (ISL-99).

Monitors for client disconnect, aborts the transport turn, and publishes
a Cancellation event to the event bus.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from gateway.events.types import Cancellation

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.bus import EventBus
    from gateway.events.types import BaseEvent
    from gateway.transport.base import ClaudeTransport


class DisconnectMonitor:
    """Watches for client disconnect and handles cancellation."""

    def __init__(
        self,
        *,
        transport: ClaudeTransport,
        bus: EventBus,
    ) -> None:
        self._transport = transport
        self._bus = bus
        self._disconnected = False

    @property
    def is_disconnected(self) -> bool:
        """Return True if a disconnect has been signalled."""
        return self._disconnected

    async def signal_disconnect(
        self, *, session_id: str, turn_id: str
    ) -> None:
        """Signal that the client has disconnected.

        Sets the disconnected flag, aborts the transport turn, and
        publishes a Cancellation event.
        """
        self._disconnected = True
        await self._transport.abort_turn(turn_id)
        await self._bus.publish(
            Cancellation(session_id=session_id, turn_id=turn_id)
        )

    async def wrap_stream(
        self,
        stream: AsyncIterator[BaseEvent],
        *,
        session_id: str,
        turn_id: str,
    ) -> AsyncIterator[BaseEvent]:
        """Wrap an event stream, stopping on disconnect.

        Yields events from the underlying stream until a disconnect is
        signalled. If disconnected, remaining events are discarded.
        """
        async for event in stream:
            if self._disconnected:
                return
            yield event

    def reset(self) -> None:
        """Clear the disconnected flag for reuse."""
        self._disconnected = False
