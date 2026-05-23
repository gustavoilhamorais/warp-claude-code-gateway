"""Streaming gate section 36 acceptance suite (ISL-102).

Integration tests validating all Fase 4 streaming features work together:
- SSE rendering
- Turn Engine streaming path
- Client disconnect + cancellation
- Streaming reconciliation
"""

from __future__ import annotations

import asyncio
import json

from gateway.domain.session import Session, SessionState
from gateway.events.types import (
    Cancellation,
    FinalMessage,
    TextDelta,
    TurnCompleted,
    TurnStarted,
)

# --- Helpers ---


def _session(
    sid: str = "s1",
    state: SessionState = SessionState.READY,
) -> Session:
    return Session(
        id=sid,
        state=state,
        working_dir="/tmp",
        model_id="claude-code",
        permission_mode="default",
    )


# === E2E: SSE Renderer ===


class TestSSERendererIntegration:
    """Verify SSE renderer produces valid wire-format output."""

    def test_text_delta_produces_valid_sse(self) -> None:
        from gateway.streaming.sse import render_sse_event

        event = TextDelta(session_id="s1", turn_id="t1", text="hello")
        result = render_sse_event(event)
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        payload = json.loads(result[len("data: ") : -len("\n\n")])
        assert payload["choices"][0]["delta"]["content"] == "hello"
        assert payload["choices"][0]["finish_reason"] is None

    def test_final_message_has_stop_reason(self) -> None:
        from gateway.streaming.sse import render_sse_event

        event = FinalMessage(session_id="s1", turn_id="t1", content="done")
        result = render_sse_event(event)
        payload = json.loads(result[len("data: ") : -len("\n\n")])
        assert payload["choices"][0]["finish_reason"] == "stop"

    def test_turn_completed_produces_done_sentinel(self) -> None:
        from gateway.streaming.sse import render_sse_event

        event = TurnCompleted(session_id="s1", turn_id="t1")
        assert render_sse_event(event) == "data: [DONE]\n\n"

    def test_stream_of_events_to_sse(self) -> None:
        """Convert a full stream of events to SSE lines."""
        from gateway.streaming.sse import render_sse_event

        events = [
            TextDelta(session_id="s1", turn_id="t1", text="Hello"),
            TextDelta(session_id="s1", turn_id="t1", text=" world"),
            FinalMessage(session_id="s1", turn_id="t1", content="Hello world"),
            TurnCompleted(session_id="s1", turn_id="t1"),
        ]
        sse_lines = [render_sse_event(e) for e in events]
        assert len(sse_lines) == 4
        assert sse_lines[-1] == "data: [DONE]\n\n"
        # All intermediate lines are valid JSON
        for line in sse_lines[:-1]:
            json_str = line[len("data: ") : -len("\n\n")]
            json.loads(json_str)  # Should not raise


# === E2E: Streaming Turn Engine ===


class TestStreamingTurnEngineIntegration:
    """Verify streaming turn engine yields correct event sequence."""

    async def test_full_streaming_lifecycle(self) -> None:
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.transport.null import NullTransport

        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="Hello"),
            TextDelta(session_id="s1", turn_id="t1", text=" world"),
            FinalMessage(session_id="s1", turn_id="t1", content="Hello world"),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)

        session = _session()
        events = []
        async for event in engine.execute_streaming(
            session=session, content="Hi", transport=transport
        ):
            events.append(event)

        # Verify event order: TurnStarted, TextDelta, TextDelta, FinalMessage, TurnCompleted
        assert isinstance(events[0], TurnStarted)
        assert isinstance(events[1], TextDelta)
        assert isinstance(events[2], TextDelta)
        assert isinstance(events[3], FinalMessage)
        assert isinstance(events[4], TurnCompleted)

        # Session back to READY
        assert session.state == SessionState.READY

    async def test_streaming_publishes_to_bus(self) -> None:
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

        # TurnStarted + TextDelta + FinalMessage + TurnCompleted = 4 events
        assert len(bus_events) == 4


# === E2E: Disconnect + Cancellation ===


class TestDisconnectIntegration:
    """Verify disconnect monitor integrates with transport and bus."""

    async def test_disconnect_publishes_cancellation_and_aborts(self) -> None:
        from gateway.events.bus import EventBus
        from gateway.streaming.disconnect import DisconnectMonitor
        from gateway.transport.null import NullTransport

        transport = NullTransport()
        await transport.start_session(working_dir="/tmp", model_id="test")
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
        assert monitor.is_disconnected is True

    async def test_disconnect_stops_streaming_engine(self) -> None:
        """Integration: disconnect monitor wraps streaming engine output."""
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.events.types import BaseEvent
        from gateway.streaming.disconnect import DisconnectMonitor
        from gateway.transport.null import NullTransport

        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="first"),
            TextDelta(session_id="s1", turn_id="t1", text="second"),
            FinalMessage(session_id="s1", turn_id="t1", content="first second"),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        events: list[BaseEvent] = []

        async def stream_with_disconnect() -> None:
            count = 0
            async for event in engine.execute_streaming(
                session=_session(), content="Hi", transport=transport
            ):
                if count == 2:  # After TurnStarted + first TextDelta
                    await monitor.signal_disconnect(
                        session_id="s1", turn_id="t1"
                    )
                if monitor.is_disconnected:
                    break
                events.append(event)
                count += 1

        await stream_with_disconnect()
        # Should have received TurnStarted + first TextDelta only
        assert len(events) == 2


# === E2E: Streaming Reconciliation ===


class TestReconciliationIntegration:
    """Verify reconciler works with streaming engine output."""

    async def test_reconcile_with_streaming_engine(self) -> None:
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.streaming.reconcile import StreamReconciler
        from gateway.transport.null import NullTransport

        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="Hello"),
            TextDelta(session_id="s1", turn_id="t1", text=" world"),
            FinalMessage(session_id="s1", turn_id="t1", content="Hello world"),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)

        reconciler = StreamReconciler()
        final_content: str | None = None

        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            if isinstance(event, TextDelta):
                reconciler.add_delta(event.text)
            elif isinstance(event, FinalMessage):
                final_content = event.content

        assert final_content is not None
        result = reconciler.reconcile(final_content)
        assert result == "Hello world"
        assert reconciler.delta_count == 2

    async def test_reconcile_with_sse_rendering(self) -> None:
        """Full pipeline: stream -> accumulate -> render SSE -> reconcile."""
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.streaming.reconcile import StreamReconciler
        from gateway.streaming.sse import render_sse_event
        from gateway.transport.null import NullTransport

        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="A"),
            TextDelta(session_id="s1", turn_id="t1", text="B"),
            TextDelta(session_id="s1", turn_id="t1", text="C"),
            FinalMessage(session_id="s1", turn_id="t1", content="ABC"),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)

        reconciler = StreamReconciler()
        sse_lines: list[str] = []
        final_content: str | None = None

        async for event in engine.execute_streaming(
            session=_session(), content="Hi", transport=transport
        ):
            if isinstance(event, TextDelta):
                reconciler.add_delta(event.text)
                sse_lines.append(render_sse_event(event))
            elif isinstance(event, FinalMessage):
                final_content = event.content
                sse_lines.append(render_sse_event(event))
            elif isinstance(event, TurnCompleted):
                sse_lines.append(render_sse_event(event))

        # Verify SSE output is correct
        assert len(sse_lines) == 5  # 3 deltas + final + done
        assert sse_lines[-1] == "data: [DONE]\n\n"

        # Verify reconciliation passes
        assert final_content is not None
        assert reconciler.reconcile(final_content) == "ABC"


# === E2E: Full Pipeline ===


class TestFullStreamingPipeline:
    """End-to-end: Transport -> Engine -> SSE -> Reconcile -> Disconnect."""

    async def test_complete_streaming_pipeline(self) -> None:
        """Walk through the complete Fase 4 streaming pipeline."""
        from gateway.engine.turn_engine import TurnEngine
        from gateway.events.bus import EventBus
        from gateway.streaming.disconnect import DisconnectMonitor
        from gateway.streaming.reconcile import StreamReconciler
        from gateway.streaming.sse import render_sse_event
        from gateway.transport.null import NullTransport

        # 1. Set up components
        scripted = [
            TextDelta(session_id="s1", turn_id="t1", text="Hello"),
            TextDelta(session_id="s1", turn_id="t1", text=" "),
            TextDelta(session_id="s1", turn_id="t1", text="world"),
            FinalMessage(
                session_id="s1", turn_id="t1", content="Hello world"
            ),
        ]
        transport = NullTransport(scripted_events=scripted)
        bus = EventBus()
        engine = TurnEngine(bus=bus)
        reconciler = StreamReconciler()
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        session = _session()
        sse_output: list[str] = []
        final_content: str | None = None

        # 2. Stream events through the engine
        async for event in engine.execute_streaming(
            session=session, content="Hello", transport=transport
        ):
            if monitor.is_disconnected:
                break

            if isinstance(event, TextDelta):
                reconciler.add_delta(event.text)
                sse_output.append(render_sse_event(event))
            elif isinstance(event, FinalMessage):
                final_content = event.content
                sse_output.append(render_sse_event(event))
            elif isinstance(event, TurnCompleted):
                sse_output.append(render_sse_event(event))

        # 3. Verify results
        assert session.state == SessionState.READY
        assert final_content is not None
        assert reconciler.reconcile(final_content) == "Hello world"
        assert reconciler.delta_count == 3
        assert len(sse_output) == 5  # 3 deltas + final + done
        assert sse_output[-1] == "data: [DONE]\n\n"
        assert not monitor.is_disconnected

    async def test_pipeline_with_disconnect(self) -> None:
        """Pipeline interrupted by client disconnect."""
        from gateway.events.bus import EventBus
        from gateway.events.types import BaseEvent
        from gateway.streaming.disconnect import DisconnectMonitor
        from gateway.streaming.reconcile import StreamReconciler
        from gateway.streaming.sse import render_sse_event
        from gateway.transport.null import NullTransport

        # Use a custom async generator to interleave disconnect
        async def scripted_stream() -> asyncio.AsyncIterator[BaseEvent]:
            yield TextDelta(session_id="s1", turn_id="t1", text="Hello")
            yield TextDelta(session_id="s1", turn_id="t1", text=" world")
            yield FinalMessage(
                session_id="s1", turn_id="t1", content="Hello world"
            )

        transport = NullTransport()
        await transport.start_session(working_dir="/tmp", model_id="test")
        bus = EventBus()
        reconciler = StreamReconciler()
        monitor = DisconnectMonitor(transport=transport, bus=bus)

        sse_output: list[str] = []
        count = 0

        async for event in monitor.wrap_stream(
            scripted_stream(), session_id="s1", turn_id="t1"
        ):
            if isinstance(event, TextDelta):
                reconciler.add_delta(event.text)
                sse_output.append(render_sse_event(event))
            count += 1
            if count == 1:
                await monitor.signal_disconnect(
                    session_id="s1", turn_id="t1"
                )

        # Should only have received 1 event before disconnect
        assert len(sse_output) == 1
        assert monitor.is_disconnected is True
        assert reconciler.accumulated_text == "Hello"
