"""Session router with last-message match (ISL-100).

Routes incoming turn requests to existing or new sessions using:
1. Current session reuse (if already tracking one)
2. Last-message content matching
3. Longest-prefix matching
4. New session creation (fallback)
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from gateway.domain.session import Session, SessionState
from gateway.routing.canonicalize import canonicalize_messages
from gateway.routing.prefix_hash import hash_prefix
from gateway.routing.prefix_match import find_best_prefix_match
from gateway.routing.types import RouteDecision

if TYPE_CHECKING:
    from gateway.compat.types import TurnInput, TurnMessage
    from gateway.persistence.base import PersistenceBackend


class SessionRouter:
    def __init__(self, *, store: PersistenceBackend) -> None:
        self._store = store
        self._current_session_id: str | None = None
        # Track messages per session for prefix matching
        self._session_messages: dict[str, list[TurnMessage]] = {}

    async def route(self, turn_input: TurnInput) -> RouteDecision:
        canonical = canonicalize_messages(turn_input.messages)
        hkey = hash_prefix(canonical)

        # 1. Try reusing current session if it has matching context
        if self._current_session_id is not None:
            existing = await self._store.get_session(
                self._current_session_id
            )
            if existing is not None:
                self._session_messages[existing.id] = canonical
                return RouteDecision(
                    session_id=existing.id,
                    reason="reused",
                    hash_key=hkey,
                )

        # 2. Try last-message / longest-prefix match
        matched = find_best_prefix_match(canonical, self._session_messages)
        if matched is not None:
            session = await self._store.get_session(matched)
            if session is not None:
                self._current_session_id = matched
                self._session_messages[matched] = canonical
                return RouteDecision(
                    session_id=matched,
                    reason="reused",
                    hash_key=hkey,
                )

        # 3. Create new session
        session_id = f"sess-{uuid.uuid4().hex[:8]}"
        session = Session(
            id=session_id,
            state=SessionState.READY,
            working_dir="/tmp",
            model_id=turn_input.model,
            permission_mode="default",
        )
        await self._store.save_session(session)
        self._current_session_id = session_id
        self._session_messages[session_id] = canonical
        return RouteDecision(
            session_id=session_id,
            reason="created",
            hash_key=hkey,
        )
