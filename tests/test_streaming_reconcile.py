"""Tests for streaming reconciliation (ISL-107)."""

from __future__ import annotations

import pytest

from gateway.streaming.reconcile import StreamReconciler


class TestStreamReconcilerAccumulate:
    """Accumulate text deltas as they arrive."""

    def test_empty_initially(self) -> None:
        r = StreamReconciler()
        assert r.accumulated_text == ""

    def test_accumulates_single_delta(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        assert r.accumulated_text == "Hello"

    def test_accumulates_multiple_deltas(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        r.add_delta(" ")
        r.add_delta("world")
        assert r.accumulated_text == "Hello world"

    def test_accumulates_empty_delta(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        r.add_delta("")
        assert r.accumulated_text == "Hello"

    def test_delta_count(self) -> None:
        r = StreamReconciler()
        r.add_delta("a")
        r.add_delta("b")
        r.add_delta("c")
        assert r.delta_count == 3


class TestStreamReconcilerVerify:
    """Verify accumulated content against FinalMessage."""

    def test_verify_passes_when_content_matches(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello world")
        assert r.verify("Hello world") is True

    def test_verify_passes_with_multiple_deltas(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        r.add_delta(" ")
        r.add_delta("world")
        assert r.verify("Hello world") is True

    def test_verify_fails_when_content_differs(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello world")
        assert r.verify("Goodbye world") is False

    def test_verify_fails_on_partial_content(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        assert r.verify("Hello world") is False

    def test_verify_fails_on_extra_content(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello world!")
        assert r.verify("Hello world") is False

    def test_verify_empty_matches_empty(self) -> None:
        r = StreamReconciler()
        assert r.verify("") is True

    def test_verify_returns_false_for_none_like_empty(self) -> None:
        r = StreamReconciler()
        r.add_delta("something")
        assert r.verify("") is False


class TestStreamReconcilerReset:
    """Reset accumulated state for reuse."""

    def test_reset_clears_accumulated_text(self) -> None:
        r = StreamReconciler()
        r.add_delta("hello")
        r.reset()
        assert r.accumulated_text == ""

    def test_reset_clears_delta_count(self) -> None:
        r = StreamReconciler()
        r.add_delta("a")
        r.add_delta("b")
        r.reset()
        assert r.delta_count == 0


class TestStreamReconcilerReconcile:
    """reconcile() raises if accumulated != final, returns content if OK."""

    def test_reconcile_returns_content_on_match(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        r.add_delta(" world")
        result = r.reconcile("Hello world")
        assert result == "Hello world"

    def test_reconcile_raises_on_mismatch(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        with pytest.raises(ValueError, match="Streaming reconciliation failed"):
            r.reconcile("Goodbye")

    def test_reconcile_includes_expected_and_actual_in_error(self) -> None:
        r = StreamReconciler()
        r.add_delta("actual")
        with pytest.raises(ValueError, match="actual"):
            r.reconcile("expected")
