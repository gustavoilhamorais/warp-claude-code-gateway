"""SSE (Server-Sent Events) renderer (ISL-95).

Renders events in the SSE wire format expected by OpenAI-compatible clients:
  data: {json}\n\n
  data: [DONE]\n\n
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from gateway.events.types import FinalMessage, TextDelta, TurnCompleted

if TYPE_CHECKING:
    from gateway.events.types import BaseEvent

_DONE_SENTINEL = "data: [DONE]\n\n"


def render_sse(chunk: dict[str, object]) -> str:
    """Render a chunk dict as an SSE data line."""
    return f"data: {json.dumps(chunk)}\n\n"


def render_sse_done() -> str:
    """Return the SSE [DONE] sentinel."""
    return _DONE_SENTINEL


def render_sse_event(event: BaseEvent) -> str:
    """Convert a gateway event into an SSE-formatted string.

    TextDelta events produce a streaming chunk with delta content.
    FinalMessage events produce a chunk with finish_reason="stop".
    TurnCompleted events produce the [DONE] sentinel.
    """
    if isinstance(event, TurnCompleted):
        return _DONE_SENTINEL

    if isinstance(event, TextDelta):
        chunk: dict[str, object] = {
            "id": event.turn_id,
            "object": "chat.completion.chunk",
            "choices": [
                {
                    "index": 0,
                    "delta": {"content": event.text},
                    "finish_reason": None,
                }
            ],
        }
        return render_sse(chunk)

    if isinstance(event, FinalMessage):
        delta: dict[str, object] = {}
        if event.content:
            delta["content"] = event.content
        chunk = {
            "id": event.turn_id,
            "object": "chat.completion.chunk",
            "choices": [
                {
                    "index": 0,
                    "delta": delta,
                    "finish_reason": "stop",
                }
            ],
        }
        return render_sse(chunk)

    # Fallback: render as generic event
    chunk = {
        "id": event.turn_id,
        "object": "chat.completion.chunk",
        "event_type": event.event_type,
    }
    return render_sse(chunk)
