"""Tests for client disconnect detection and cancellation (ISL-99)."""

from __future__ import annotations

import asyncio

from gateway.events.types import Cancellation, FinalMessage, TextDelta
from gateway.streaming.disconnect import DisconnectMonitor


class TestDisconnectMonitor:
    """DisconnectMonitor detects client disconnect and triggers cancellation."""

    async def test_creates_with_transport_and_bus(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)
        assert monitor is not None

    async def test_is_disconnected_initially_false(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)
        assert monitor.is_disconnected is False

    async def test_signal_disconnect_sets_flag(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)
        await monitor.signal_disconnect(session_id="s1", turn_id="t1")
        assert monitor.is_disconnected is True

    async def test_signal_disconnect_publishes_cancellation(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        collected: list[object] = []

        async def collect() -> None:
            async for event in bus.subscribe():
                collected.append(event)

        task = asyncio.create_task(collect())
        await asyncio.sleep(0.01)

        await monitor.signal_disconnect(session_id="s1", turn_id="t1")
        await asyncio.sleep(0.01)

        bus.close()
        await task

        cancellations = [e for e in collected if isinstance(e, Cancellation)]
        assert len(cancellations) == 1
        assert cancellations[0].session_id == "s1"
        assert cancellations[0].turn_id == "t1"

    async def test_signal_disconnect_aborts_transport_turn(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)
        # Should not raise -- abort_turn is a no-op on NullTransport
        await monitor.signal_disconnect(session_id="s1", turn_id="t1")

    async def test_wrap_stream_yields_events_until_disconnect(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        async def source() -> asyncio.AsyncIterator[TextDelta | FinalMessage]:
            yield TextDelta(session_id="s1", turn_id="t1", text="hello")
            yield FinalMessage(session_id="s1", turn_id="t1", content="hello")

        events = []
        async for event in monitor.wrap_stream(source(), session_id="s1", turn_id="t1"):
            events.append(event)

        assert len(events) == 2

    async def test_wrap_stream_stops_when_disconnected(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.events.types import BaseEvent
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        async def slow_source() -> asyncio.AsyncIterator[BaseEvent]:
            yield TextDelta(session_id="s1", turn_id="t1", text="first")
            # Simulate the monitor being disconnected between events
            await monitor.signal_disconnect(session_id="s1", turn_id="t1")
            yield TextDelta(session_id="s1", turn_id="t1", text="second")

        events = []
        async for event in monitor.wrap_stream(
            slow_source(), session_id="s1", turn_id="t1"
        ):
            events.append(event)

        # Should only have received the first event
        assert len(events) == 1
        assert isinstance(events[0], TextDelta)
        assert events[0].text == "first"

    async def test_reset_clears_disconnected_flag(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        bus = EventBus()
        monitor = DisconnectMonitor(transport=transport, bus=bus)
        await monitor.signal_disconnect(session_id="s1", turn_id="t1")
        assert monitor.is_disconnected is True
        monitor.reset()
        assert monitor.is_disconnected is False
