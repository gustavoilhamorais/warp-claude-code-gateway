"""Tests for dirty-state enforcement (ISL-105).

Verifies that operations on dirty sessions are blocked until reset.
"""

import pytest

from gateway.domain.session import Session, SessionState
from gateway.domain.state_machine import InvalidTransitionError, SessionStateMachine
from gateway.routing.dirty import (
    DirtySessionError,
    enforce_not_dirty,
    mark_dirty,
    reset_dirty,
)


def _session(
    state: SessionState = SessionState.READY,
    dirty_reason: str | None = None,
) -> Session:
    return Session(
        id="s1",
        state=state,
        working_dir="/tmp",
        model_id="m",
        permission_mode="default",
        dirty_reason=dirty_reason,
    )


class TestMarkDirty:
    def test_marks_session_dirty(self) -> None:
        s = _session()
        result = mark_dirty(s, reason="timeout during turn")
        assert result.state == SessionState.DIRTY
        assert result.dirty_reason == "timeout during turn"

    def test_does_not_mutate_original(self) -> None:
        s = _session()
        mark_dirty(s, reason="timeout")
        assert s.state == SessionState.READY
        assert s.dirty_reason is None

    def test_already_dirty_updates_reason(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="old reason")
        result = mark_dirty(s, reason="new reason")
        assert result.dirty_reason == "new reason"


class TestResetDirty:
    def test_resets_dirty_session(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="timeout")
        result = reset_dirty(s)
        assert result.state == SessionState.READY
        assert result.dirty_reason is None

    def test_raises_if_not_dirty(self) -> None:
        s = _session(state=SessionState.READY)
        with pytest.raises(ValueError, match="not dirty"):
            reset_dirty(s)

    def test_does_not_mutate_original(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="timeout")
        reset_dirty(s)
        assert s.state == SessionState.DIRTY
        assert s.dirty_reason == "timeout"


class TestEnforceNotDirty:
    def test_passes_for_ready_session(self) -> None:
        s = _session(state=SessionState.READY)
        enforce_not_dirty(s)  # Should not raise

    def test_passes_for_busy_session(self) -> None:
        s = _session(state=SessionState.BUSY)
        enforce_not_dirty(s)  # Should not raise

    def test_raises_for_dirty_session(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="timeout")
        with pytest.raises(DirtySessionError, match="timeout"):
            enforce_not_dirty(s)

    def test_error_includes_session_id(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="crash")
        with pytest.raises(DirtySessionError) as exc_info:
            enforce_not_dirty(s)
        assert "s1" in str(exc_info.value)

    def test_error_includes_reason(self) -> None:
        s = _session(state=SessionState.DIRTY, dirty_reason="transport hung")
        with pytest.raises(DirtySessionError, match="transport hung"):
            enforce_not_dirty(s)


class TestDirtyStateMachineIntegration:
    def test_dirty_blocks_turn_start(self) -> None:
        s = _session(state=SessionState.DIRTY)
        with pytest.raises(InvalidTransitionError):
            SessionStateMachine.transition(s, "turn_started")

    def test_dirty_allows_reset(self) -> None:
        s = _session(state=SessionState.DIRTY)
        new_state = SessionStateMachine.transition(s, "reset")
        assert new_state == SessionState.READY

    def test_dirty_allows_stop(self) -> None:
        s = _session(state=SessionState.DIRTY)
        new_state = SessionStateMachine.transition(s, "stop")
        assert new_state == SessionState.STOPPING
