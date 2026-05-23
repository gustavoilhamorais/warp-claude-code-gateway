"""Conformance fixtures — basic protocol (ISL-120)."""

from __future__ import annotations

BASIC_CHAT_REQUEST = {
    "model": "claude-code",
    "messages": [{"role": "user", "content": "Hello"}],
}

BASIC_EXPECTED_RESPONSE_SHAPE = {
    "id": str,
    "object": "chat.completion",
    "model": str,
    "choices": list,
    "usage": dict,
}

SYSTEM_MESSAGE_REQUEST = {
    "model": "claude-code",
    "messages": [
        {"role": "system", "content": "Be concise"},
        {"role": "user", "content": "What is 2+2?"},
    ],
}

MULTI_TURN_REQUEST = {
    "model": "claude-code",
    "messages": [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
        {"role": "user", "content": "How are you?"},
    ],
}


def validate_completion_shape(response: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if response.get("object") != "chat.completion":
        errors.append("object must be 'chat.completion'")
    if "id" not in response:
        errors.append("missing 'id'")
    if "choices" not in response:
        errors.append("missing 'choices'")
    if "usage" not in response:
        errors.append("missing 'usage'")
    return errors
