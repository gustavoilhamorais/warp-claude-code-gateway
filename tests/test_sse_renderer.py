"""Tests for SSE renderer (ISL-95)."""

from __future__ import annotations

import json

from gateway.streaming.sse import render_sse


class TestRenderSSE:
    """render_sse(chunk) -> "data: {json}\n\n" format."""

    def test_renders_simple_chunk(self) -> None:
        chunk = {"id": "1", "object": "chat.completion.chunk", "choices": []}
        result = render_sse(chunk)
        assert result.startswith("data: ")
        assert result.endswith("\n\n")

    def test_json_is_valid(self) -> None:
        chunk = {"id": "1", "content": "hello"}
        result = render_sse(chunk)
        # Strip "data: " prefix and "\n\n" suffix
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        assert parsed == chunk

    def test_preserves_all_keys(self) -> None:
        chunk = {"id": "x", "model": "claude", "created": 12345}
        result = render_sse(chunk)
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        assert parsed["id"] == "x"
        assert parsed["model"] == "claude"
        assert parsed["created"] == 12345

    def test_empty_chunk(self) -> None:
        result = render_sse({})
        assert result == "data: {}\n\n"

    def test_nested_chunk(self) -> None:
        chunk = {"choices": [{"delta": {"content": "hi"}}]}
        result = render_sse(chunk)
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        assert parsed["choices"][0]["delta"]["content"] == "hi"

    def test_chunk_with_special_characters(self) -> None:
        chunk = {"content": 'hello "world"\nnew line'}
        result = render_sse(chunk)
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        assert parsed["content"] == 'hello "world"\nnew line'


class TestRenderSSEDone:
    """render_sse for the final [DONE] marker."""

    def test_done_sentinel(self) -> None:
        from gateway.streaming.sse import render_sse_done

        result = render_sse_done()
        assert result == "data: [DONE]\n\n"


class TestRenderSSEFromEvent:
    """render_sse_event converts a gateway event to SSE format."""

    def test_text_delta_to_sse(self) -> None:
        from gateway.events.types import TextDelta
        from gateway.streaming.sse import render_sse_event

        event = TextDelta(session_id="s1", turn_id="t1", text="hello")
        result = render_sse_event(event)
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        assert parsed["choices"][0]["delta"]["content"] == "hello"

    def test_final_message_to_sse(self) -> None:
        from gateway.events.types import FinalMessage
        from gateway.streaming.sse import render_sse_event

        event = FinalMessage(session_id="s1", turn_id="t1", content="done")
        result = render_sse_event(event)
        json_str = result[len("data: ") : -len("\n\n")]
        parsed = json.loads(json_str)
        # FinalMessage has finish_reason="stop"
        assert parsed["choices"][0]["finish_reason"] == "stop"

    def test_turn_completed_returns_done(self) -> None:
        from gateway.events.types import TurnCompleted
        from gateway.streaming.sse import render_sse_event

        event = TurnCompleted(session_id="s1", turn_id="t1")
        result = render_sse_event(event)
        assert result == "data: [DONE]\n\n"
