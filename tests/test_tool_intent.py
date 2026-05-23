"""Tests for tool intent schema, parser, and validator (ISL-115)."""

from __future__ import annotations

import json


def test_tool_intent_dataclass_fields():
    from gateway.tools.intent import ToolIntent

    intent = ToolIntent(
        tool_call_id="tc-1",
        tool_name="read_file",
        arguments={"path": "/tmp/test.txt"},
    )
    assert intent.tool_call_id == "tc-1"
    assert intent.tool_name == "read_file"
    assert intent.arguments == {"path": "/tmp/test.txt"}


def test_parse_single_tool_call():
    from gateway.tools.intent import ToolIntent, parse_tool_calls

    raw_output = json.dumps({
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "read_file",
                    "arguments": json.dumps({"path": "/tmp/test.txt"}),
                },
            }
        ]
    })
    intents = parse_tool_calls(raw_output)
    assert len(intents) == 1
    assert isinstance(intents[0], ToolIntent)
    assert intents[0].tool_call_id == "call_1"
    assert intents[0].tool_name == "read_file"
    assert intents[0].arguments == {"path": "/tmp/test.txt"}


def test_parse_multiple_tool_calls():
    from gateway.tools.intent import parse_tool_calls

    raw_output = json.dumps({
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "read_file",
                    "arguments": json.dumps({"path": "/a.txt"}),
                },
            },
            {
                "id": "call_2",
                "type": "function",
                "function": {
                    "name": "write_file",
                    "arguments": json.dumps({"path": "/b.txt", "content": "hi"}),
                },
            },
        ]
    })
    intents = parse_tool_calls(raw_output)
    assert len(intents) == 2
    assert intents[0].tool_name == "read_file"
    assert intents[1].tool_name == "write_file"


def test_parse_no_tool_calls_returns_empty():
    from gateway.tools.intent import parse_tool_calls

    assert parse_tool_calls("{}") == []
    assert parse_tool_calls('{"content": "hello"}') == []


def test_parse_invalid_json_returns_empty():
    from gateway.tools.intent import parse_tool_calls

    assert parse_tool_calls("not json at all") == []


def test_parse_tool_call_from_dict():
    from gateway.tools.intent import ToolIntent, parse_tool_call_from_dict

    tc_dict: dict[str, object] = {
        "id": "call_x",
        "type": "function",
        "function": {
            "name": "bash",
            "arguments": json.dumps({"cmd": "ls"}),
        },
    }
    intent = parse_tool_call_from_dict(tc_dict)
    assert isinstance(intent, ToolIntent)
    assert intent.tool_name == "bash"
    assert intent.arguments == {"cmd": "ls"}


def test_validate_intent_against_schema():
    from gateway.tools.intent import ToolIntent, validate_intent

    schema: dict[str, object] = {
        "name": "read_file",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
            },
            "required": ["path"],
        },
    }
    intent = ToolIntent(
        tool_call_id="tc-1",
        tool_name="read_file",
        arguments={"path": "/test.txt"},
    )
    assert validate_intent(intent, schema) is True


def test_validate_intent_missing_required_field():
    from gateway.tools.intent import ToolIntent, validate_intent

    schema: dict[str, object] = {
        "name": "read_file",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
            },
            "required": ["path"],
        },
    }
    intent = ToolIntent(
        tool_call_id="tc-1",
        tool_name="read_file",
        arguments={},
    )
    assert validate_intent(intent, schema) is False


def test_validate_intent_name_mismatch():
    from gateway.tools.intent import ToolIntent, validate_intent

    schema: dict[str, object] = {
        "name": "read_file",
        "parameters": {"type": "object", "properties": {}},
    }
    intent = ToolIntent(
        tool_call_id="tc-1",
        tool_name="write_file",
        arguments={},
    )
    assert validate_intent(intent, schema) is False


def test_validate_intent_no_schema_passes():
    from gateway.tools.intent import ToolIntent, validate_intent

    intent = ToolIntent(
        tool_call_id="tc-1",
        tool_name="custom_tool",
        arguments={"anything": True},
    )
    # None schema means no validation constraints
    assert validate_intent(intent, None) is True
