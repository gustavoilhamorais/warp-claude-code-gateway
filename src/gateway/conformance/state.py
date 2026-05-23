"""Conformance fixtures — state (ISL-127)."""

from __future__ import annotations

from gateway.domain.session import SessionState
from gateway.domain.turn import TurnState

VALID_SESSION_TRANSITIONS = [
    (SessionState.STARTING, "session_ready", SessionState.READY),
    (SessionState.READY, "turn_started", SessionState.BUSY),
    (SessionState.BUSY, "turn_completed", SessionState.READY),
    (SessionState.BUSY, "timeout", SessionState.DIRTY),
    (SessionState.DIRTY, "reset", SessionState.READY),
    (SessionState.READY, "stop", SessionState.STOPPING),
    (SessionState.STOPPING, "stopped", SessionState.STOPPED),
]

INVALID_SESSION_TRANSITIONS = [
    (SessionState.DIRTY, "turn_started"),
    (SessionState.BUSY, "turn_started"),
    (SessionState.STOPPED, "turn_started"),
]

VALID_TURN_TRANSITIONS = [
    (TurnState.PENDING, "start", TurnState.RUNNING),
    (TurnState.RUNNING, "complete", TurnState.COMPLETED),
    (TurnState.RUNNING, "fail", TurnState.FAILED),
    (TurnState.RUNNING, "tool_call", TurnState.WAITING_FOR_TOOL_RESULT),
    (TurnState.WAITING_FOR_TOOL_RESULT, "tool_result", TurnState.RUNNING),
    (TurnState.RUNNING, "cancel", TurnState.CANCELLED),
]
