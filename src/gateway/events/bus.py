from __future__ import annotations

import asyncio
import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[asyncio.Queue[BaseEvent | None]] = []
        self._closed = False

    async def publish(self, event: BaseEvent) -> None:
        if self._closed:
            return
        for queue in self._subscribers:
            await queue.put(event)

    async def subscribe(
        self, *, turn_id: str | None = None
    ) -> AsyncIterator[BaseEvent]:
        queue: asyncio.Queue[BaseEvent | None] = asyncio.Queue()
        self._subscribers.append(queue)
        try:
            while True:
                event = await queue.get()
                if event is None:
                    return
                if turn_id is not None and event.turn_id != turn_id:
                    continue
                yield event
        finally:
            with contextlib.suppress(ValueError):
                self._subscribers.remove(queue)

    def close(self) -> None:
        self._closed = True
        for queue in self._subscribers:
            queue.put_nowait(None)
