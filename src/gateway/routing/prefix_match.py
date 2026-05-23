"""Longest-prefix match for session routing (ISL-101).

Match incoming messages against known session prefixes
and return the session with the longest matching prefix.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.compat.types import TurnMessage


def find_best_prefix_match(
    incoming: list[TurnMessage],
    prefixes: dict[str, list[TurnMessage]],
) -> str | None:
    """Return session_id of the longest prefix match, or None.

    A prefix matches when every message in the prefix list equals the
    corresponding message in the incoming list (by role + content).
    The prefix must be shorter than or equal to the incoming list.
    """
    if not incoming:
        return None

    best_id: str | None = None
    best_len = 0

    for session_id, prefix_msgs in prefixes.items():
        plen = len(prefix_msgs)
        if plen == 0 or plen > len(incoming):
            continue

        if _prefix_matches(incoming, prefix_msgs) and plen > best_len:
            best_len = plen
            best_id = session_id

    return best_id


def _prefix_matches(
    incoming: list[TurnMessage],
    prefix: list[TurnMessage],
) -> bool:
    """Check if prefix messages match the start of incoming."""
    for i, p_msg in enumerate(prefix):
        inc_msg = incoming[i]
        if p_msg.role != inc_msg.role:
            return False
        if p_msg.content != inc_msg.content:
            return False
    return True
