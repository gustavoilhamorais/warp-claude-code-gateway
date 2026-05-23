"""PreCompact/PostCompact/SessionEnd analytics (ISL-125)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class AnalyticsEvent:
    event_type: str
    session_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    data: dict[str, object] = field(
        default_factory=lambda: dict[str, object]()
    )


class AnalyticsCollector:
    def __init__(self) -> None:
        self._events: list[AnalyticsEvent] = []

    def record(
        self,
        *,
        event_type: str,
        session_id: str,
        data: dict[str, object] | None = None,
    ) -> None:
        self._events.append(
            AnalyticsEvent(
                event_type=event_type,
                session_id=session_id,
                data=data or {},
            )
        )

    def get_events(
        self, *, session_id: str | None = None
    ) -> list[AnalyticsEvent]:
        if session_id is None:
            return list(self._events)
        return [e for e in self._events if e.session_id == session_id]

    def clear(self) -> None:
        self._events.clear()
