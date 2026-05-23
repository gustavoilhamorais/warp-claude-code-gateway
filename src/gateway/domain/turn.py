from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


class TurnState(Enum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_FOR_TOOL_RESULT = "waiting_for_tool_result"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Turn:
    id: str
    session_id: str
    state: TurnState = TurnState.PENDING
    events: list[object] = field(default_factory=lambda: list[object]())
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
