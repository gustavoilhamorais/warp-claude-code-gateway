"""Tests for message canonicalization (ISL-96)."""

from gateway.compat.types import TurnMessage
from gateway.routing.canonicalize import canonicalize_messages


class TestCanonicalizeMessages:
    def test_strips_leading_trailing_whitespace(self) -> None:
        msgs = [TurnMessage(role="user", content="  hello  ")]
        result = canonicalize_messages(msgs)
        assert result[0].content == "hello"

    def test_normalizes_internal_whitespace(self) -> None:
        msgs = [TurnMessage(role="user", content="hello   world")]
        result = canonicalize_messages(msgs)
        assert result[0].content == "hello world"

    def test_normalizes_role_to_lowercase(self) -> None:
        msgs = [TurnMessage(role="USER", content="hi")]
        result = canonicalize_messages(msgs)
        assert result[0].role == "user"

    def test_mixed_case_role(self) -> None:
        msgs = [TurnMessage(role="Assistant", content="hi")]
        result = canonicalize_messages(msgs)
        assert result[0].role == "assistant"

    def test_sorts_tool_calls_by_function_name(self) -> None:
        tool_calls = [
            {"function": {"name": "z_tool", "arguments": "{}"}},
            {"function": {"name": "a_tool", "arguments": "{}"}},
        ]
        msgs = [TurnMessage(role="assistant", tool_calls=tool_calls)]
        result = canonicalize_messages(msgs)
        assert result[0].tool_calls is not None
        names = [
            tc["function"]["name"]  # type: ignore[index]
            for tc in result[0].tool_calls
        ]
        assert names == ["a_tool", "z_tool"]

    def test_none_content_stays_none(self) -> None:
        msgs = [TurnMessage(role="assistant", content=None)]
        result = canonicalize_messages(msgs)
        assert result[0].content is None

    def test_empty_content_stays_empty(self) -> None:
        msgs = [TurnMessage(role="user", content="")]
        result = canonicalize_messages(msgs)
        assert result[0].content == ""

    def test_preserves_message_count(self) -> None:
        msgs = [
            TurnMessage(role="user", content="a"),
            TurnMessage(role="assistant", content="b"),
            TurnMessage(role="user", content="c"),
        ]
        result = canonicalize_messages(msgs)
        assert len(result) == 3

    def test_does_not_mutate_original(self) -> None:
        msgs = [TurnMessage(role="USER", content="  hi  ")]
        canonicalize_messages(msgs)
        assert msgs[0].role == "USER"
        assert msgs[0].content == "  hi  "

    def test_tool_calls_without_function_key_unchanged(self) -> None:
        tool_calls: list[dict[str, object]] = [
            {"id": "1", "type": "function"},
        ]
        msgs = [TurnMessage(role="assistant", tool_calls=tool_calls)]
        result = canonicalize_messages(msgs)
        assert result[0].tool_calls == tool_calls

    def test_preserves_tool_call_id(self) -> None:
        msgs = [TurnMessage(role="tool", content="result", tool_call_id="tc_1")]
        result = canonicalize_messages(msgs)
        assert result[0].tool_call_id == "tc_1"

    def test_idempotent(self) -> None:
        msgs = [TurnMessage(role="USER", content="  hello   world  ")]
        r1 = canonicalize_messages(msgs)
        r2 = canonicalize_messages(r1)
        assert r1[0].role == r2[0].role
        assert r1[0].content == r2[0].content
