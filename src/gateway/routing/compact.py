"""PreCompact/PostCompact hash invalidation (ISL-103).

When a session is compacted, the current hash must be invalidated
(pre-compact) and then recalculated from the new prefix (post-compact).
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

from gateway.domain.session import SessionState
from gateway.routing.canonicalize import canonicalize_messages
from gateway.routing.prefix_hash import hash_prefix

if TYPE_CHECKING:
    from gateway.compat.types import TurnMessage
    from gateway.domain.session import Session


def pre_compact(session: Session) -> Session:
    """Invalidate the session hash before compaction.

    Returns a new Session with hash cleared and state set to COMPACTED.
    Raises ValueError if the session is in DIRTY or BUSY state.
    """
    if session.state == SessionState.DIRTY:
        msg = f"Cannot compact a dirty session (id={session.id})"
        raise ValueError(msg)
    if session.state == SessionState.BUSY:
        msg = f"Cannot compact a Busy session (id={session.id})"
        raise ValueError(msg)

    return dataclasses.replace(
        session,
        current_hash=None,
        state=SessionState.COMPACTED,
    )


def post_compact(
    session: Session,
    new_prefix: list[TurnMessage],
) -> Session:
    """Recalculate hash from new prefix after compaction.

    Returns a new Session with the recalculated hash and READY state.
    Raises ValueError if the session is not in COMPACTED state.
    """
    if session.state != SessionState.COMPACTED:
        msg = (
            f"post_compact requires Compacted state, "
            f"got {session.state.value} (id={session.id})"
        )
        raise ValueError(msg)

    canonical = canonicalize_messages(new_prefix)
    new_hash = hash_prefix(canonical)
    new_prefix_str = new_hash  # Store hash as the prefix identifier

    return dataclasses.replace(
        session,
        current_hash=new_hash,
        state=SessionState.READY,
        known_prefixes=[*session.known_prefixes, new_prefix_str],
    )
