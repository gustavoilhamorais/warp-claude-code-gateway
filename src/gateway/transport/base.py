from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from gateway.events.types import BaseEvent

# receive_events uses yield (async generator), so it must not be declared
# as a coroutine in the ABC — pyright enforces this distinction.


class ClaudeTransport(ABC):
    @abstractmethod
    async def start_session(
        self, *, working_dir: str, model_id: str
    ) -> str:
        ...

    @abstractmethod
    async def send_turn(self, turn_id: str, content: str) -> None:
        ...

    @abstractmethod
    def receive_events(
        self, turn_id: str
    ) -> AsyncIterator[BaseEvent]:
        ...

    @abstractmethod
    async def await_final(self, turn_id: str) -> BaseEvent:
        ...

    @abstractmethod
    async def abort_turn(self, turn_id: str) -> None:
        ...

    @abstractmethod
    async def reset_session(self) -> None:
        ...

    @abstractmethod
    async def query_status(self) -> dict[str, object]:
        ...

    @abstractmethod
    async def end_session(self) -> None:
        ...

    @abstractmethod
    async def check_auth_mode(self) -> str:
        ...

    @abstractmethod
    async def check_version(self) -> str:
        ...
