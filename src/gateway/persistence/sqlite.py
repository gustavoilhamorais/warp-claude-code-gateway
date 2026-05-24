"""SQLite persistence backend (ISL-104).

Implements PersistenceBackend using aiosqlite for durable storage.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import cast

import aiosqlite

from gateway.domain.session import Session, SessionState
from gateway.domain.turn import Turn, TurnState
from gateway.events import types as event_types
from gateway.events.types import BaseEvent
from gateway.persistence.base import PersistenceBackend

_EVENT_TYPE_MAP: dict[str, type[BaseEvent]] = {
    cls.__name__: cls
    for cls in (
        event_types.SessionStarted, event_types.SessionReady,
        event_types.SessionBusy, event_types.TurnStarted,
        event_types.TextDelta, event_types.FinalMessage,
        event_types.ToolCallIntention, event_types.ToolCallValidated,
        event_types.ToolResultReceived, event_types.InternalToolBlocked,
        event_types.TurnCompleted, event_types.TurnFailed,
        event_types.Timeout, event_types.Cancellation,
        event_types.SessionDirty, event_types.SessionEnded,
        event_types.ResetExecuted,
    )
}


def _reconstruct_event(
    *, event_type: str, session_id: str, turn_id: str,
    payload: dict[str, object],
) -> BaseEvent:
    cls = _EVENT_TYPE_MAP.get(event_type, BaseEvent)
    kwargs: dict[str, object] = {
        "session_id": session_id, "turn_id": turn_id,
    }
    for field_name in ("text", "content", "error", "reason",
                       "tool_name", "tool_input", "approved",
                       "result"):
        if field_name in payload:
            kwargs[field_name] = payload[field_name]
    return cls(**kwargs)  # type: ignore[arg-type]

_FORBIDDEN_KEYS = re.compile(r"api_key|authorization|token", re.IGNORECASE)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    working_dir TEXT NOT NULL,
    model_id TEXT NOT NULL,
    permission_mode TEXT NOT NULL,
    transport_name TEXT,
    current_hash TEXT,
    known_prefixes TEXT NOT NULL DEFAULT '[]',
    dirty_reason TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS turns (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS hashes (
    session_id TEXT PRIMARY KEY,
    hash_value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prefixes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    prefix TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_id TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    turn_id TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS metadata (
    session_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (session_id, key)
);
"""


class SQLiteStore(PersistenceBackend):
    def __init__(self, db_path: str = "gateway.db") -> None:
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        """Open DB connection and create tables."""
        self._db = await aiosqlite.connect(self._db_path)
        await self._db.executescript(_SCHEMA)
        await self._db.commit()

    async def close(self) -> None:
        """Close the database connection."""
        if self._db is not None:
            await self._db.close()
            self._db = None

    def _conn(self) -> aiosqlite.Connection:
        if self._db is None:
            msg = "SQLiteStore not initialized. Call initialize() first."
            raise RuntimeError(msg)
        return self._db

    # --- Sessions ---

    async def save_session(self, session: Session) -> None:
        db = self._conn()
        prefixes_json = json.dumps(session.known_prefixes)
        await db.execute(
            """INSERT OR REPLACE INTO sessions
               (id, state, working_dir, model_id, permission_mode,
                transport_name, current_hash, known_prefixes,
                dirty_reason, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                session.id,
                session.state.value,
                session.working_dir,
                session.model_id,
                session.permission_mode,
                session.transport_name,
                session.current_hash,
                prefixes_json,
                session.dirty_reason,
                session.created_at.isoformat(),
                session.updated_at.isoformat(),
            ),
        )
        await db.commit()

    async def get_session(self, session_id: str) -> Session | None:
        db = self._conn()
        cursor = await db.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return self._row_to_session(row)

    async def list_sessions(self) -> list[Session]:
        db = self._conn()
        cursor = await db.execute("SELECT * FROM sessions")
        rows = await cursor.fetchall()
        return [self._row_to_session(r) for r in rows]

    async def delete_session(self, session_id: str) -> None:
        db = self._conn()
        await db.execute(
            "DELETE FROM sessions WHERE id = ?", (session_id,)
        )
        await db.commit()

    @staticmethod
    def _row_to_session(row: aiosqlite.Row) -> Session:
        prefixes_raw: object = row[7]
        prefixes_str = prefixes_raw if isinstance(prefixes_raw, str) else "[]"
        prefixes: list[str] = json.loads(prefixes_str)
        created_str: object = row[9]
        updated_str: object = row[10]
        return Session(
            id=str(row[0]),
            state=SessionState(str(row[1])),
            working_dir=str(row[2]),
            model_id=str(row[3]),
            permission_mode=str(row[4]),
            transport_name=str(row[5]) if row[5] is not None else None,
            current_hash=str(row[6]) if row[6] is not None else None,
            known_prefixes=prefixes,
            dirty_reason=str(row[8]) if row[8] is not None else None,
            created_at=datetime.fromisoformat(str(created_str)),
            updated_at=datetime.fromisoformat(str(updated_str)),
        )

    # --- Turns ---

    async def save_turn(self, turn: Turn) -> None:
        db = self._conn()
        await db.execute(
            """INSERT OR REPLACE INTO turns
               (id, session_id, state, created_at, completed_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                turn.id,
                turn.session_id,
                turn.state.value,
                turn.created_at.isoformat(),
                turn.completed_at.isoformat()
                if turn.completed_at
                else None,
            ),
        )
        await db.commit()

    async def get_turn(self, turn_id: str) -> Turn | None:
        db = self._conn()
        cursor = await db.execute(
            "SELECT * FROM turns WHERE id = ?", (turn_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return self._row_to_turn(row)

    async def list_turns(self, session_id: str) -> list[Turn]:
        db = self._conn()
        cursor = await db.execute(
            "SELECT * FROM turns WHERE session_id = ?", (session_id,)
        )
        rows = await cursor.fetchall()
        return [self._row_to_turn(r) for r in rows]

    @staticmethod
    def _row_to_turn(row: aiosqlite.Row) -> Turn:
        completed_raw: object = row[4]
        completed_at: datetime | None = None
        if completed_raw is not None:
            completed_at = datetime.fromisoformat(str(completed_raw))
        return Turn(
            id=str(row[0]),
            session_id=str(row[1]),
            state=TurnState(str(row[2])),
            created_at=datetime.fromisoformat(str(row[3])),
            completed_at=completed_at,
        )

    # --- Events ---

    async def save_event(self, event: BaseEvent) -> None:
        db = self._conn()
        payload: dict[str, object] = {}
        # Capture extra fields from subclasses
        for field_name in vars(event):
            if field_name not in (
                "session_id",
                "turn_id",
                "event_type",
                "timestamp",
            ):
                payload[field_name] = getattr(event, field_name)
        await db.execute(
            """INSERT INTO events
               (turn_id, session_id, event_type, timestamp, payload)
               VALUES (?, ?, ?, ?, ?)""",
            (
                event.turn_id,
                event.session_id,
                event.event_type,
                event.timestamp.isoformat(),
                json.dumps(payload, default=str),
            ),
        )
        await db.commit()

    async def list_events(self, turn_id: str) -> list[BaseEvent]:
        db = self._conn()
        cursor = await db.execute(
            "SELECT turn_id, session_id, event_type, timestamp, payload "
            "FROM events WHERE turn_id = ? ORDER BY id",
            (turn_id,),
        )
        rows = await cursor.fetchall()
        results: list[BaseEvent] = []
        for row in rows:
            event_type = str(row[2])
            payload: dict[str, object] = (
                json.loads(str(row[4])) if row[4] else {}
            )
            event = _reconstruct_event(
                event_type=event_type,
                session_id=str(row[1]),
                turn_id=str(row[0]),
                payload=payload,
            )
            event.timestamp = datetime.fromisoformat(str(row[3]))
            results.append(event)
        return results

    # --- Hashes ---

    async def save_hash(self, session_id: str, hash_value: str) -> None:
        db = self._conn()
        await db.execute(
            """INSERT OR REPLACE INTO hashes (session_id, hash_value)
               VALUES (?, ?)""",
            (session_id, hash_value),
        )
        await db.commit()

    async def get_hash(self, session_id: str) -> str | None:
        db = self._conn()
        cursor = await db.execute(
            "SELECT hash_value FROM hashes WHERE session_id = ?",
            (session_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return str(row[0])

    # --- Prefixes ---

    async def save_prefix(self, session_id: str, prefix: str) -> None:
        db = self._conn()
        await db.execute(
            "INSERT INTO prefixes (session_id, prefix) VALUES (?, ?)",
            (session_id, prefix),
        )
        await db.commit()

    async def list_prefixes(self, session_id: str) -> list[str]:
        db = self._conn()
        cursor = await db.execute(
            "SELECT prefix FROM prefixes WHERE session_id = ? ORDER BY id",
            (session_id,),
        )
        rows = await cursor.fetchall()
        return [str(r[0]) for r in rows]

    # --- Tool Calls ---

    async def save_tool_call(
        self, turn_id: str, call: dict[str, object]
    ) -> None:
        db = self._conn()
        await db.execute(
            "INSERT INTO tool_calls (turn_id, payload) VALUES (?, ?)",
            (turn_id, json.dumps(call, default=str)),
        )
        await db.commit()

    async def list_tool_calls(
        self, turn_id: str
    ) -> list[dict[str, object]]:
        db = self._conn()
        cursor = await db.execute(
            "SELECT payload FROM tool_calls WHERE turn_id = ? ORDER BY id",
            (turn_id,),
        )
        rows = await cursor.fetchall()
        result: list[dict[str, object]] = []
        for r in rows:
            loaded: object = json.loads(str(r[0]))
            if isinstance(loaded, dict):
                result.append(cast("dict[str, object]", loaded))
        return result

    # --- Tool Results ---

    async def save_tool_result(
        self, turn_id: str, result: dict[str, object]
    ) -> None:
        db = self._conn()
        await db.execute(
            "INSERT INTO tool_results (turn_id, payload) VALUES (?, ?)",
            (turn_id, json.dumps(result, default=str)),
        )
        await db.commit()

    async def list_tool_results(
        self, turn_id: str
    ) -> list[dict[str, object]]:
        db = self._conn()
        cursor = await db.execute(
            "SELECT payload FROM tool_results WHERE turn_id = ? ORDER BY id",
            (turn_id,),
        )
        rows = await cursor.fetchall()
        results: list[dict[str, object]] = []
        for r in rows:
            loaded: object = json.loads(str(r[0]))
            if isinstance(loaded, dict):
                results.append(cast("dict[str, object]", loaded))
        return results

    # --- Metadata ---

    async def save_metadata(
        self, session_id: str, key: str, value: str
    ) -> None:
        if _FORBIDDEN_KEYS.search(key):
            msg = f"Refusing to persist sensitive key: {key}"
            raise ValueError(msg)
        db = self._conn()
        await db.execute(
            """INSERT OR REPLACE INTO metadata (session_id, key, value)
               VALUES (?, ?, ?)""",
            (session_id, key, value),
        )
        await db.commit()

    async def get_metadata(
        self, session_id: str, key: str
    ) -> str | None:
        db = self._conn()
        cursor = await db.execute(
            "SELECT value FROM metadata WHERE session_id = ? AND key = ?",
            (session_id, key),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return str(row[0])

    # --- Health ---

    async def is_healthy(self) -> bool:
        try:
            db = self._conn()
            cursor = await db.execute("SELECT 1")
            row = await cursor.fetchone()
            return row is not None
        except Exception:  # noqa: BLE001
            return False
