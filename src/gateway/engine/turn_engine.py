from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from typing import TYPE_CHECKING

from gateway.domain.state_machine import SessionStateMachine
from gateway.events.types import FinalMessage, TurnCompleted, TurnFailed, TurnStarted

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.domain.session import Session
    from gateway.events.bus import EventBus
    from gateway.events.types import BaseEvent
    from gateway.transport.base import ClaudeTransport


@dataclass
class TurnResult:
    turn_id: str
    content: str | None = None
    tool_calls: list[object] | None = None
    error: str | None = None


class TurnEngine:
    def __init__(
        self, *, bus: EventBus, turn_timeout: float | None = None
    ) -> None:
        self._bus = bus
        self._timeout = turn_timeout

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

        try:
            await transport.send_turn(turn_id, content)
            final_content = await self._receive_with_timeout(
                session, turn_id, transport
            )
        except TimeoutError:
            session.state = SessionStateMachine.transition(
                session, "timeout"
            )
            await self._bus.publish(
                TurnFailed(
                    session_id=session.id,
                    turn_id=turn_id,
                    error="Turn timed out",
                )
            )
            return TurnResult(
                turn_id=turn_id, error="Turn timed out"
            )
        except Exception as exc:
            session.state = SessionStateMachine.transition(
                session, "turn_completed"
            )
            await self._bus.publish(
                TurnFailed(
                    session_id=session.id,
                    turn_id=turn_id,
                    error=str(exc),
                )
            )
            return TurnResult(turn_id=turn_id, error=str(exc))

        session.state = SessionStateMachine.transition(
            session, "turn_completed"
        )
        await self._bus.publish(
            TurnCompleted(session_id=session.id, turn_id=turn_id)
        )
        return TurnResult(turn_id=turn_id, content=final_content)

    def execute_streaming(
        self,
        *,
        session: Session,
        content: str,
        transport: ClaudeTransport,
    ) -> AsyncIterator[BaseEvent]:
        """Execute a turn, yielding events as they arrive from the transport.

        Unlike ``execute`` which waits for the final result, this method
        yields each event as it is received, enabling real-time streaming
        to clients.
        """
        return self._execute_streaming_impl(
            session=session, content=content, transport=transport
        )

    async def _execute_streaming_impl(
        self,
        *,
        session: Session,
        content: str,
        transport: ClaudeTransport,
    ) -> AsyncIterator[BaseEvent]:
        turn_id = f"turn-{uuid.uuid4().hex[:8]}"

        session.state = SessionStateMachine.transition(
            session, "turn_started"
        )
        started = TurnStarted(session_id=session.id, turn_id=turn_id)
        await self._bus.publish(started)
        yield started

        try:
            await transport.send_turn(turn_id, content)
            async for event in transport.receive_events(turn_id):
                await self._bus.publish(event)
                yield event
        except Exception as exc:
            session.state = SessionStateMachine.transition(
                session, "turn_completed"
            )
            failed = TurnFailed(
                session_id=session.id,
                turn_id=turn_id,
                error=str(exc),
            )
            await self._bus.publish(failed)
            yield failed
            return

        session.state = SessionStateMachine.transition(
            session, "turn_completed"
        )
        completed = TurnCompleted(session_id=session.id, turn_id=turn_id)
        await self._bus.publish(completed)
        yield completed

    async def _receive_with_timeout(
        self,
        session: Session,
        turn_id: str,
        transport: ClaudeTransport,
    ) -> str | None:
        final_content: str | None = None

        async def _receive() -> None:
            nonlocal final_content
            async for event in transport.receive_events(turn_id):
                await self._bus.publish(event)
                if isinstance(event, FinalMessage):
                    final_content = event.content

        if self._timeout is not None:
            async with asyncio.timeout(self._timeout):
                await _receive()
        else:
            await _receive()

        return final_content
