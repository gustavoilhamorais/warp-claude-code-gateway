from __future__ import annotations

import os
import uuid
from typing import TYPE_CHECKING

from gateway.events.types import FinalMessage, TextDelta, TurnCompleted
from gateway.transport.base import ClaudeTransport
from gateway.transport.env import ClaudeCodeProcessEnv

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent


class PtyTransport(ClaudeTransport):
    def __init__(
        self,
        *,
        claude_code_bin: str = "claude",
        working_dir: str = "/tmp",
    ) -> None:
        self._bin = claude_code_bin
        self._working_dir = working_dir
        self._session_id: str | None = None

    def _build_env(self) -> dict[str, str]:
        return ClaudeCodeProcessEnv.build(
            base_env=dict(os.environ),
            working_dir=self._working_dir,
        )

    async def start_session(
        self, *, working_dir: str, model_id: str
    ) -> str:
        self._working_dir = working_dir
        self._session_id = f"pty-{uuid.uuid4().hex[:8]}"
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
        sid = self._session_id or "pty"
        yield TextDelta(session_id=sid, turn_id=turn_id, text="[pty stub]")
        yield FinalMessage(
            session_id=sid, turn_id=turn_id, content="[pty stub]"
        )

    async def await_final(self, turn_id: str) -> BaseEvent:
        sid = self._session_id or "pty"
        return TurnCompleted(session_id=sid, turn_id=turn_id)

    async def abort_turn(self, turn_id: str) -> None:
        pass

    async def reset_session(self) -> None:
        pass

    async def query_status(self) -> dict[str, object]:
        return {"transport": "pty", "session_id": self._session_id}

    async def end_session(self) -> None:
        self._session_id = None

    async def check_auth_mode(self) -> str:
        return "oauth"

    async def check_version(self) -> str:
        return "pty-stub-1.0.0"
