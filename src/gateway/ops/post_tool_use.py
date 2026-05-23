"""PostToolUse handler (ISL-132)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PostToolUseResult:
    tool_name: str
    success: bool
    duration_ms: float
    output_size: int


class PostToolUseHandler:
    def __init__(self) -> None:
        self._results: list[PostToolUseResult] = []

    def record(
        self,
        *,
        tool_name: str,
        success: bool,
        duration_ms: float,
        output_size: int,
    ) -> None:
        self._results.append(
            PostToolUseResult(
                tool_name=tool_name,
                success=success,
                duration_ms=duration_ms,
                output_size=output_size,
            )
        )

    def get_results(self) -> list[PostToolUseResult]:
        return list(self._results)
