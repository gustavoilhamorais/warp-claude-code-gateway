"""Extended tests for transport selection policy (ISL-108)."""

from __future__ import annotations

import pytest

from gateway.transport.policy import select_transport


class TestPrioritySelection:
    def test_all_transports_available_picks_channel(self) -> None:
        assert select_transport(["channel", "pty", "tmux", "null"], preference=None) == "channel"

    def test_missing_channel_picks_pty(self) -> None:
        assert select_transport(["pty", "tmux", "null"], preference=None) == "pty"

    def test_missing_channel_and_pty_picks_tmux(self) -> None:
        assert select_transport(["tmux", "null"], preference=None) == "tmux"

    def test_only_null_picks_null(self) -> None:
        assert select_transport(["null"], preference=None) == "null"

    def test_reverse_order_still_picks_channel(self) -> None:
        assert select_transport(["null", "tmux", "pty", "channel"], preference=None) == "channel"

    def test_scrambled_order_respects_priority(self) -> None:
        assert select_transport(["tmux", "null", "pty"], preference=None) == "pty"

    def test_single_transport_available(self) -> None:
        assert select_transport(["tmux"], preference=None) == "tmux"


class TestPreferenceOverride:
    def test_preference_tmux_overrides_channel(self) -> None:
        assert select_transport(["channel", "pty", "tmux", "null"], preference="tmux") == "tmux"

    def test_preference_pty_overrides_channel(self) -> None:
        assert select_transport(["channel", "pty", "tmux", "null"], preference="pty") == "pty"

    def test_preference_null_overrides_higher_priority(self) -> None:
        assert select_transport(["channel", "pty", "tmux", "null"], preference="null") == "null"

    def test_preference_channel_is_identity(self) -> None:
        assert select_transport(["channel", "pty"], preference="channel") == "channel"


class TestPreferenceFallback:
    def test_preference_unavailable_falls_back_to_priority(self) -> None:
        assert select_transport(["pty", "null"], preference="channel") == "pty"

    def test_preference_unavailable_with_multiple_options(self) -> None:
        assert select_transport(["tmux", "null"], preference="pty") == "tmux"

    def test_preference_unavailable_only_null_left(self) -> None:
        assert select_transport(["null"], preference="channel") == "null"


class TestEdgeCases:
    def test_empty_list_raises_value_error(self) -> None:
        with pytest.raises(ValueError, match="No transports available"):
            select_transport([], preference=None)

    def test_all_unknown_transports_raises(self) -> None:
        with pytest.raises(ValueError, match="No known transports"):
            select_transport(["foo", "bar", "baz"], preference=None)

    def test_unknown_transports_ignored_picks_known(self) -> None:
        assert select_transport(["unknown", "pty", "bogus"], preference=None) == "pty"

    def test_unknown_transports_with_null_fallback(self) -> None:
        assert select_transport(["weird", "null", "wacky"], preference=None) == "null"

    def test_duplicate_entries_deduplicated(self) -> None:
        assert select_transport(["pty", "pty", "pty", "null"], preference=None) == "pty"

    def test_duplicate_channel_entries(self) -> None:
        assert select_transport(["channel", "channel", "pty"], preference=None) == "channel"

    def test_preference_on_unknown_transport_falls_back(self) -> None:
        """Preference for an unknown transport is ignored; priority wins."""
        assert select_transport(["pty", "null"], preference="unknown") == "pty"

    def test_preference_for_unknown_with_only_known_available(self) -> None:
        assert select_transport(["channel", "pty"], preference="bogus") == "channel"

    def test_null_as_last_resort(self) -> None:
        assert select_transport(["null", "unknown"], preference=None) == "null"

    def test_all_known_transports_in_random_order(self) -> None:
        assert select_transport(["tmux", "channel", "null", "pty"], preference=None) == "channel"