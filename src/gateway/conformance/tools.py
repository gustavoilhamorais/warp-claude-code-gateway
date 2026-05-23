"""Conformance fixtures — tools/errors (ISL-121)."""

from __future__ import annotations

TOOL_CALL_REQUEST = {
    "model": "claude-code",
    "messages": [{"role": "user", "content": "List files"}],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "bash",
                "description": "Run bash command",
                "parameters": {
                    "type": "object",
                    "properties": {"cmd": {"type": "string"}},
                },
            },
        }
    ],
}

TOOL_RESULT_REQUEST = {
    "model": "claude-code",
    "messages": [
        {"role": "user", "content": "List files"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "bash",
                        "arguments": '{"cmd": "ls"}',
                    },
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "call_1",
            "content": "file1.py\nfile2.py",
        },
    ],
}

ERROR_SHAPES = {
    "auth_missing": {
        "status_code": 401,
        "body": {"error": {"type": "authentication_error"}},
    },
    "auth_invalid": {
        "status_code": 403,
        "body": {"error": {"type": "authentication_error"}},
    },
    "invalid_request": {
        "status_code": 422,
        "body_contains": "error",
    },
}
