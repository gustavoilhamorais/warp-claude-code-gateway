"""Tests for Turn Engine streaming path (ISL-98)."""

from __future__ import annotations

from gateway.domain.session import Session, SessionState
from gateway.events.types import FinalMessage, TextDelta, TurnCompleted, TurnStarted


def _session() -> Session:
    return Session(
        id="s1",
        state=SessionState.READY,
        working_dir="/tmp",
        model_id="claude-code",
        permission_mode="default",
    )


class TestStreamingTurnEngine:
    """TurnEngine.execute_streaming yields events as they arrive."""

    async def test_yields_turn_started_first(self) -> None:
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

        events = []
        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            events.append(event)

        assert len(events) >= 1
        assert isinstance(events[0], TurnStarted)

    async def test_yields_all_transport_events(self) -> None:
        from gateway.engine.turn_engine import TurnEngine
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

        events = []
        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            events.append(event)

        text_deltas = [e for e in events if isinstance(e, TextDelta)]
        assert len(text_deltas) == 2
        assert text_deltas[0].text == "Hello "
        assert text_deltas[1].text == "world"

    async def test_yields_turn_completed_last(self) -> None:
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

        events = []
        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            events.append(event)

        assert isinstance(events[-1], TurnCompleted)

    async def test_transitions_session_state_back_to_ready(self) -> None:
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
        async for _ in engine.execute_streaming(
            session=session, content="Hi", transport=transport
        ):
            pass

        assert session.state == SessionState.READY

    async def test_publishes_events_to_bus(self) -> None:
        import asyncio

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

        bus_events: list[object] = []

        async def collect() -> None:
            async for event in bus.subscribe():
                bus_events.append(event)

        task = asyncio.create_task(collect())
        await asyncio.sleep(0.01)

        async for _ in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            pass

        await asyncio.sleep(0.01)
        bus.close()
        await task

        assert len(bus_events) >= 2

    async def test_yields_final_message(self) -> None:
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="result"),
            FinalMessage(session_id="s1", turn_id="t1", content="result"),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)

        events = []
        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            events.append(event)

        final_msgs = [e for e in events if isinstance(e, FinalMessage)]
        assert len(final_msgs) == 1
        assert final_msgs[0].content == "result"
