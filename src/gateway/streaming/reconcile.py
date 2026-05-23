"""Streaming reconciliation (ISL-107).

Accumulates streamed text deltas and verifies consistency against
the FinalMessage content to ensure no data was lost or corrupted
during streaming.
"""

from __future__ import annotations


class StreamReconciler:
    """Accumulates text deltas and reconciles against final content."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self._delta_count: int = 0

    @property
    def accumulated_text(self) -> str:
        """Return the accumulated text from all deltas."""
        return "".join(self._parts)

    @property
    def delta_count(self) -> int:
        """Return the number of deltas added."""
        return self._delta_count

    def add_delta(self, text: str) -> None:
        """Add a text delta to the accumulator."""
        self._parts.append(text)
        self._delta_count += 1

    def verify(self, final_content: str) -> bool:
        """Check if accumulated text matches the final content."""
        return self.accumulated_text == final_content

    def reconcile(self, final_content: str) -> str:
        """Verify and return the final content.

        Raises ``ValueError`` if the accumulated text does not match
        the expected final content.
        """
        accumulated = self.accumulated_text
        if accumulated != final_content:
            msg = (
                f"Streaming reconciliation failed: "
                f"accumulated={accumulated!r}, expected={final_content!r}"
            )
            raise ValueError(msg)
        return final_content

    def reset(self) -> None:
        """Clear accumulated state for reuse."""
        self._parts.clear()
        self._delta_count = 0
