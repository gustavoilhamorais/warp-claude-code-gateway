from __future__ import annotations

import re
from typing import TYPE_CHECKING

from gateway.persistence.base import PersistenceBackend

if TYPE_CHECKING:
    from gateway.domain.session import Session
    from gateway.domain.turn import Turn
    from gateway.events.types import BaseEvent

_FORBIDDEN_KEYS = re.compile(r"api_key|authorization|token", re.IGNORECASE)


class InMemoryStore(PersistenceBackend):
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}
        self._turns: dict[str, Turn] = {}
        self._events: dict[str, list[BaseEvent]] = {}
        self._hashes: dict[str, str] = {}
        self._prefixes: dict[str, list[str]] = {}
        self._tool_calls: dict[str, list[dict[str, object]]] = {}
        self._tool_results: dict[str, list[dict[str, object]]] = {}
        self._metadata: dict[str, dict[str, str]] = {}

    async def save_session(self, session: Session) -> None:
        self._sessions[session.id] = session

    async def get_session(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    async def list_sessions(self) -> list[Session]:
        return list(self._sessions.values())

    async def delete_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    async def save_turn(self, turn: Turn) -> None:
        self._turns[turn.id] = turn

    async def get_turn(self, turn_id: str) -> Turn | None:
        return self._turns.get(turn_id)

    async def list_turns(self, session_id: str) -> list[Turn]:
        return [t for t in self._turns.values() if t.session_id == session_id]

    async def save_event(self, event: BaseEvent) -> None:
        self._events.setdefault(event.turn_id, []).append(event)

    async def list_events(self, turn_id: str) -> list[BaseEvent]:
        return self._events.get(turn_id, [])

    async def save_hash(self, session_id: str, hash_value: str) -> None:
        self._hashes[session_id] = hash_value

    async def get_hash(self, session_id: str) -> str | None:
        return self._hashes.get(session_id)

    async def save_prefix(self, session_id: str, prefix: str) -> None:
        self._prefixes.setdefault(session_id, []).append(prefix)

    async def list_prefixes(self, session_id: str) -> list[str]:
        return self._prefixes.get(session_id, [])

    async def save_tool_call(
        self, turn_id: str, call: dict[str, object]
    ) -> None:
        self._tool_calls.setdefault(turn_id, []).append(call)

    async def list_tool_calls(
        self, turn_id: str
    ) -> list[dict[str, object]]:
        return self._tool_calls.get(turn_id, [])

    async def save_tool_result(
        self, turn_id: str, result: dict[str, object]
    ) -> None:
        self._tool_results.setdefault(turn_id, []).append(result)

    async def list_tool_results(
        self, turn_id: str
    ) -> list[dict[str, object]]:
        return self._tool_results.get(turn_id, [])

    async def save_metadata(
        self, session_id: str, key: str, value: str
    ) -> None:
        if _FORBIDDEN_KEYS.search(key):
            msg = f"Refusing to persist sensitive key: {key}"
            raise ValueError(msg)
        self._metadata.setdefault(session_id, {})[key] = value

    async def get_metadata(
        self, session_id: str, key: str
    ) -> str | None:
        return self._metadata.get(session_id, {}).get(key)

    async def is_healthy(self) -> bool:
        return True
