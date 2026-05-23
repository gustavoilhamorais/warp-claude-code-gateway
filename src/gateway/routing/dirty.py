"""Dirty-state enforcement (ISL-105).

Prevents operations on dirty sessions until they are reset.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

from gateway.domain.session import SessionState

if TYPE_CHECKING:
    from gateway.domain.session import Session


class DirtySessionError(Exception):
    """Raised when an operation is attempted on a dirty session."""


def mark_dirty(session: Session, *, reason: str) -> Session:
    """Return a new Session marked as DIRTY with the given reason."""
    return dataclasses.replace(
        session,
        state=SessionState.DIRTY,
        dirty_reason=reason,
    )


def reset_dirty(session: Session) -> Session:
    """Return a new Session reset from DIRTY to READY.

    Raises ValueError if the session is not in DIRTY state.
    """
    if session.state != SessionState.DIRTY:
        msg = f"Session {session.id} is not dirty (state={session.state.value})"
        raise ValueError(msg)
    return dataclasses.replace(
        session,
        state=SessionState.READY,
        dirty_reason=None,
    )


def enforce_not_dirty(session: Session) -> None:
    """Raise DirtySessionError if the session is dirty.

    Call this guard before any operation that requires a clean session.
    """
    if session.state == SessionState.DIRTY:
        reason = session.dirty_reason or "unknown"
        msg = (
            f"Session {session.id} is dirty (reason: {reason}). "
            f"Reset the session before proceeding."
        )
        raise DirtySessionError(msg)
