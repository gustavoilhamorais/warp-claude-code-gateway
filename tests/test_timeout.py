"""Tests for per-turn timeout enforcement (ISL-88) and stop/failure (ISL-83)."""

import asyncio

from gateway.domain.session import Session, SessionState
from gateway.events.types import BaseEvent, FinalMessage, TextDelta


def _session() -> Session:
    return Session(
        id="s1", state=SessionState.READY, working_dir="/tmp",
        model_id="m", permission_mode="default",
    )


class SlowTransport:
    """Transport that delays forever, simulating a hung process."""

    async def start_session(self, *, working_dir: str, model_id: str) -> str:
        return "slow-sess"

    async def send_turn(self, turn_id: str, content: str) -> None:
        pass

    async def receive_events(self, turn_id: str):  # type: ignore[no-untyped-def]
        await asyncio.sleep(999)
        yield TextDelta(session_id="s1", turn_id=turn_id, text="never")

    async def await_final(self, turn_id: str) -> BaseEvent:
        return FinalMessage(session_id="s1", turn_id=turn_id, content="")

    async def abort_turn(self, turn_id: str) -> None:
        pass

    async def reset_session(self) -> None:
        pass

    async def query_status(self) -> dict[str, object]:
        return {}

    async def end_session(self) -> None:
        pass

    async def check_auth_mode(self) -> str:
        return "none"

    async def check_version(self) -> str:
        return "slow-1.0"


class FailingTransport(SlowTransport):
    """Transport that raises during receive_events."""

    async def receive_events(self, turn_id: str):  # type: ignore[no-untyped-def]
        msg = "transport crashed"
        raise RuntimeError(msg)
        yield  # noqa: B027 -- makes this an async generator


async def test_timeout_sets_session_dirty():
    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus

    bus = EventBus()
    engine = TurnEngine(bus=bus, turn_timeout=0.05)

    session = _session()
    result = await engine.execute(
        session=session, content="test", transport=SlowTransport()  # type: ignore[arg-type]
    )
    assert session.state == SessionState.DIRTY
    assert result.content is None


async def test_failure_recovers_session_to_ready():
    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus

    bus = EventBus()
    engine = TurnEngine(bus=bus)

    session = _session()
    result = await engine.execute(
        session=session, content="test", transport=FailingTransport()  # type: ignore[arg-type]
    )
    assert session.state == SessionState.READY
    assert result.error is not None


async def test_failure_publishes_turn_failed_event():
    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus

    bus = EventBus()
    engine = TurnEngine(bus=bus)

    collected: list[object] = []

    async def collect() -> None:
        async for event in bus.subscribe():
            collected.append(event)

    task = asyncio.create_task(collect())
    await asyncio.sleep(0.01)

    session = _session()
    await engine.execute(
        session=session, content="test", transport=FailingTransport()  # type: ignore[arg-type]
    )
    await asyncio.sleep(0.01)
    bus.close()
    await task

    event_types = [getattr(e, "event_type", "") for e in collected]
    assert "TurnFailed" in event_types
