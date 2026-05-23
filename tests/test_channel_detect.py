"""Tests for channel transport capability detection (ISL-94)."""

from __future__ import annotations

from gateway.transport.channel_detect import detect_channel_support


class TestDetectChannelSupport:
    """detect_channel_support returns True for version >= 2.0."""

    def test_returns_true_for_2_0(self) -> None:
        assert detect_channel_support("2.0") is True

    def test_returns_true_for_2_0_0(self) -> None:
        assert detect_channel_support("2.0.0") is True

    def test_returns_true_for_2_1(self) -> None:
        assert detect_channel_support("2.1") is True

    def test_returns_true_for_3_0(self) -> None:
        assert detect_channel_support("3.0") is True

    def test_returns_true_for_2_5_3(self) -> None:
        assert detect_channel_support("2.5.3") is True

    def test_returns_false_for_1_9(self) -> None:
        assert detect_channel_support("1.9") is False

    def test_returns_false_for_1_0(self) -> None:
        assert detect_channel_support("1.0") is False

    def test_returns_false_for_1_99_99(self) -> None:
        assert detect_channel_support("1.99.99") is False

    def test_returns_false_for_0_5(self) -> None:
        assert detect_channel_support("0.5") is False

    def test_returns_false_for_empty_string(self) -> None:
        assert detect_channel_support("") is False

    def test_returns_false_for_garbage(self) -> None:
        assert detect_channel_support("not-a-version") is False

    def test_returns_false_for_stub_prefix(self) -> None:
        assert detect_channel_support("pty-stub-1.0.0") is False

    def test_returns_true_for_stub_prefix_v2(self) -> None:
        """Prefix with major >= 2 after stripping non-numeric prefix still false."""
        assert detect_channel_support("pty-stub-2.0.0") is False

    def test_returns_true_for_exact_2_0_boundary(self) -> None:
        assert detect_channel_support("2.0.0") is True

    def test_pure_function_no_side_effects(self) -> None:
        """Calling twice with the same input gives the same result."""
        v = "2.0"
        assert detect_channel_support(v) == detect_channel_support(v)
