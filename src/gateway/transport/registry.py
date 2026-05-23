from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from gateway.transport.base import ClaudeTransport


class TransportRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, Callable[[], ClaudeTransport]] = {}

    def register(
        self, name: str, factory: Callable[[], ClaudeTransport]
    ) -> None:
        self._factories[name] = factory

    def get(self, name: str) -> ClaudeTransport:
        if name not in self._factories:
            msg = f"Unknown transport: {name}"
            raise KeyError(msg)
        return self._factories[name]()

    def list_names(self) -> list[str]:
        return list(self._factories.keys())
