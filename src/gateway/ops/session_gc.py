"""Session GC + resource limits (ISL-130)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.domain.session import Session
    from gateway.persistence.base import PersistenceBackend


class SessionGC:
    def __init__(
        self,
        *,
        store: PersistenceBackend,
        max_sessions: int = 100,
        max_idle_seconds: int = 3600,
    ) -> None:
        self._store = store
        self._max_sessions = max_sessions
        self._max_idle = timedelta(seconds=max_idle_seconds)

    async def collect(self) -> list[str]:
        sessions = await self._store.list_sessions()
        removed: list[str] = []

        expired = self._find_expired(sessions)
        for s in expired:
            await self._store.delete_session(s.id)
            removed.append(s.id)

        remaining = await self._store.list_sessions()
        if len(remaining) > self._max_sessions:
            overflow = sorted(
                remaining, key=lambda s: s.created_at
            )[: len(remaining) - self._max_sessions]
            for s in overflow:
                await self._store.delete_session(s.id)
                removed.append(s.id)

        return removed

    def _find_expired(self, sessions: list[Session]) -> list[Session]:
        now = datetime.now(UTC)
        return [s for s in sessions if now - s.updated_at > self._max_idle]
