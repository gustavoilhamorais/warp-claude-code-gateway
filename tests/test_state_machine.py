"""Tests for lifecycle transitions + guards (ISL-70 acceptance criteria)."""

import pytest

from gateway.domain.session import Session, SessionState
from gateway.domain.turn import Turn, TurnState


def _session(state: SessionState = SessionState.READY) -> Session:
    return Session(
        id="s1", state=state, working_dir="/tmp",
        model_id="m", permission_mode="default",
    )


def _turn(state: TurnState = TurnState.PENDING) -> Turn:
    return Turn(id="t1", session_id="s1", state=state)


class TestSessionStateMachine:
    def test_starting_to_ready(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.STARTING)
        new = SessionStateMachine.transition(s, "session_ready")
        assert new == SessionState.READY

    def test_ready_to_busy(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.READY)
        new = SessionStateMachine.transition(s, "turn_started")
        assert new == SessionState.BUSY

    def test_busy_to_ready(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.BUSY)
        new = SessionStateMachine.transition(s, "turn_completed")
        assert new == SessionState.READY

    def test_busy_to_dirty(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.BUSY)
        new = SessionStateMachine.transition(s, "timeout")
        assert new == SessionState.DIRTY

    def test_dirty_to_ready_via_reset(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.DIRTY)
        new = SessionStateMachine.transition(s, "reset")
        assert new == SessionState.READY

    def test_dirty_to_busy_blocked(self) -> None:
        from gateway.domain.state_machine import (
            InvalidTransitionError,
            SessionStateMachine,
        )

        s = _session(SessionState.DIRTY)
        with pytest.raises(InvalidTransitionError, match="dirty"):
            SessionStateMachine.transition(s, "turn_started")

    def test_busy_to_busy_blocked(self) -> None:
        from gateway.domain.state_machine import (
            InvalidTransitionError,
            SessionStateMachine,
        )

        s = _session(SessionState.BUSY)
        with pytest.raises(InvalidTransitionError, match="busy"):
            SessionStateMachine.transition(s, "turn_started")

    def test_ready_to_stopping(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.READY)
        new = SessionStateMachine.transition(s, "stop")
        assert new == SessionState.STOPPING

    def test_stopping_to_stopped(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        s = _session(SessionState.STOPPING)
        new = SessionStateMachine.transition(s, "stopped")
        assert new == SessionState.STOPPED

    def test_any_to_failed(self) -> None:
        from gateway.domain.state_machine import SessionStateMachine

        for state in (SessionState.READY, SessionState.BUSY):
            s = _session(state)
            new = SessionStateMachine.transition(s, "fatal_error")
            assert new == SessionState.FAILED

    def test_invalid_event_raises(self) -> None:
        from gateway.domain.state_machine import (
            InvalidTransitionError,
            SessionStateMachine,
        )

        s = _session(SessionState.READY)
        with pytest.raises(InvalidTransitionError):
            SessionStateMachine.transition(s, "nonexistent_event")


class TestTurnStateMachine:
    def test_pending_to_running(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.PENDING)
        new = TurnStateMachine.transition(t, "start")
        assert new == TurnState.RUNNING

    def test_running_to_completed(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.RUNNING)
        new = TurnStateMachine.transition(t, "complete")
        assert new == TurnState.COMPLETED

    def test_running_to_failed(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.RUNNING)
        new = TurnStateMachine.transition(t, "fail")
        assert new == TurnState.FAILED

    def test_running_to_waiting(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.RUNNING)
        new = TurnStateMachine.transition(t, "tool_call")
        assert new == TurnState.WAITING_FOR_TOOL_RESULT

    def test_waiting_to_running(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.WAITING_FOR_TOOL_RESULT)
        new = TurnStateMachine.transition(t, "tool_result")
        assert new == TurnState.RUNNING

    def test_running_to_cancelled(self) -> None:
        from gateway.domain.state_machine import TurnStateMachine

        t = _turn(TurnState.RUNNING)
        new = TurnStateMachine.transition(t, "cancel")
        assert new == TurnState.CANCELLED

    def test_invalid_turn_transition(self) -> None:
        from gateway.domain.state_machine import (
            InvalidTransitionError,
            TurnStateMachine,
        )

        t = _turn(TurnState.COMPLETED)
        with pytest.raises(InvalidTransitionError):
            TurnStateMachine.transition(t, "start")
