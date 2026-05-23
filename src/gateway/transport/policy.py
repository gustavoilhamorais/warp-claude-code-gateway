"""Transport selection policy (ISL-108).

Selects the best transport from an available list based on priority
and optional user preference.

Priority order: channel > pty > tmux > null.
"""

from __future__ import annotations

_PRIORITY: list[str] = ["channel", "pty", "tmux", "null"]


def select_transport(available: list[str], preference: str | None) -> str:
    """Select the best transport from the available list.

    If *preference* is set and present in *available*, it is returned.
    Otherwise the highest-priority known transport is returned.

    Raises ``ValueError`` when *available* is empty or contains no known
    transports.
    """
    if not available:
        msg = "No transports available"
        raise ValueError(msg)

    available_set = set(available)

    if preference is not None and preference in available_set:
        return preference

    for transport in _PRIORITY:
        if transport in available_set:
            return transport

    msg = "No known transports in available list"
    raise ValueError(msg)
