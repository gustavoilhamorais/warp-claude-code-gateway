"""Tests for OpenAI compatibility mappers (ISL-71 acceptance criteria)."""

import ast
import inspect


def test_no_fastapi_starlette_imports():
    import gateway.compat.mappers
    import gateway.compat.types

    for mod in (gateway.compat.mappers, gateway.compat.types):
        source = inspect.getsource(mod)
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "fastapi" not in alias.name.lower()
                    assert "starlette" not in alias.name.lower()
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert "fastapi" not in node.module.lower()
                assert "starlette" not in node.module.lower()


def test_openai_to_turn_basic():
    from gateway.compat.mappers import openai_to_turn

    result = openai_to_turn(
        messages=[
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"},
        ],
        model="claude-code",
    )
    assert result.model == "claude-code"
    assert len(result.messages) == 2
    assert result.messages[0].role == "system"
    assert result.messages[1].role == "user"
    assert result.messages[1].content == "Hello"


def test_openai_to_turn_handles_all_roles():
    from gateway.compat.mappers import openai_to_turn

    messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "usr"},
        {"role": "assistant", "content": "ast"},
        {"role": "tool", "content": "result", "tool_call_id": "tc1"},
    ]
    result = openai_to_turn(messages=messages, model="m")
    assert len(result.messages) == 4
    roles = [m.role for m in result.messages]
    assert roles == ["system", "user", "assistant", "tool"]


def test_openai_to_turn_tolerates_extra_fields():
    from gateway.compat.mappers import openai_to_turn

    result = openai_to_turn(
        messages=[
            {"role": "user", "content": "hi", "extra_field": "ignored"},
        ],
        model="m",
        temperature=0.5,
    )
    assert len(result.messages) == 1


def test_openai_to_turn_with_tools():
    from gateway.compat.mappers import openai_to_turn

    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "parameters": {"type": "object"},
            },
        }
    ]
    result = openai_to_turn(
        messages=[{"role": "user", "content": "weather?"}],
        model="m",
        tools=tools,
    )
    assert result.tools is not None
    assert len(result.tools) == 1


def test_turn_to_completion():
    from gateway.compat.mappers import turn_to_completion
    from gateway.compat.types import CompletedTurn

    turn = CompletedTurn(
        turn_id="t1",
        model="claude-code",
        content="Hello there",
    )
    result = turn_to_completion(turn)
    assert result["object"] == "chat.completion"
    assert result["model"] == "claude-code"
    assert result["choices"][0]["message"]["content"] == "Hello there"
    assert result["choices"][0]["message"]["role"] == "assistant"
    assert result["choices"][0]["finish_reason"] == "stop"
    assert "usage" in result
    assert "id" in result


def test_turn_to_completion_with_tool_calls():
    from gateway.compat.mappers import turn_to_completion
    from gateway.compat.types import CompletedTurn, ToolCallOutput

    turn = CompletedTurn(
        turn_id="t1",
        model="m",
        content=None,
        tool_calls=[
            ToolCallOutput(
                id="tc1",
                function_name="bash",
                arguments='{"cmd": "ls"}',
            )
        ],
    )
    result = turn_to_completion(turn)
    tc = result["choices"][0]["message"]["tool_calls"]
    assert len(tc) == 1
    assert tc[0]["function"]["name"] == "bash"
    assert result["choices"][0]["finish_reason"] == "tool_calls"


def test_event_to_sse_chunk_text_delta():
    from gateway.compat.mappers import event_to_sse_chunk
    from gateway.events.types import TextDelta

    event = TextDelta(session_id="s1", turn_id="t1", text="hi")
    chunk = event_to_sse_chunk(event, model="m")
    assert chunk is not None
    assert chunk["object"] == "chat.completion.chunk"
    delta = chunk["choices"][0]["delta"]
    assert delta["content"] == "hi"


def test_event_to_sse_chunk_turn_completed():
    from gateway.compat.mappers import event_to_sse_chunk
    from gateway.events.types import TurnCompleted

    event = TurnCompleted(session_id="s1", turn_id="t1")
    chunk = event_to_sse_chunk(event, model="m")
    assert chunk is not None
    assert chunk["choices"][0]["finish_reason"] == "stop"


def test_event_to_sse_chunk_irrelevant_event():
    from gateway.compat.mappers import event_to_sse_chunk
    from gateway.events.types import SessionStarted

    event = SessionStarted(session_id="s1")
    chunk = event_to_sse_chunk(event, model="m")
    assert chunk is None


def test_tool_call_roundtrip():
    from gateway.compat.mappers import (
        internal_to_openai_tool_call,
        openai_to_internal_tool_call,
    )

    openai_tc = {
        "id": "call_123",
        "type": "function",
        "function": {"name": "bash", "arguments": '{"cmd": "ls"}'},
    }
    internal = openai_to_internal_tool_call(openai_tc)
    assert internal["tool_name"] == "bash"
    assert internal["tool_call_id"] == "call_123"

    back = internal_to_openai_tool_call(internal)
    assert back["id"] == "call_123"
    assert back["function"]["name"] == "bash"
    assert back["function"]["arguments"] == '{"cmd": "ls"}'
