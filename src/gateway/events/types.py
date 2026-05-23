from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class BaseEvent:
    session_id: str
    turn_id: str = ""
    event_type: str = field(init=False)
    timestamp: datetime = field(init=False)

    def __post_init__(self) -> None:
        self.event_type = type(self).__name__
        self.timestamp = datetime.now(UTC)


@dataclass
class SessionStarted(BaseEvent):
    pass


@dataclass
class SessionReady(BaseEvent):
    pass


@dataclass
class SessionBusy(BaseEvent):
    pass


@dataclass
class TurnStarted(BaseEvent):
    pass


@dataclass
class TextDelta(BaseEvent):
    text: str = ""


@dataclass
class FinalMessage(BaseEvent):
    content: str = ""


@dataclass
class ToolCallIntention(BaseEvent):
    tool_name: str = ""
    tool_input: dict[str, object] = field(
        default_factory=lambda: dict[str, object]()
    )


@dataclass
class ToolCallValidated(BaseEvent):
    tool_name: str = ""
    approved: bool = False


@dataclass
class ToolResultReceived(BaseEvent):
    tool_name: str = ""
    result: str = ""


@dataclass
class InternalToolBlocked(BaseEvent):
    tool_name: str = ""
    reason: str = ""


@dataclass
class TurnCompleted(BaseEvent):
    pass


@dataclass
class TurnFailed(BaseEvent):
    error: str = ""


@dataclass
class Timeout(BaseEvent):
    pass


@dataclass
class Cancellation(BaseEvent):
    pass


@dataclass
class SessionDirty(BaseEvent):
    reason: str = ""


@dataclass
class SessionEnded(BaseEvent):
    pass


@dataclass
class ResetExecuted(BaseEvent):
    pass


Event = (
    SessionStarted
    | SessionReady
    | SessionBusy
    | TurnStarted
    | TextDelta
    | FinalMessage
    | ToolCallIntention
    | ToolCallValidated
    | ToolResultReceived
    | InternalToolBlocked
    | TurnCompleted
    | TurnFailed
    | Timeout
    | Cancellation
    | SessionDirty
    | SessionEnded
    | ResetExecuted
)
