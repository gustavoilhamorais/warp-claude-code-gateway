"""Tests for PreCompact/PostCompact hash invalidation (ISL-103)."""

import pytest

from gateway.compat.types import TurnMessage
from gateway.domain.session import Session, SessionState
from gateway.routing.compact import (
    post_compact,
    pre_compact,
)


def _session(
    state: SessionState = SessionState.READY,
    current_hash: str | None = "abc123",
) -> Session:
    return Session(
        id="s1",
        state=state,
        working_dir="/tmp",
        model_id="m",
        permission_mode="default",
        current_hash=current_hash,
        known_prefixes=["old_prefix"],
    )


class TestPreCompact:
    def test_invalidates_current_hash(self) -> None:
        session = _session()
        result = pre_compact(session)
        assert result.current_hash is None

    def test_transitions_to_compacted(self) -> None:
        session = _session()
        result = pre_compact(session)
        assert result.state == SessionState.COMPACTED

    def test_preserves_session_id(self) -> None:
        session = _session()
        result = pre_compact(session)
        assert result.id == "s1"

    def test_does_not_mutate_original(self) -> None:
        session = _session()
        pre_compact(session)
        assert session.current_hash == "abc123"
        assert session.state == SessionState.READY

    def test_rejects_dirty_session(self) -> None:
        session = _session(state=SessionState.DIRTY)
        with pytest.raises(ValueError, match="dirty"):
            pre_compact(session)

    def test_rejects_busy_session(self) -> None:
        session = _session(state=SessionState.BUSY)
        with pytest.raises(ValueError, match="[Bb]usy"):
            pre_compact(session)


class TestPostCompact:
    def test_recalculates_hash_from_new_prefix(self) -> None:
        session = _session(current_hash=None)
        session.state = SessionState.COMPACTED
        new_prefix = [TurnMessage(role="user", content="compacted summary")]
        result = post_compact(session, new_prefix)
        assert result.current_hash is not None
        assert len(result.current_hash) == 64  # SHA-256 hex

    def test_adds_new_prefix_to_known(self) -> None:
        session = _session(current_hash=None)
        session.state = SessionState.COMPACTED
        new_prefix = [TurnMessage(role="user", content="summary")]
        result = post_compact(session, new_prefix)
        assert len(result.known_prefixes) == 2  # old + new

    def test_transitions_to_ready(self) -> None:
        session = _session(current_hash=None)
        session.state = SessionState.COMPACTED
        new_prefix = [TurnMessage(role="user", content="summary")]
        result = post_compact(session, new_prefix)
        assert result.state == SessionState.READY

    def test_does_not_mutate_original(self) -> None:
        session = _session(current_hash=None)
        session.state = SessionState.COMPACTED
        new_prefix = [TurnMessage(role="user", content="summary")]
        post_compact(session, new_prefix)
        assert session.current_hash is None
        assert len(session.known_prefixes) == 1

    def test_rejects_non_compacted_session(self) -> None:
        session = _session()
        with pytest.raises(ValueError, match="[Cc]ompacted"):
            post_compact(
                session,
                [TurnMessage(role="user", content="x")],
            )

    def test_empty_prefix_still_produces_hash(self) -> None:
        session = _session(current_hash=None)
        session.state = SessionState.COMPACTED
        result = post_compact(session, [])
        assert result.current_hash is not None
        assert len(result.current_hash) == 64
