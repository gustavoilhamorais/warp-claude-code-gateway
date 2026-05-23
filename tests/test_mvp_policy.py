"""Tests for one-tool-at-a-time MVP policy (ISL-112)."""

from __future__ import annotations


def test_single_tool_call_allowed():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    intent = ToolIntent(tool_call_id="tc-1", tool_name="read_file", arguments={})
    allowed, queued = policy.apply([intent])
    assert len(allowed) == 1
    assert allowed[0].tool_call_id == "tc-1"
    assert len(queued) == 0


def test_multiple_tool_calls_queues_extra():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    intents = [
        ToolIntent(tool_call_id="tc-1", tool_name="read_file", arguments={}),
        ToolIntent(tool_call_id="tc-2", tool_name="write_file", arguments={}),
        ToolIntent(tool_call_id="tc-3", tool_name="bash", arguments={}),
    ]
    allowed, queued = policy.apply(intents)
    assert len(allowed) == 1
    assert allowed[0].tool_call_id == "tc-1"
    assert len(queued) == 2
    assert queued[0].tool_call_id == "tc-2"
    assert queued[1].tool_call_id == "tc-3"


def test_empty_tool_calls():
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    allowed, queued = policy.apply([])
    assert len(allowed) == 0
    assert len(queued) == 0


def test_drain_queue_returns_queued_items():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    intents = [
        ToolIntent(tool_call_id="tc-1", tool_name="read_file", arguments={}),
        ToolIntent(tool_call_id="tc-2", tool_name="write_file", arguments={}),
    ]
    policy.apply(intents)

    # Drain the queue
    next_batch = policy.drain_next()
    assert len(next_batch) == 1
    assert next_batch[0].tool_call_id == "tc-2"


def test_drain_empty_queue():
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    assert policy.drain_next() == []


def test_has_queued():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    assert policy.has_queued is False

    intents = [
        ToolIntent(tool_call_id="tc-1", tool_name="read_file", arguments={}),
        ToolIntent(tool_call_id="tc-2", tool_name="write_file", arguments={}),
    ]
    policy.apply(intents)
    assert policy.has_queued is True

    policy.drain_next()
    assert policy.has_queued is False


def test_reset_clears_queue():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy

    policy = MvpToolPolicy()
    intents = [
        ToolIntent(tool_call_id="tc-1", tool_name="a", arguments={}),
        ToolIntent(tool_call_id="tc-2", tool_name="b", arguments={}),
    ]
    policy.apply(intents)
    assert policy.has_queued is True

    policy.reset()
    assert policy.has_queued is False
    assert policy.drain_next() == []
