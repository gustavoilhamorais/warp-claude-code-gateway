"""Extended tests for streaming reconciliation (ISL-107)."""

from __future__ import annotations

import pytest

from gateway.streaming.reconcile import StreamReconciler


class TestBasicAccumulation:
    """Basic delta accumulation behaviour."""

    def test_single_delta_accumulates_text(self) -> None:
        r = StreamReconciler()
        r.add_delta("abc")
        assert r.accumulated_text == "abc"

    def test_multiple_deltas_concatenate(self) -> None:
        r = StreamReconciler()
        r.add_delta("one")
        r.add_delta(" two")
        r.add_delta(" three")
        assert r.accumulated_text == "one two three"

    def test_delta_count_increments_per_add(self) -> None:
        r = StreamReconciler()
        assert r.delta_count == 0
        r.add_delta("x")
        assert r.delta_count == 1
        r.add_delta("y")
        assert r.delta_count == 2


class TestVerifyMatchAndMismatch:
    """verify() returns True only on exact match."""

    def test_verify_exact_match_returns_true(self) -> None:
        r = StreamReconciler()
        r.add_delta("foo")
        r.add_delta("bar")
        assert r.verify("foobar") is True

    def test_verify_mismatch_returns_false(self) -> None:
        r = StreamReconciler()
        r.add_delta("foo")
        assert r.verify("baz") is False

    def test_verify_trailing_whitespace_mismatch(self) -> None:
        r = StreamReconciler()
        r.add_delta("hello")
        assert r.verify("hello ") is False

    def test_verify_case_sensitive_mismatch(self) -> None:
        r = StreamReconciler()
        r.add_delta("Hello")
        assert r.verify("hello") is False


class TestReconcileSuccessAndFailure:
    """reconcile() returns content on success, raises ValueError otherwise."""

    def test_reconcile_success_returns_final_content(self) -> None:
        r = StreamReconciler()
        r.add_delta("chunk1")
        r.add_delta("chunk2")
        assert r.reconcile("chunk1chunk2") == "chunk1chunk2"

    def test_reconcile_failure_raises_value_error(self) -> None:
        r = StreamReconciler()
        r.add_delta("got")
        with pytest.raises(ValueError, match="Streaming reconciliation failed"):
            r.reconcile("want")

    def test_reconcile_error_contains_accumulated_and_expected(self) -> None:
        r = StreamReconciler()
        r.add_delta("got-this")
        with pytest.raises(ValueError, match="accumulated='got-this'") as exc_info:
            r.reconcile("want-this")
        assert "want-this" in str(exc_info.value)

    def test_reconcile_empty_to_nonempty_raises(self) -> None:
        r = StreamReconciler()
        with pytest.raises(ValueError):
            r.reconcile("something")


class TestResetClearsState:
    """reset() clears all accumulated state."""

    def test_reset_clears_accumulated_text(self) -> None:
        r = StreamReconciler()
        r.add_delta("data")
        r.reset()
        assert r.accumulated_text == ""

    def test_reset_clears_delta_count(self) -> None:
        r = StreamReconciler()
        r.add_delta("a")
        r.add_delta("b")
        r.reset()
        assert r.delta_count == 0

    def test_reconcile_after_reset_works(self) -> None:
        r = StreamReconciler()
        r.add_delta("old")
        r.reset()
        r.add_delta("new")
        assert r.reconcile("new") == "new"

    def test_verify_after_reset_matches_empty(self) -> None:
        r = StreamReconciler()
        r.add_delta("stale")
        r.reset()
        assert r.verify("") is True


class TestEmptyDeltas:
    """Empty string deltas are counted but add no text."""

    def test_empty_delta_increments_count(self) -> None:
        r = StreamReconciler()
        r.add_delta("")
        assert r.delta_count == 1
        assert r.accumulated_text == ""

    def test_mixed_empty_and_nonempty_deltas(self) -> None:
        r = StreamReconciler()
        r.add_delta("a")
        r.add_delta("")
        r.add_delta("b")
        assert r.accumulated_text == "ab"
        assert r.delta_count == 3

    def test_only_empty_deltas_verify_against_empty(self) -> None:
        r = StreamReconciler()
        r.add_delta("")
        r.add_delta("")
        assert r.verify("") is True

    def test_only_empty_deltas_reject_nonempty_final(self) -> None:
        r = StreamReconciler()
        r.add_delta("")
        assert r.verify("x") is False


class TestUnicodeText:
    """Unicode deltas accumulate and reconcile correctly."""

    def test_unicode_accumulation(self) -> None:
        r = StreamReconciler()
        r.add_delta("こんにちは")
        r.add_delta("世界")
        assert r.accumulated_text == "こんにちは世界"

    def test_unicode_verify_match(self) -> None:
        r = StreamReconciler()
        r.add_delta("🔥")
        r.add_delta("💧")
        assert r.verify("🔥💧") is True

    def test_unicode_reconcile_success(self) -> None:
        r = StreamReconciler()
        r.add_delta("café")
        assert r.reconcile("café") == "café"

    def test_unicode_reconcile_mismatch(self) -> None:
        r = StreamReconciler()
        r.add_delta("café")
        with pytest.raises(ValueError):
            r.reconcile("cafe")

    def test_emoji_multi_delta(self) -> None:
        r = StreamReconciler()
        chunks = ["🎉", "🎊", "✨"]
        for c in chunks:
            r.add_delta(c)
        assert r.reconcile("🎉🎊✨") == "🎉🎊✨"


class TestLargeAccumulation:
    """Large-volume deltas accumulate without error."""

    def test_many_small_deltas(self) -> None:
        r = StreamReconciler()
        n = 1000
        for _i in range(n):
            r.add_delta("x")
        assert r.delta_count == n
        assert r.accumulated_text == "x" * n

    def test_large_single_delta(self) -> None:
        r = StreamReconciler()
        big = "a" * 100_000
        r.add_delta(big)
        assert r.verify(big) is True

    def test_many_deltas_reconcile(self) -> None:
        r = StreamReconciler()
        parts = [f"part{i}_" for i in range(500)]
        for p in parts:
            r.add_delta(p)
        expected = "".join(parts)
        assert r.reconcile(expected) == expected

    def test_reconcile_after_large_accumulation_mismatch(self) -> None:
        r = StreamReconciler()
        for i in range(100):
            r.add_delta(f"line{i}\n")
        with pytest.raises(ValueError, match="Streaming reconciliation failed"):
            r.reconcile("wrong content")


class TestIncrementalVerification:
    """Interleaved add_delta / verify calls."""

    def test_incremental_verify_builds_up(self) -> None:
        r = StreamReconciler()
        r.add_delta("ab")
        assert r.verify("ab") is True
        r.add_delta("cd")
        assert r.verify("abcd") is True
        assert r.verify("ab") is False

    def test_incremental_verify_with_intermediate_reset(self) -> None:
        r = StreamReconciler()
        r.add_delta("v1")
        assert r.verify("v1") is True
        r.reset()
        r.add_delta("v2")
        assert r.verify("v2") is True
        assert r.verify("v1") is False

    def test_incremental_reconcile_after_each_delta(self) -> None:
        r = StreamReconciler()
        r.add_delta("a")
        assert r.reconcile("a") == "a"
        r.reset()
        r.add_delta("b")
        r.add_delta("c")
        assert r.reconcile("bc") == "bc"