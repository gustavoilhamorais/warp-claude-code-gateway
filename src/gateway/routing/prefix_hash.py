"""Hash conversation prefixes for session matching (ISL-93).

Pure function: hash_prefix(messages) -> str (SHA-256 hex).
"""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.compat.types import TurnMessage


def hash_prefix(messages: list[TurnMessage]) -> str:
    """Produce a deterministic SHA-256 hex digest from a message list.

    The hash is computed over a JSON-serialized canonical form of the
    messages. This function does NOT canonicalize whitespace or roles;
    call canonicalize_messages() first if you need that.
    """
    payload = json.dumps(
        [_msg_to_dict(m) for m in messages],
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def _msg_to_dict(msg: TurnMessage) -> dict[str, object]:
    d: dict[str, object] = {
        "role": msg.role,
        "content": msg.content,
    }
    if msg.tool_call_id is not None:
        d["tool_call_id"] = msg.tool_call_id
    if msg.tool_calls is not None:
        d["tool_calls"] = msg.tool_calls
    return d
