from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING

from gateway.domain.state_machine import SessionStateMachine
from gateway.events.types import FinalMessage, TurnCompleted, TurnStarted

if TYPE_CHECKING:
    from gateway.domain.session import Session
    from gateway.events.bus import EventBus
    from gateway.transport.base import ClaudeTransport


@dataclass
class TurnResult:
    turn_id: str
    content: str | None = None
    tool_calls: list[object] | None = None


class TurnEngine:
    def __init__(self, *, bus: EventBus) -> None:
        self._bus = bus

    async def execute(
        self,
        *,
        session: Session,
        content: str,
        transport: ClaudeTransport,
    ) -> TurnResult:
        turn_id = f"turn-{uuid.uuid4().hex[:8]}"

        session.state = SessionStateMachine.transition(
            session, "turn_started"
        )

        await self._bus.publish(
            TurnStarted(session_id=session.id, turn_id=turn_id)
        )

        await transport.send_turn(turn_id, content)

        final_content: str | None = None
        async for event in transport.receive_events(turn_id):
            await self._bus.publish(event)
            if isinstance(event, FinalMessage):
                final_content = event.content

        session.state = SessionStateMachine.transition(
            session, "turn_completed"
        )

        await self._bus.publish(
            TurnCompleted(session_id=session.id, turn_id=turn_id)
        )

        return TurnResult(turn_id=turn_id, content=final_content)
