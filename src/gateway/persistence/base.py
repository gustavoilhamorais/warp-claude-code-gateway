from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.domain.session import Session
    from gateway.domain.turn import Turn
    from gateway.events.types import BaseEvent


class PersistenceBackend(ABC):
    @abstractmethod
    async def save_session(self, session: Session) -> None: ...
    @abstractmethod
    async def get_session(self, session_id: str) -> Session | None: ...
    @abstractmethod
    async def list_sessions(self) -> list[Session]: ...
    @abstractmethod
    async def delete_session(self, session_id: str) -> None: ...

    @abstractmethod
    async def save_turn(self, turn: Turn) -> None: ...
    @abstractmethod
    async def get_turn(self, turn_id: str) -> Turn | None: ...
    @abstractmethod
    async def list_turns(self, session_id: str) -> list[Turn]: ...

    @abstractmethod
    async def save_event(self, event: BaseEvent) -> None: ...
    @abstractmethod
    async def list_events(self, turn_id: str) -> list[BaseEvent]: ...

    @abstractmethod
    async def save_hash(self, session_id: str, hash_value: str) -> None: ...
    @abstractmethod
    async def get_hash(self, session_id: str) -> str | None: ...

    @abstractmethod
    async def save_prefix(self, session_id: str, prefix: str) -> None: ...
    @abstractmethod
    async def list_prefixes(self, session_id: str) -> list[str]: ...

    @abstractmethod
    async def save_tool_call(
        self, turn_id: str, call: dict[str, object]
    ) -> None: ...
    @abstractmethod
    async def list_tool_calls(
        self, turn_id: str
    ) -> list[dict[str, object]]: ...

    @abstractmethod
    async def save_tool_result(
        self, turn_id: str, result: dict[str, object]
    ) -> None: ...
    @abstractmethod
    async def list_tool_results(
        self, turn_id: str
    ) -> list[dict[str, object]]: ...

    @abstractmethod
    async def save_metadata(
        self, session_id: str, key: str, value: str
    ) -> None: ...
    @abstractmethod
    async def get_metadata(
        self, session_id: str, key: str
    ) -> str | None: ...

    @abstractmethod
    async def is_healthy(self) -> bool: ...
