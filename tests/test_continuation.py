"""Tests for continuation loop (ISL-110)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest

from gateway.events.types import BaseEvent, FinalMessage, ToolCallIntention, TurnCompleted


class FakeTransport:
    """Minimal fake transport for testing continuation loop."""

    def __init__(self, responses: list[list[BaseEvent]]) -> None:
        self._responses = list(responses)
        self._call_count = 0
        self.sent_turns: list[tuple[str, str]] = []

    async def send_turn(self, turn_id: str, content: str) -> None:
        self.sent_turns.append((turn_id, content))

    async def receive_events(self, turn_id: str) -> AsyncIterator[BaseEvent]:
        if self._call_count < len(self._responses):
            events = self._responses[self._call_count]
            self._call_count += 1
            for event in events:
                yield event


async def test_continuation_loop_no_tool_calls():
    from gateway.tools.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    final = FinalMessage(session_id="s1", turn_id="t1", content="Hello!")
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[final, done]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
    )
    assert result.content == "Hello!"
    assert result.tool_calls == []
    assert result.iterations == 1


async def test_continuation_loop_with_tool_call_and_result():
    from gateway.tools.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    # First turn: model wants to use a tool
    tc_event = ToolCallIntention(
        session_id="s1", turn_id="t1",
        tool_name="read_file",
        tool_input={"path": "/test.txt"},
    )
    # Second turn: model returns final answer
    final = FinalMessage(session_id="s1", turn_id="t1", content="Done!")
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc_event, done], [final, done]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )
    assert result.content == "Done!"
    assert result.iterations == 2


async def test_continuation_loop_max_iterations():
    from gateway.tools.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=2)

    # Always returns tool calls (never a final message)
    tc_event = ToolCallIntention(
        session_id="s1", turn_id="t1",
        tool_name="read_file",
        tool_input={"path": "/test.txt"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc_event, done], [tc_event, done], [tc_event, done]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )
    assert result.iterations == 2
    assert result.max_iterations_reached is True


async def test_continuation_loop_denied_tool():
    from gateway.tools.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    # Policy that denies bash
    policy = PermissionPolicy(allow=["read_file"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc_event = ToolCallIntention(
        session_id="s1", turn_id="t1",
        tool_name="bash",
        tool_input={"cmd": "rm -rf /"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc_event, done]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
    )
    assert len(result.blocked_tools) == 1
    assert result.blocked_tools[0] == "bash"


async def _fake_tool_callback(
    tool_name: str,
    tool_input: dict[str, object],
) -> str:
    return f"Result from {tool_name}"
