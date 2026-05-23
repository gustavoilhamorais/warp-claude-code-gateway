"""Tests for tool presentation renderer (ISL-111)."""

from __future__ import annotations


def test_render_tool_call_for_response():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.renderer import render_tool_call

    intent = ToolIntent(
        tool_call_id="call_1",
        tool_name="read_file",
        arguments={"path": "/test.txt"},
    )
    rendered = render_tool_call(intent)
    assert rendered["id"] == "call_1"
    assert rendered["type"] == "function"
    func = rendered["function"]
    assert isinstance(func, dict)
    assert func["name"] == "read_file"


def test_render_tool_result_for_response():
    from gateway.tools.inbound import ToolResult
    from gateway.tools.renderer import render_tool_result

    result = ToolResult(
        tool_call_id="call_1",
        content="File contents here",
        tool_name="read_file",
    )
    rendered = render_tool_result(result)
    assert rendered["role"] == "tool"
    assert rendered["tool_call_id"] == "call_1"
    assert rendered["content"] == "File contents here"


def test_render_tool_calls_message():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.renderer import render_tool_calls_message

    intents = [
        ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={}),
        ToolIntent(tool_call_id="c2", tool_name="write_file", arguments={}),
    ]
    msg = render_tool_calls_message(intents, content="Thinking...")
    assert msg["role"] == "assistant"
    assert msg["content"] == "Thinking..."
    tool_calls = msg["tool_calls"]
    assert isinstance(tool_calls, list)
    assert len(tool_calls) == 2


def test_render_tool_calls_message_no_content():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.renderer import render_tool_calls_message

    intents = [
        ToolIntent(tool_call_id="c1", tool_name="bash", arguments={"cmd": "ls"}),
    ]
    msg = render_tool_calls_message(intents, content=None)
    assert msg["role"] == "assistant"
    assert msg.get("content") is None


def test_render_blocked_tool_message():
    from gateway.tools.renderer import render_blocked_tool_message

    msg = render_blocked_tool_message(
        tool_name="bash",
        tool_call_id="call_1",
        reason="Blocked by policy",
    )
    assert msg["role"] == "tool"
    assert msg["tool_call_id"] == "call_1"
    content = str(msg["content"])
    assert "bash" in content
    assert "Blocked" in content


def test_render_tool_error_message():
    from gateway.tools.renderer import render_tool_error_message

    msg = render_tool_error_message(
        tool_name="read_file",
        tool_call_id="call_1",
        error="File not found",
    )
    assert msg["role"] == "tool"
    assert msg["tool_call_id"] == "call_1"
    content = str(msg["content"])
    assert "error" in content.lower()
    assert "File not found" in content
