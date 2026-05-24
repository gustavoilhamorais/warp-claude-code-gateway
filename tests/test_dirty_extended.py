"""Extended tests for dirty-state enforcement (ISL-105).

Complements tests/test_dirty_state.py with additional edge cases and
coverage for mark_dirty, reset_dirty, enforce_not_dirty, and DirtySessionError.
"""

import pytest

from gateway.domain.session import Session, SessionState
from gateway.routing.dirty import (
    DirtySessionError,
    enforce_not_dirty,
    mark_dirty,
    reset_dirty,
)


def _session(
    sid: str = "s1",
    state: SessionState = SessionState.READY,
    dirty_reason: str | None = None,
) -> Session:
    return Session(
        id=sid,
        state=state,
        working_dir="/tmp",
        model_id="m",
        permission_mode="default",
        dirty_reason=dirty_reason,
    )


class TestMarkDirtyExtended:
    def test_from_busy_state(self) -> None:
        s = _session(state=SessionState.BUSY)
        result = mark_dirty(s, reason="crash during turn")
        assert result.state == SessionState.DIRTY
        assert result.dirty_reason == "crash during turn"

    def test_from_waiting_for_tool_result(self) -> None:
        s = _session(state=SessionState.WAITING_FOR_TOOL_RESULT)
        result = mark_dirty(s, reason="tool timeout")
        assert result.state == SessionState.DIRTY

    def test_from_starting_state(self) -> None:
        s = _session(state=SessionState.STARTING)
        result = mark_dirty(s, reason="init failed")
        assert result.state == SessionState.DIRTY

    def test_preserves_other_fields(self) -> None:
        s = _session(sid="abc", state=SessionState.BUSY)
        result = mark_dirty(s, reason="x")
        assert result.id == "abc"
        assert result.working_dir == "/tmp"
        assert result.model_id == "m"
        assert result.permission_mode == "default"

    def test_reason_with_special_characters(self) -> None:
        s = _session()
        result = mark_dirty(s, reason="timeout: conn refused (retry=3)")
        assert result.dirty_reason == "timeout: conn refused (retry=3)"

    def test_double_mark_preserves_latest_reason(self) -> None:
        s = _session()
        s1 = mark_dirty(s, reason="first")
        s2 = mark_dirty(s1, reason="second")
        assert s2.dirty_reason == "second"

    def test_from_failed_state(self) -> None:
        s = _session(state=SessionState.FAILED)
        result = mark_dirty(s, reason="escalated from failed")
        assert result.state == SessionState.DIRTY


class TestResetDirtyExtended:
    def test_rejects_starting_state(self) -> None:
        s = _session(state=SessionState.STARTING)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_busy_state(self) -> None:
        s = _session(state=SessionState.BUSY)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_waiting_for_tool_result(self) -> None:
        s = _session(state=SessionState.WAITING_FOR_TOOL_RESULT)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_compacted_state(self) -> None:
        s = _session(state=SessionState.COMPACTED)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_failed_state(self) -> None:
        s = _session(state=SessionState.FAILED)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_stopping_state(self) -> None:
        s = _session(state=SessionState.STOPPING)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_rejects_stopped_state(self) -> None:
        s = _session(state=SessionState.STOPPED)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_preserves_other_fields(self) -> None:
        s = _session(sid="xyz", state=SessionState.DIRTY, dirty_reason="r")
        result = reset_dirty(s)
        assert result.id == "xyz"
        assert result.working_dir == "/tmp"
        assert result.model_id == "m"


class TestEnforceNotDirtyExtended:
    def test_passes_for_starting(self) -> None:
        s = _session(state=SessionState.STARTING)
        enforce_not_dirty(s)

    def test_passes_for_waiting_for_tool_result(self) -> None:
        s = _session(state=SessionState.WAITING_FOR_TOOL_RESULT)
        enforce_not_dirty(s)

    def test_passes_for_compacted(self) -> None:
        s = _session(state=SessionState.COMPACTED)
        enforce_not_dirty(s)

    def test_passes_for_failed(self) -> None:
        s = _session(state=SessionState.FAILED)
        enforce_not_dirty(s)

    def test_passes_for_stopping(self) -> None:
        s = _session(state=SessionState.STOPPING)
        enforce_not_dirty(s)

    def test_passes_for_stopped(self) -> None:
        s = _session(state=SessionState.STOPPED)
        enforce_not_dirty(s)

    def test_dirty_with_no_reason_uses_unknown(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason=None)
        with pytest.raises(DirtySessionError, match="unknown"):
            enforce_not_dirty(s)

    def test_error_message_format(self) -> None:
        s = _session(sid="sess-42", state=SessionState.DIRTY, dirty_reason="oom")
        with pytest.raises(DirtySessionError) as exc_info:
            enforce_not_dirty(s)
        msg = str(exc_info.value)
        assert "sess-42" in msg
        assert "oom" in msg
        assert "dirty" in msg.lower()
        assert "reset" in msg.lower()

    def test_error_includes_reset_instruction(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="transport hung")
        with pytest.raises(DirtySessionError, match="Reset the session"):
            enforce_not_dirty(s)


class TestDirtySessionErrorType:
    def test_is_exception_subclass(self) -> None:
        assert issubclass(DirtySessionError, Exception)

    def test_can_be_caught_as_exception(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="x")
        with pytest.raises(DirtySessionError):
            enforce_not_dirty(s)

    def test_direct_instantiation(self) -> None:
        err = DirtySessionError("custom message")
        assert str(err) == "custom message"


class TestDirtyCycleE2E:
    def test_full_cycle_mark_enforce_reset_enforce(self) -> None:
        s = _session()
        s1 = mark_dirty(s, reason="timeout")
        with pytest.raises(DirtySessionError):
            enforce_not_dirty(s1)
        s2 = reset_dirty(s1)
        enforce_not_dirty(s2)

    def test_mark_different_sessions_independently(self) -> None:
        a = _session(sid="a", state=SessionState.READY)
        b = _session(sid="b", state=SessionState.READY)
        a1 = mark_dirty(a, reason="crash-a")
        b1 = mark_dirty(b, reason="crash-b")
        assert a1.dirty_reason == "crash-a"
        assert b1.dirty_reason == "crash-b"
        with pytest.raises(DirtySessionError, match="crash-a"):
            enforce_not_dirty(a1)
        with pytest.raises(DirtySessionError, match="crash-b"):
            enforce_not_dirty(b1)

    def test_reset_one_does_not_affect_other(self) -> None:
        a = _session(sid="a", state=SessionState.DIRTY, dirty_reason="x")
        b = _session(sid="b", state=SessionState.DIRTY, dirty_reason="y")
        a1 = reset_dirty(a)
        with pytest.raises(DirtySessionError):
            enforce_not_dirty(b)
        enforce_not_dirty(a1)

    def test_original_unchanged_after_mark(self) -> None:
        s = _session(state=SessionState.BUSY)
        mark_dirty(s, reason="test")
        assert s.state == SessionState.BUSY
        assert s.dirty_reason is None

    def test_original_unchanged_after_reset(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="test")
        reset_dirty(s)
        assert s.state == SessionState.DIRTY
        assert s.dirty_reason == "test"