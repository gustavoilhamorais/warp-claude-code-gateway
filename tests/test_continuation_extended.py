"""Extended tests for continuation loop (ISL-110)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from gateway.events.types import BaseEvent, FinalMessage, ToolCallIntention, TurnCompleted

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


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


async def _fake_tool_callback(
    tool_name: str,
    tool_input: dict[str, object],
) -> str:
    return f"Result from {tool_name}"


async def _fake_echo_callback(
    tool_name: str,
    tool_input: dict[str, object],
) -> str:
    return f"{tool_name}:{','.join(f'{k}={v}' for k, v in tool_input.items())}"


async def test_final_message_only_no_tool_call():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    final = FinalMessage(session_id="s1", turn_id="t1", content="Just text")
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[final, done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content == "Just text"
    assert result.tool_calls == []
    assert result.blocked_tools == []
    assert result.iterations == 1
    assert result.max_iterations_reached is False


async def test_multi_iteration_tool_chain():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=10)

    tc1 = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/a.txt"},
    )
    done1 = TurnCompleted(session_id="s1", turn_id="t1")

    tc2 = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="search", tool_input={"q": "test"},
    )
    done2 = TurnCompleted(session_id="s1", turn_id="t1")

    final = FinalMessage(session_id="s1", turn_id="t1", content="All done")
    done3 = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc1, done1], [tc2, done2], [final, done3]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )

    assert result.content == "All done"
    assert result.iterations == 3
    assert result.max_iterations_reached is False
    assert len(transport.sent_turns) == 2
    assert transport.sent_turns[0] == ("t1", "Result from read_file")
    assert transport.sent_turns[1] == ("t1", "Result from search")


async def test_no_callback_returns_early():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="bash", tool_input={"cmd": "ls"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content is None
    assert result.iterations == 1
    assert result.max_iterations_reached is False


async def test_turn_not_completed_returns_early():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/x"},
    )
    final = FinalMessage(session_id="s1", turn_id="t1", content="partial")

    transport = FakeTransport([[tc, final]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content == "partial"
    assert result.iterations == 1


async def test_empty_event_stream_returns_early():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    transport = FakeTransport([[]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content is None
    assert result.iterations == 1
    assert result.max_iterations_reached is False


async def test_only_turn_completed_no_content():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content is None
    assert result.iterations == 1


async def test_max_iterations_with_single_iteration_limit():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=1)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/a"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    final = FinalMessage(session_id="s1", turn_id="t1", content="never reached")
    transport = FakeTransport([[tc, done], [final]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )

    assert result.max_iterations_reached is True
    assert result.iterations == 1
    assert result.content is None


async def test_denied_tool_stops_loop():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["read_file"], deny=["bash"])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="bash", tool_input={"cmd": "rm"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.blocked_tools == ["bash"]
    assert result.iterations == 1
    assert result.content is None
    assert result.max_iterations_reached is False


async def test_tool_call_without_turn_completed():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/a"},
    )

    transport = FakeTransport([[tc]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content is None
    assert result.iterations == 1
    assert result.max_iterations_reached is False


async def test_callback_receives_correct_args():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="search",
        tool_input={"query": "hello", "limit": 5},
    )
    done1 = TurnCompleted(session_id="s1", turn_id="t1")
    final = FinalMessage(session_id="s1", turn_id="t1", content="done")
    done2 = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done1], [final, done2]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_echo_callback,
    )

    assert result.content == "done"
    assert transport.sent_turns[0] == ("t1", "search:query=hello,limit=5")


async def test_send_turn_called_once_per_tool():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/x"},
    )
    done1 = TurnCompleted(session_id="s1", turn_id="t1")
    final = FinalMessage(session_id="s1", turn_id="t1", content="ok")
    done2 = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done1], [final, done2]])
    await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )

    assert len(transport.sent_turns) == 1
    assert transport.sent_turns[0] == ("t1", "Result from read_file")


async def test_deny_overrides_allow_glob():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=["bash"])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="bash", tool_input={"cmd": "echo"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.blocked_tools == ["bash"]
    assert result.iterations == 1


async def test_continuation_result_defaults():
    from gateway.engine.continuation import ContinuationResult

    result = ContinuationResult()

    assert result.content is None
    assert result.tool_calls == []
    assert result.blocked_tools == []
    assert result.iterations == 0
    assert result.max_iterations_reached is False


async def test_allowed_tool_with_callback_continues():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["read_file", "search"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/a"},
    )
    done1 = TurnCompleted(session_id="s1", turn_id="t1")
    final = FinalMessage(session_id="s1", turn_id="t1", content="found it")
    done2 = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[tc, done1], [final, done2]])
    result = await loop.run(
        transport=transport,
        session_id="s1",
        turn_id="t1",
        tool_result_callback=_fake_tool_callback,
    )

    assert result.content == "found it"
    assert result.iterations == 2
    assert result.blocked_tools == []


async def test_final_message_before_tool_call_takes_priority():
    from gateway.engine.continuation import ContinuationLoop
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    loop = ContinuationLoop(policy=policy, max_iterations=5)

    final = FinalMessage(session_id="s1", turn_id="t1", content="stop here")
    tc = ToolCallIntention(
        session_id="s1", turn_id="t1", tool_name="read_file", tool_input={"path": "/a"},
    )
    done = TurnCompleted(session_id="s1", turn_id="t1")

    transport = FakeTransport([[final, tc, done]])
    result = await loop.run(transport=transport, session_id="s1", turn_id="t1")

    assert result.content == "stop here"
    assert result.iterations == 1