"""Tests for streaming tool-call emission policy (ISL-116)."""

from __future__ import annotations


def test_should_emit_on_first_tool_call():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    assert policy.should_emit(intent) is True


def test_should_not_emit_duplicate_tool_call():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    policy.should_emit(intent)  # First emission
    policy.mark_emitted(intent)
    assert policy.should_emit(intent) is False


def test_different_tool_calls_emit_separately():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent1 = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    intent2 = ToolIntent(tool_call_id="c2", tool_name="write_file", arguments={})

    assert policy.should_emit(intent1) is True
    policy.mark_emitted(intent1)
    assert policy.should_emit(intent2) is True


def test_reset_clears_emission_state():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    policy.mark_emitted(intent)
    assert policy.should_emit(intent) is False

    policy.reset()
    assert policy.should_emit(intent) is True


def test_emit_gate_returns_chunk_on_first_call():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(
        tool_call_id="c1",
        tool_name="read_file",
        arguments={"path": "/test.txt"},
    )
    chunk = policy.gate_and_emit(intent, model="claude-code", index=0)
    assert chunk is not None
    assert chunk["object"] == "chat.completion.chunk"


def test_emit_gate_returns_none_on_duplicate():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    policy.gate_and_emit(intent, model="claude-code", index=0)
    chunk = policy.gate_and_emit(intent, model="claude-code", index=0)
    assert chunk is None


def test_emitted_count():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    assert policy.emitted_count == 0

    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    policy.gate_and_emit(intent, model="claude-code", index=0)
    assert policy.emitted_count == 1
