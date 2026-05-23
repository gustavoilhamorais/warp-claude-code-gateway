from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from gateway.events.types import FinalMessage, TextDelta, TurnCompleted
from gateway.transport.base import ClaudeTransport

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent


class NullTransport(ClaudeTransport):
    def __init__(
        self,
        *,
        scripted_events: list[BaseEvent] | None = None,
    ) -> None:
        self._scripted = scripted_events or []
        self._session_id: str | None = None

    async def start_session(
        self, *, working_dir: str, model_id: str
    ) -> str:
        self._session_id = f"null-{uuid.uuid4().hex[:8]}"
        return self._session_id

    async def send_turn(self, turn_id: str, content: str) -> None:
        pass

    async def receive_events(
        self, turn_id: str
    ) -> AsyncIterator[BaseEvent]:
        if self._scripted:
            for event in self._scripted:
                yield event
        else:
            sid = self._session_id or "null"
            yield TextDelta(
                session_id=sid, turn_id=turn_id, text="null response"
            )
            yield FinalMessage(
                session_id=sid, turn_id=turn_id, content="null response"
            )

    async def await_final(self, turn_id: str) -> BaseEvent:
        sid = self._session_id or "null"
        return TurnCompleted(session_id=sid, turn_id=turn_id)

    async def abort_turn(self, turn_id: str) -> None:
        pass

    async def reset_session(self) -> None:
        pass

    async def query_status(self) -> dict[str, object]:
        return {"transport": "null", "session_id": self._session_id}

    async def end_session(self) -> None:
        self._session_id = None

    async def check_auth_mode(self) -> str:
        return "none"

    async def check_version(self) -> str:
        return "null-1.0.0"
