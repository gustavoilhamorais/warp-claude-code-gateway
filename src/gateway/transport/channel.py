"""ChannelTransport stub for channel-based communication (ISL-106).

ClaudeTransport subclass that will use channel-based IPC with the
Claude Code CLI. Currently a stub implementation mirroring PtyTransport.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from gateway.events.types import FinalMessage, TextDelta, TurnCompleted
from gateway.transport.base import ClaudeTransport

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent


class ChannelTransport(ClaudeTransport):
    def __init__(
        self,
        *,
        claude_code_bin: str = "claude",
        working_dir: str = "/tmp",
    ) -> None:
        self._bin = claude_code_bin
        self._working_dir = working_dir
        self._session_id: str | None = None

    async def start_session(
        self, *, working_dir: str, model_id: str
    ) -> str:
        self._working_dir = working_dir
        self._session_id = f"channel-{uuid.uuid4().hex[:8]}"
        return self._session_id

    async def send_turn(self, turn_id: str, content: str) -> None:
        pass

    def receive_events(
        self, turn_id: str
    ) -> AsyncIterator[BaseEvent]:
        return self._receive_events_impl(turn_id)

    async def _receive_events_impl(
        self, turn_id: str
    ) -> AsyncIterator[BaseEvent]:
        sid = self._session_id or "channel"
        yield TextDelta(session_id=sid, turn_id=turn_id, text="[channel stub]")
        yield FinalMessage(
            session_id=sid, turn_id=turn_id, content="[channel stub]"
        )

    async def await_final(self, turn_id: str) -> BaseEvent:
        sid = self._session_id or "channel"
        return TurnCompleted(session_id=sid, turn_id=turn_id)

    async def abort_turn(self, turn_id: str) -> None:
        pass

    async def reset_session(self) -> None:
        pass

    async def query_status(self) -> dict[str, object]:
        return {"transport": "channel", "session_id": self._session_id}

    async def end_session(self) -> None:
        self._session_id = None

    async def check_auth_mode(self) -> str:
        return "oauth"

    async def check_version(self) -> str:
        return "channel-stub-1.0.0"
