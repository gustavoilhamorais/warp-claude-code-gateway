from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TurnMessage:
    role: str
    content: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[dict[str, object]] | None = None


@dataclass
class TurnInput:
    model: str
    messages: list[TurnMessage]
    tools: list[dict[str, object]] | None = None
    extra: dict[str, object] = field(
        default_factory=lambda: dict[str, object]()
    )


@dataclass
class ToolCallOutput:
    id: str
    function_name: str
    arguments: str


@dataclass
class CompletedTurn:
    turn_id: str
    model: str
    content: str | None = None
    tool_calls: list[ToolCallOutput] | None = None
