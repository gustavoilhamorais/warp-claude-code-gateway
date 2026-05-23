"""Tests for prefix hash module (ISL-93)."""

from gateway.compat.types import TurnMessage
from gateway.routing.prefix_hash import hash_prefix


class TestHashPrefix:
    def test_same_messages_produce_same_hash(self) -> None:
        msgs = [TurnMessage(role="user", content="hello")]
        assert hash_prefix(msgs) == hash_prefix(msgs)

    def test_different_content_produces_different_hash(self) -> None:
        m1 = [TurnMessage(role="user", content="hello")]
        m2 = [TurnMessage(role="user", content="goodbye")]
        assert hash_prefix(m1) != hash_prefix(m2)

    def test_different_role_produces_different_hash(self) -> None:
        m1 = [TurnMessage(role="user", content="hello")]
        m2 = [TurnMessage(role="assistant", content="hello")]
        assert hash_prefix(m1) != hash_prefix(m2)

    def test_order_matters(self) -> None:
        m1 = [
            TurnMessage(role="user", content="a"),
            TurnMessage(role="assistant", content="b"),
        ]
        m2 = [
            TurnMessage(role="assistant", content="b"),
            TurnMessage(role="user", content="a"),
        ]
        assert hash_prefix(m1) != hash_prefix(m2)

    def test_returns_hex_string(self) -> None:
        msgs = [TurnMessage(role="user", content="test")]
        h = hash_prefix(msgs)
        assert isinstance(h, str)
        # SHA-256 hex digest is 64 chars
        assert len(h) == 64
        int(h, 16)  # must be valid hex

    def test_empty_messages(self) -> None:
        h = hash_prefix([])
        assert isinstance(h, str)
        assert len(h) == 64

    def test_whitespace_variation_produces_different_hash(self) -> None:
        """Raw hash does NOT canonicalize; canonicalize first."""
        m1 = [TurnMessage(role="user", content="hello")]
        m2 = [TurnMessage(role="user", content="hello ")]
        assert hash_prefix(m1) != hash_prefix(m2)

    def test_with_tool_calls(self) -> None:
        msgs = [
            TurnMessage(
                role="assistant",
                tool_calls=[{"function": {"name": "bash", "arguments": "{}"}}],
            ),
        ]
        h = hash_prefix(msgs)
        assert isinstance(h, str)
        assert len(h) == 64

    def test_subset_is_different_from_full(self) -> None:
        m_full = [
            TurnMessage(role="user", content="a"),
            TurnMessage(role="assistant", content="b"),
        ]
        m_sub = [TurnMessage(role="user", content="a")]
        assert hash_prefix(m_full) != hash_prefix(m_sub)

    def test_none_content_handled(self) -> None:
        msgs = [TurnMessage(role="assistant", content=None)]
        h = hash_prefix(msgs)
        assert isinstance(h, str)
        assert len(h) == 64
