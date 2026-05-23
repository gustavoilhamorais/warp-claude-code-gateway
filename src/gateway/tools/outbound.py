"""Outbound OpenAI tool-call conversion (ISL-113).

Converts internal ToolIntent objects to OpenAI-compatible format
for chat completion responses.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.tools.intent import ToolIntent


def intent_to_openai_tool_call(intent: ToolIntent) -> dict[str, object]:
    """Convert a ToolIntent to OpenAI tool_call format.

    Args:
        intent: The internal tool intent.

    Returns:
        Dict in OpenAI tool_call format.
    """
    return {
        "id": intent.tool_call_id,
        "type": "function",
        "function": {
            "name": intent.tool_name,
            "arguments": json.dumps(intent.arguments),
        },
    }


def intents_to_openai_response(
    intents: list[ToolIntent],
    *,
    model: str,
    content: str | None,
) -> dict[str, object]:
    """Convert tool intents to a full OpenAI chat completion response.

    Args:
        intents: List of tool intents to include.
        model: Model name for the response.
        content: Optional text content to include alongside tool calls.

    Returns:
        Full OpenAI chat completion response dict.
    """
    message: dict[str, object] = {"role": "assistant"}
    finish_reason = "stop"

    if content is not None:
        message["content"] = content

    if intents:
        finish_reason = "tool_calls"
        message["tool_calls"] = [
            intent_to_openai_tool_call(intent) for intent in intents
        ]

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": message,
                "finish_reason": finish_reason,
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
    }


def intent_to_sse_chunk(
    intent: ToolIntent,
    *,
    model: str,
    index: int,
) -> dict[str, object]:
    """Convert a ToolIntent to an SSE chunk for streaming.

    Args:
        intent: The tool intent to convert.
        model: Model name for the chunk.
        index: Tool call index in the response.

    Returns:
        SSE chunk dict.
    """
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": {
                    "tool_calls": [
                        {
                            "index": index,
                            "id": intent.tool_call_id,
                            "type": "function",
                            "function": {
                                "name": intent.tool_name,
                                "arguments": json.dumps(intent.arguments),
                            },
                        }
                    ]
                },
                "finish_reason": None,
            }
        ],
    }
