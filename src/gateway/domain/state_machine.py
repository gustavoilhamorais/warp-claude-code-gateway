from __future__ import annotations

from typing import TYPE_CHECKING

from gateway.domain.session import SessionState
from gateway.domain.turn import TurnState

if TYPE_CHECKING:
    from gateway.domain.session import Session
    from gateway.domain.turn import Turn


class InvalidTransitionError(Exception):
    pass


_SESSION_TRANSITIONS: dict[
    SessionState, dict[str, SessionState]
] = {
    SessionState.STARTING: {
        "session_ready": SessionState.READY,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.READY: {
        "turn_started": SessionState.BUSY,
        "stop": SessionState.STOPPING,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.BUSY: {
        "turn_completed": SessionState.READY,
        "timeout": SessionState.DIRTY,
        "fatal_error": SessionState.FAILED,
        "turn_failed": SessionState.READY,
        "tool_call": SessionState.WAITING_FOR_TOOL_RESULT,
    },
    SessionState.WAITING_FOR_TOOL_RESULT: {
        "tool_result": SessionState.BUSY,
        "timeout": SessionState.DIRTY,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.DIRTY: {
        "reset": SessionState.READY,
        "stop": SessionState.STOPPING,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.COMPACTED: {
        "session_ready": SessionState.READY,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.STOPPING: {
        "stopped": SessionState.STOPPED,
        "fatal_error": SessionState.FAILED,
    },
    SessionState.STOPPED: {},
    SessionState.FAILED: {},
}

_TURN_TRANSITIONS: dict[TurnState, dict[str, TurnState]] = {
    TurnState.PENDING: {
        "start": TurnState.RUNNING,
    },
    TurnState.RUNNING: {
        "complete": TurnState.COMPLETED,
        "fail": TurnState.FAILED,
        "tool_call": TurnState.WAITING_FOR_TOOL_RESULT,
        "cancel": TurnState.CANCELLED,
    },
    TurnState.WAITING_FOR_TOOL_RESULT: {
        "tool_result": TurnState.RUNNING,
        "cancel": TurnState.CANCELLED,
        "fail": TurnState.FAILED,
    },
    TurnState.COMPLETED: {},
    TurnState.FAILED: {},
    TurnState.CANCELLED: {},
}


class SessionStateMachine:
    @staticmethod
    def transition(session: Session, event: str) -> SessionState:
        current = session.state
        transitions = _SESSION_TRANSITIONS.get(current, {})
        if event not in transitions:
            msg = (
                f"Invalid transition: {current.value} "
                f"-> {event} (no target for {current.value})"
            )
            raise InvalidTransitionError(msg)
        return transitions[event]


class TurnStateMachine:
    @staticmethod
    def transition(turn: Turn, event: str) -> TurnState:
        current = turn.state
        transitions = _TURN_TRANSITIONS.get(current, {})
        if event not in transitions:
            msg = (
                f"Invalid transition: {current.value} "
                f"-> {event} (no target for {current.value})"
            )
            raise InvalidTransitionError(msg)
        return transitions[event]
