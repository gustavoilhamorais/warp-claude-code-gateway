from __future__ import annotations

import json
import sys
from datetime import UTC, datetime

_REDACTED_KEYS = frozenset({
    "prompt", "content", "response", "tool_input", "tool_output",
    "message", "messages", "text", "file_content",
})


class OpsLogger:
    def __init__(self, *, debug_content: bool = False) -> None:
        self._debug = debug_content

    def log_event(
        self,
        *,
        event_type: str,
        session_id: str,
        turn_id: str,
        details: dict[str, object],
    ) -> None:
        safe_details = (
            details if self._debug else self._redact(details)
        )
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event_type": event_type,
            "session_id": session_id,
            "turn_id": turn_id,
            "details": safe_details,
        }
        print(json.dumps(record), file=sys.stderr)

    def _redact(self, d: dict[str, object]) -> dict[str, object]:
        return {
            k: "[REDACTED]" if k in _REDACTED_KEYS else v
            for k, v in d.items()
        }
