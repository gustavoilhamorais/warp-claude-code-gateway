"""Tests for longest-prefix match (ISL-101)."""

from gateway.compat.types import TurnMessage
from gateway.routing.prefix_match import find_best_prefix_match


class TestFindBestPrefixMatch:
    def test_exact_match(self) -> None:
        prefixes = {
            "sess-1": [
                TurnMessage(role="user", content="hello"),
                TurnMessage(role="assistant", content="hi"),
            ],
        }
        incoming = [
            TurnMessage(role="user", content="hello"),
            TurnMessage(role="assistant", content="hi"),
            TurnMessage(role="user", content="what next?"),
        ]
        result = find_best_prefix_match(incoming, prefixes)
        assert result == "sess-1"

    def test_longest_prefix_wins(self) -> None:
        prefixes = {
            "sess-short": [
                TurnMessage(role="user", content="hello"),
            ],
            "sess-long": [
                TurnMessage(role="user", content="hello"),
                TurnMessage(role="assistant", content="hi"),
            ],
        }
        incoming = [
            TurnMessage(role="user", content="hello"),
            TurnMessage(role="assistant", content="hi"),
            TurnMessage(role="user", content="more"),
        ]
        result = find_best_prefix_match(incoming, prefixes)
        assert result == "sess-long"

    def test_no_match_returns_none(self) -> None:
        prefixes = {
            "sess-1": [
                TurnMessage(role="user", content="unrelated"),
            ],
        }
        incoming = [TurnMessage(role="user", content="hello")]
        result = find_best_prefix_match(incoming, prefixes)
        assert result is None

    def test_empty_prefixes_returns_none(self) -> None:
        incoming = [TurnMessage(role="user", content="hello")]
        result = find_best_prefix_match(incoming, {})
        assert result is None

    def test_empty_incoming_returns_none(self) -> None:
        prefixes = {
            "sess-1": [TurnMessage(role="user", content="hello")],
        }
        result = find_best_prefix_match([], prefixes)
        assert result is None

    def test_prefix_longer_than_incoming_no_match(self) -> None:
        prefixes = {
            "sess-1": [
                TurnMessage(role="user", content="hello"),
                TurnMessage(role="assistant", content="hi"),
                TurnMessage(role="user", content="more"),
            ],
        }
        incoming = [TurnMessage(role="user", content="hello")]
        result = find_best_prefix_match(incoming, prefixes)
        assert result is None

    def test_multiple_equal_length_returns_first_found(self) -> None:
        """When two sessions have same-length prefix match, return either."""
        prefixes = {
            "sess-1": [TurnMessage(role="user", content="hello")],
            "sess-2": [TurnMessage(role="user", content="hello")],
        }
        incoming = [
            TurnMessage(role="user", content="hello"),
            TurnMessage(role="user", content="more"),
        ]
        result = find_best_prefix_match(incoming, prefixes)
        assert result in ("sess-1", "sess-2")

    def test_role_mismatch_no_match(self) -> None:
        prefixes = {
            "sess-1": [TurnMessage(role="assistant", content="hello")],
        }
        incoming = [TurnMessage(role="user", content="hello")]
        result = find_best_prefix_match(incoming, prefixes)
        assert result is None

    def test_content_mismatch_no_match(self) -> None:
        prefixes = {
            "sess-1": [TurnMessage(role="user", content="goodbye")],
        }
        incoming = [TurnMessage(role="user", content="hello")]
        result = find_best_prefix_match(incoming, prefixes)
        assert result is None
