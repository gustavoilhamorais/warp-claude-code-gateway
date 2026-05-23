"""Captured Warp payload fixtures (ISL-87).

These represent the shapes of requests Warp sends to OpenAI-compatible endpoints.
"""

SIMPLE_CHAT = {
    "model": "claude-code",
    "messages": [{"role": "user", "content": "Hello, how are you?"}],
    "stream": False,
}

CHAT_WITH_SYSTEM = {
    "model": "claude-code",
    "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Tell me a joke."},
    ],
    "stream": False,
}

CHAT_WITH_HISTORY = {
    "model": "claude-code",
    "messages": [
        {"role": "user", "content": "What is 2+2?"},
        {"role": "assistant", "content": "4"},
        {"role": "user", "content": "And 3+3?"},
    ],
    "stream": False,
}

STREAMING_CHAT = {
    "model": "claude-code",
    "messages": [{"role": "user", "content": "Stream this"}],
    "stream": True,
}

CHAT_WITH_TOOLS = {
    "model": "claude-code",
    "messages": [{"role": "user", "content": "Run ls"}],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "bash",
                "description": "Run a bash command",
                "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}},
            },
        }
    ],
    "stream": False,
}

TOOL_RESULT_FOLLOWUP = {
    "model": "claude-code",
    "messages": [
        {"role": "user", "content": "Run ls"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "bash", "arguments": '{"cmd": "ls"}'},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "content": "file1.py\nfile2.py"},
    ],
    "stream": False,
}
