"""Tests for Turn Engine + NullTransport contract (ISL-78)."""

from gateway.domain.session import Session, SessionState
from gateway.events.types import FinalMessage, TextDelta


def _session() -> Session:
    return Session(
        id="s1", state=SessionState.READY, working_dir="/tmp",
        model_id="claude-code", permission_mode="default",
    )


async def test_turn_engine_execute_basic():
    from gateway.engine.turn_engine import TurnEngine, TurnResult
    from gateway.events.bus import EventBus
    from gateway.transport.null import NullTransport

    scripted = [
        TextDelta(session_id="s1", turn_id="t1", text="Hello "),
        TextDelta(session_id="s1", turn_id="t1", text="world"),
        FinalMessage(session_id="s1", turn_id="t1", content="Hello world"),
    ]
    transport = NullTransport(scripted_events=scripted)
    bus = EventBus()
    engine = TurnEngine(bus=bus)

    session = _session()
    result = await engine.execute(
        session=session, content="Hi", transport=transport
    )
    assert isinstance(result, TurnResult)
    assert result.content == "Hello world"
    assert result.turn_id is not None


async def test_turn_engine_transitions_session_state():
    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus
    from gateway.transport.null import NullTransport

    scripted = [
        TextDelta(session_id="s1", turn_id="t1", text="ok"),
        FinalMessage(session_id="s1", turn_id="t1", content="ok"),
    ]
    transport = NullTransport(scripted_events=scripted)
    bus = EventBus()
    engine = TurnEngine(bus=bus)

    session = _session()
    assert session.state == SessionState.READY
    await engine.execute(session=session, content="Hi", transport=transport)
    assert session.state == SessionState.READY


async def test_turn_engine_publishes_events():
    import asyncio

    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus
    from gateway.transport.null import NullTransport

    scripted = [
        TextDelta(session_id="s1", turn_id="t1", text="hi"),
        FinalMessage(session_id="s1", turn_id="t1", content="hi"),
    ]
    transport = NullTransport(scripted_events=scripted)
    bus = EventBus()
    engine = TurnEngine(bus=bus)

    collected: list[object] = []

    async def collect() -> None:
        async for event in bus.subscribe():
            collected.append(event)

    task = asyncio.create_task(collect())
    await asyncio.sleep(0.01)

    session = _session()
    await engine.execute(session=session, content="Hi", transport=transport)
    await asyncio.sleep(0.01)

    bus.close()
    await task
    assert len(collected) >= 2


async def test_transport_is_injected_not_instantiated():
    from gateway.engine.turn_engine import TurnEngine
    from gateway.events.bus import EventBus
    from gateway.transport.null import NullTransport

    transport = NullTransport()
    bus = EventBus()
    engine = TurnEngine(bus=bus)

    session = _session()
    result = await engine.execute(
        session=session, content="test", transport=transport
    )
    assert result.content is not None
