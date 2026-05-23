"""Tests for outbound OpenAI tool-call conversion (ISL-113)."""

from __future__ import annotations

import json


def test_intent_to_openai_tool_call():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.outbound import intent_to_openai_tool_call

    intent = ToolIntent(
        tool_call_id="call_1",
        tool_name="read_file",
        arguments={"path": "/tmp/test.txt"},
    )
    result = intent_to_openai_tool_call(intent)
    assert result["id"] == "call_1"
    assert result["type"] == "function"
    func = result["function"]
    assert isinstance(func, dict)
    assert func["name"] == "read_file"
    parsed_args = json.loads(str(func["arguments"]))
    assert parsed_args == {"path": "/tmp/test.txt"}


def test_intents_to_openai_response():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.outbound import intents_to_openai_response

    intents = [
        ToolIntent(
            tool_call_id="call_1",
            tool_name="read_file",
            arguments={"path": "/a.txt"},
        ),
    ]
    response = intents_to_openai_response(
        intents,
        model="claude-code",
        content=None,
    )
    assert response["object"] == "chat.completion"
    choices = response["choices"]
    assert isinstance(choices, list)
    assert len(choices) == 1
    choice = choices[0]
    assert isinstance(choice, dict)
    assert choice["finish_reason"] == "tool_calls"
    msg = choice["message"]
    assert isinstance(msg, dict)
    assert "tool_calls" in msg


def test_intents_to_openai_response_with_content():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.outbound import intents_to_openai_response

    intents = [
        ToolIntent(tool_call_id="call_1", tool_name="bash", arguments={}),
    ]
    response = intents_to_openai_response(
        intents,
        model="claude-code",
        content="Thinking...",
    )
    choices = response["choices"]
    assert isinstance(choices, list)
    msg = choices[0]
    assert isinstance(msg, dict)
    message = msg["message"]
    assert isinstance(message, dict)
    assert message["content"] == "Thinking..."


def test_intents_to_openai_response_empty_intents():
    from gateway.tools.outbound import intents_to_openai_response

    response = intents_to_openai_response(
        [],
        model="claude-code",
        content="Hello world",
    )
    choices = response["choices"]
    assert isinstance(choices, list)
    choice = choices[0]
    assert isinstance(choice, dict)
    assert choice["finish_reason"] == "stop"
    msg = choice["message"]
    assert isinstance(msg, dict)
    assert "tool_calls" not in msg


def test_intent_to_sse_chunk():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.outbound import intent_to_sse_chunk

    intent = ToolIntent(
        tool_call_id="call_1",
        tool_name="read_file",
        arguments={"path": "/test.txt"},
    )
    chunk = intent_to_sse_chunk(intent, model="claude-code", index=0)
    assert chunk["object"] == "chat.completion.chunk"
    choices = chunk["choices"]
    assert isinstance(choices, list)
    delta = choices[0]
    assert isinstance(delta, dict)
    inner = delta["delta"]
    assert isinstance(inner, dict)
    assert "tool_calls" in inner
