from __future__ import annotations

import time
import uuid
from typing import TYPE_CHECKING

from gateway.compat.types import CompletedTurn, TurnInput, TurnMessage
from gateway.events.types import (
    TextDelta,
    ToolCallIntention,
    TurnCompleted,
    TurnFailed,
)

if TYPE_CHECKING:
    from gateway.events.types import BaseEvent


def openai_to_turn(
    *,
    messages: list[dict[str, object]],
    model: str,
    tools: list[dict[str, object]] | None = None,
    **extra: object,
) -> TurnInput:
    parsed: list[TurnMessage] = []
    for msg in messages:
        role = str(msg.get("role", "user"))
        content = msg.get("content")
        parsed.append(
            TurnMessage(
                role=role,
                content=str(content) if content is not None else None,
                tool_call_id=str(msg["tool_call_id"])
                if "tool_call_id" in msg
                else None,
            )
        )
    return TurnInput(
        model=model,
        messages=parsed,
        tools=tools,
        extra=dict(extra),
    )


def turn_to_completion(turn: CompletedTurn) -> dict[str, object]:
    message: dict[str, object] = {"role": "assistant"}
    finish_reason = "stop"

    if turn.content is not None:
        message["content"] = turn.content

    if turn.tool_calls:
        finish_reason = "tool_calls"
        message["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function_name,
                    "arguments": tc.arguments,
                },
            }
            for tc in turn.tool_calls
        ]

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": turn.model,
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


def event_to_sse_chunk(
    event: BaseEvent, *, model: str
) -> dict[str, object] | None:
    chunk_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
    created = int(time.time())

    if isinstance(event, TextDelta):
        return {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": event.text},
                    "finish_reason": None,
                }
            ],
        }

    if isinstance(event, ToolCallIntention):
        return {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {
                        "tool_calls": [
                            {
                                "index": 0,
                                "type": "function",
                                "function": {
                                    "name": event.tool_name,
                                    "arguments": "",
                                },
                            }
                        ]
                    },
                    "finish_reason": None,
                }
            ],
        }

    if isinstance(event, (TurnCompleted, TurnFailed)):
        reason = "stop" if isinstance(event, TurnCompleted) else "error"
        return {
            "id": chunk_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {},
                    "finish_reason": reason,
                }
            ],
        }

    return None


def openai_to_internal_tool_call(
    tc: dict[str, object],
) -> dict[str, object]:
    raw_func = tc.get("function")
    func = dict[str, object](raw_func) if isinstance(raw_func, dict) else {}  # type: ignore[arg-type]
    return {
        "tool_call_id": tc.get("id", ""),
        "tool_name": str(func.get("name", "")),
        "arguments": str(func.get("arguments", "{}")),
    }


def internal_to_openai_tool_call(
    tc: dict[str, object],
) -> dict[str, object]:
    return {
        "id": str(tc.get("tool_call_id", "")),
        "type": "function",
        "function": {
            "name": str(tc.get("tool_name", "")),
            "arguments": str(tc.get("arguments", "{}")),
        },
    }
