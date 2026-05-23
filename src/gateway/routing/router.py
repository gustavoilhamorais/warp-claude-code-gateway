from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from gateway.domain.session import Session, SessionState
from gateway.routing.types import RouteDecision

if TYPE_CHECKING:
    from gateway.compat.types import TurnInput
    from gateway.persistence.base import PersistenceBackend


class SessionRouter:
    def __init__(self, *, store: PersistenceBackend) -> None:
        self._store = store
        self._current_session_id: str | None = None

    async def route(self, turn_input: TurnInput) -> RouteDecision:
        if self._current_session_id is not None:
            existing = await self._store.get_session(
                self._current_session_id
            )
            if existing is not None:
                return RouteDecision(
                    session_id=existing.id, reason="reused"
                )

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
        return RouteDecision(session_id=session_id, reason="created")
