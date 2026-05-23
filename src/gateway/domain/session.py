from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.domain.turn import Turn


class SessionState(Enum):
    STARTING = "starting"
    READY = "ready"
    BUSY = "busy"
    WAITING_FOR_TOOL_RESULT = "waiting_for_tool_result"
    COMPACTED = "compacted"
    DIRTY = "dirty"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


@dataclass
class Session:
    id: str
    state: SessionState
    working_dir: str
    model_id: str
    permission_mode: str
    transport_name: str | None = None
    current_hash: str | None = None
    known_prefixes: list[str] = field(default_factory=lambda: list[str]())
    active_turn: Turn | None = None
    dirty_reason: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
