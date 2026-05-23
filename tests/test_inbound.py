"""Tests for inbound result routing/injection (ISL-118)."""

from __future__ import annotations

import json


def test_parse_tool_result_from_openai():
    from gateway.tools.inbound import ToolResult, parse_tool_result

    msg: dict[str, object] = {
        "role": "tool",
        "tool_call_id": "call_1",
        "content": "File contents here",
    }
    result = parse_tool_result(msg)
    assert isinstance(result, ToolResult)
    assert result.tool_call_id == "call_1"
    assert result.content == "File contents here"
    assert result.is_error is False


def test_parse_tool_result_error():
    from gateway.tools.inbound import ToolResult, parse_tool_result

    msg: dict[str, object] = {
        "role": "tool",
        "tool_call_id": "call_2",
        "content": "Error: file not found",
    }
    result = parse_tool_result(msg)
    assert isinstance(result, ToolResult)
    assert result.tool_call_id == "call_2"


def test_parse_tool_result_non_tool_message_returns_none():
    from gateway.tools.inbound import parse_tool_result

    msg: dict[str, object] = {
        "role": "user",
        "content": "Hello",
    }
    assert parse_tool_result(msg) is None


def test_extract_tool_results_from_messages():
    from gateway.tools.inbound import extract_tool_results

    messages: list[dict[str, object]] = [
        {"role": "user", "content": "Do something"},
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_1", "type": "function",
             "function": {"name": "read_file", "arguments": "{}"}}
        ]},
        {"role": "tool", "tool_call_id": "call_1", "content": "file data"},
        {"role": "tool", "tool_call_id": "call_2", "content": "more data"},
    ]
    results = extract_tool_results(messages)
    assert len(results) == 2
    assert results[0].tool_call_id == "call_1"
    assert results[0].content == "file data"
    assert results[1].tool_call_id == "call_2"


def test_extract_tool_results_empty():
    from gateway.tools.inbound import extract_tool_results

    messages: list[dict[str, object]] = [
        {"role": "user", "content": "Hello"},
    ]
    results = extract_tool_results(messages)
    assert results == []


def test_tool_result_to_injection_payload():
    from gateway.tools.inbound import ToolResult

    result = ToolResult(
        tool_call_id="call_1",
        content="File contents here",
    )
    payload = result.to_injection_payload()
    assert payload["tool_call_id"] == "call_1"
    assert payload["role"] == "tool"
    assert payload["content"] == "File contents here"


def test_tool_result_to_event():
    from gateway.events.types import ToolResultReceived
    from gateway.tools.inbound import ToolResult

    result = ToolResult(
        tool_call_id="call_1",
        content="Result data",
        tool_name="read_file",
    )
    event = result.to_event(session_id="s1", turn_id="t1")
    assert isinstance(event, ToolResultReceived)
    assert event.session_id == "s1"
    assert event.turn_id == "t1"
    assert event.tool_name == "read_file"
    assert event.result == "Result data"


def test_build_injection_content():
    from gateway.tools.inbound import ToolResult, build_injection_content

    results = [
        ToolResult(tool_call_id="call_1", content="data1", tool_name="read_file"),
        ToolResult(tool_call_id="call_2", content="data2", tool_name="bash"),
    ]
    content = build_injection_content(results)
    parsed = json.loads(content)
    assert isinstance(parsed, list)
    assert len(parsed) == 2
    assert parsed[0]["tool_call_id"] == "call_1"
    assert parsed[1]["tool_call_id"] == "call_2"
