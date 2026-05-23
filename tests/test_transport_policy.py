"""Tests for transport selection policy (ISL-108)."""

from __future__ import annotations

import pytest

from gateway.transport.policy import select_transport


class TestSelectTransportPriority:
    """Priority order: channel > pty > tmux > null."""

    def test_selects_channel_when_all_available(self) -> None:
        available = ["null", "tmux", "pty", "channel"]
        assert select_transport(available, preference=None) == "channel"

    def test_selects_pty_when_no_channel(self) -> None:
        available = ["null", "tmux", "pty"]
        assert select_transport(available, preference=None) == "pty"

    def test_selects_tmux_when_no_channel_or_pty(self) -> None:
        available = ["null", "tmux"]
        assert select_transport(available, preference=None) == "tmux"

    def test_selects_null_as_fallback(self) -> None:
        available = ["null"]
        assert select_transport(available, preference=None) == "null"

    def test_priority_regardless_of_order(self) -> None:
        available = ["tmux", "null", "channel", "pty"]
        assert select_transport(available, preference=None) == "channel"


class TestSelectTransportPreference:
    def test_preference_overrides_priority(self) -> None:
        available = ["channel", "pty", "tmux", "null"]
        assert select_transport(available, preference="tmux") == "tmux"

    def test_preference_pty_selected(self) -> None:
        available = ["channel", "pty", "tmux", "null"]
        assert select_transport(available, preference="pty") == "pty"

    def test_preference_null_selected(self) -> None:
        available = ["channel", "pty", "null"]
        assert select_transport(available, preference="null") == "null"

    def test_preference_not_available_falls_back_to_priority(self) -> None:
        available = ["pty", "null"]
        assert select_transport(available, preference="channel") == "pty"

    def test_preference_channel_when_available(self) -> None:
        available = ["channel", "pty"]
        assert select_transport(available, preference="channel") == "channel"


class TestSelectTransportEdgeCases:
    def test_empty_list_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="No transports available"):
            select_transport([], preference=None)

    def test_unknown_transport_ignored(self) -> None:
        available = ["unknown", "null"]
        assert select_transport(available, preference=None) == "null"

    def test_only_unknown_transports_raises(self) -> None:
        with pytest.raises(ValueError, match="No known transports"):
            select_transport(["foo", "bar"], preference=None)

    def test_duplicates_handled(self) -> None:
        available = ["pty", "pty", "null"]
        assert select_transport(available, preference=None) == "pty"

    def test_preference_none_string_ignored(self) -> None:
        """Explicit None preference falls through to priority."""
        available = ["pty", "null"]
        assert select_transport(available, preference=None) == "pty"
