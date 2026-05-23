"""Tests for Event Bus + closed event union (ISL-68 acceptance criteria)."""

import asyncio


def test_all_event_types_exist():
    from gateway.events.types import (
        Cancellation,
        FinalMessage,
        InternalToolBlocked,
        ResetExecuted,
        SessionBusy,
        SessionDirty,
        SessionEnded,
        SessionReady,
        SessionStarted,
        TextDelta,
        Timeout,
        ToolCallIntention,
        ToolCallValidated,
        ToolResultReceived,
        TurnCompleted,
        TurnFailed,
        TurnStarted,
    )

    assert SessionStarted is not None
    assert SessionReady is not None
    assert SessionBusy is not None
    assert TurnStarted is not None
    assert TextDelta is not None
    assert FinalMessage is not None
    assert ToolCallIntention is not None
    assert ToolCallValidated is not None
    assert ToolResultReceived is not None
    assert InternalToolBlocked is not None
    assert TurnCompleted is not None
    assert TurnFailed is not None
    assert Timeout is not None
    assert Cancellation is not None
    assert SessionDirty is not None
    assert SessionEnded is not None
    assert ResetExecuted is not None


def test_events_have_common_fields():
    from gateway.events.types import TextDelta, TurnStarted

    e1 = TurnStarted(session_id="s1", turn_id="t1")
    assert e1.session_id == "s1"
    assert e1.turn_id == "t1"
    assert e1.event_type == "TurnStarted"

    e2 = TextDelta(session_id="s1", turn_id="t1", text="hello")
    assert e2.text == "hello"
    assert e2.event_type == "TextDelta"


def test_event_union_type():
    from gateway.events.types import BaseEvent, TextDelta

    e = TextDelta(session_id="s1", turn_id="t1", text="x")
    assert isinstance(e, BaseEvent)


async def test_event_bus_publish_subscribe():
    from gateway.events.bus import EventBus
    from gateway.events.types import TextDelta

    bus = EventBus()
    received: list[object] = []

    async def collect() -> None:
        async for event in bus.subscribe():
            received.append(event)

    task = asyncio.create_task(collect())
    await asyncio.sleep(0.01)

    await bus.publish(TextDelta(session_id="s1", turn_id="t1", text="hello"))
    await bus.publish(TextDelta(session_id="s1", turn_id="t1", text="world"))
    await asyncio.sleep(0.01)

    bus.close()
    await task

    assert len(received) == 2
    assert received[0].text == "hello"  # type: ignore[union-attr]
    assert received[1].text == "world"  # type: ignore[union-attr]


async def test_event_bus_subscribe_with_turn_filter():
    from gateway.events.bus import EventBus
    from gateway.events.types import TextDelta

    bus = EventBus()
    received: list[object] = []

    async def collect() -> None:
        async for event in bus.subscribe(turn_id="t1"):
            received.append(event)

    task = asyncio.create_task(collect())
    await asyncio.sleep(0.01)

    await bus.publish(TextDelta(session_id="s1", turn_id="t1", text="yes"))
    await bus.publish(TextDelta(session_id="s1", turn_id="t2", text="no"))
    await bus.publish(
        TextDelta(session_id="s1", turn_id="t1", text="also yes")
    )
    await asyncio.sleep(0.01)

    bus.close()
    await task

    assert len(received) == 2
    assert received[0].text == "yes"  # type: ignore[union-attr]
    assert received[1].text == "also yes"  # type: ignore[union-attr]


async def test_event_bus_multiple_subscribers():
    from gateway.events.bus import EventBus
    from gateway.events.types import TurnStarted

    bus = EventBus()
    received_a: list[object] = []
    received_b: list[object] = []

    async def collect_a() -> None:
        async for event in bus.subscribe():
            received_a.append(event)

    async def collect_b() -> None:
        async for event in bus.subscribe():
            received_b.append(event)

    ta = asyncio.create_task(collect_a())
    tb = asyncio.create_task(collect_b())
    await asyncio.sleep(0.01)

    await bus.publish(TurnStarted(session_id="s1", turn_id="t1"))
    await asyncio.sleep(0.01)

    bus.close()
    await ta
    await tb

    assert len(received_a) == 1
    assert len(received_b) == 1
