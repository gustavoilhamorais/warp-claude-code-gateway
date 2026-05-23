"""Tests for runtime domain model (ISL-67 acceptance criteria)."""

from datetime import datetime

import pytest


def test_session_state_has_all_states():
    from gateway.domain.session import SessionState

    expected = {
        "STARTING",
        "READY",
        "BUSY",
        "WAITING_FOR_TOOL_RESULT",
        "COMPACTED",
        "DIRTY",
        "STOPPING",
        "STOPPED",
        "FAILED",
    }
    actual = {s.name for s in SessionState}
    assert actual == expected


def test_turn_state_has_all_states():
    from gateway.domain.turn import TurnState

    expected = {
        "PENDING",
        "RUNNING",
        "WAITING_FOR_TOOL_RESULT",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
    }
    actual = {s.name for s in TurnState}
    assert actual == expected


def test_session_dataclass_fields():
    from gateway.domain.session import Session, SessionState

    s = Session(
        id="sess-1",
        state=SessionState.READY,
        working_dir="/tmp/test",
        model_id="claude-code",
        permission_mode="default",
    )
    assert s.id == "sess-1"
    assert s.state == SessionState.READY
    assert s.working_dir == "/tmp/test"
    assert s.model_id == "claude-code"
    assert s.permission_mode == "default"
    assert s.current_hash is None
    assert s.known_prefixes == []
    assert s.active_turn is None
    assert s.dirty_reason is None
    assert s.transport_name is None
    assert isinstance(s.created_at, datetime)


def test_turn_dataclass_fields():
    from gateway.domain.turn import Turn, TurnState

    t = Turn(id="turn-1", session_id="sess-1")
    assert t.id == "turn-1"
    assert t.session_id == "sess-1"
    assert t.state == TurnState.PENDING
    assert t.events == []
    assert isinstance(t.created_at, datetime)
    assert t.completed_at is None


def _make_session(sid: str, state_name: str = "READY") -> object:
    from gateway.domain.session import Session, SessionState

    return Session(
        id=sid,
        state=SessionState[state_name],
        working_dir="/tmp",
        model_id="m",
        permission_mode="default",
    )


def test_session_registry_add_get():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    s = _make_session("sess-1")
    registry.add(s)  # type: ignore[arg-type]
    assert registry.get("sess-1") is s


def test_session_registry_get_missing_returns_none():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    assert registry.get("nonexistent") is None


def test_session_registry_list():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    s1 = _make_session("s1")
    s2 = _make_session("s2", "BUSY")
    registry.add(s1)  # type: ignore[arg-type]
    registry.add(s2)  # type: ignore[arg-type]
    result = registry.list()
    assert len(result) == 2
    assert {s.id for s in result} == {"s1", "s2"}


def test_session_registry_remove():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    s = _make_session("sess-1")
    registry.add(s)  # type: ignore[arg-type]
    removed = registry.remove("sess-1")
    assert removed is True
    assert registry.get("sess-1") is None


def test_session_registry_remove_missing():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    assert registry.remove("nonexistent") is False


def test_session_registry_add_duplicate_raises():
    from gateway.domain.registry import SessionRegistry

    registry = SessionRegistry()
    s = _make_session("sess-1")
    registry.add(s)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="already exists"):
        registry.add(s)  # type: ignore[arg-type]
