"""Tests for SQLite persistence backend (ISL-104)."""

import pytest

from gateway.domain.session import Session, SessionState
from gateway.domain.turn import Turn
from gateway.events.types import TextDelta, TurnStarted
from gateway.persistence.sqlite import SQLiteStore


@pytest.fixture
async def store() -> SQLiteStore:  # type: ignore[misc]
    s = SQLiteStore(":memory:")
    await s.initialize()
    return s


async def test_save_and_get_session(store: SQLiteStore) -> None:
    s = Session(
        id="s1",
        state=SessionState.READY,
        working_dir="/tmp",
        model_id="m",
        permission_mode="default",
    )
    await store.save_session(s)
    result = await store.get_session("s1")
    assert result is not None
    assert result.id == "s1"
    assert result.state == SessionState.READY
    assert result.working_dir == "/tmp"
    assert result.model_id == "m"


async def test_list_sessions(store: SQLiteStore) -> None:
    kw = {"working_dir": "/tmp", "model_id": "m", "permission_mode": "d"}
    s1 = Session(id="s1", state=SessionState.READY, **kw)
    s2 = Session(id="s2", state=SessionState.BUSY, **kw)
    await store.save_session(s1)
    await store.save_session(s2)
    result = await store.list_sessions()
    assert len(result) == 2


async def test_delete_session(store: SQLiteStore) -> None:
    s = Session(
        id="s1", state=SessionState.READY, working_dir="/tmp",
        model_id="m", permission_mode="d",
    )
    await store.save_session(s)
    await store.delete_session("s1")
    assert await store.get_session("s1") is None


async def test_get_nonexistent_session(store: SQLiteStore) -> None:
    result = await store.get_session("nonexistent")
    assert result is None


async def test_save_and_get_turn(store: SQLiteStore) -> None:
    t = Turn(id="t1", session_id="s1")
    await store.save_turn(t)
    result = await store.get_turn("t1")
    assert result is not None
    assert result.session_id == "s1"


async def test_list_turns_for_session(store: SQLiteStore) -> None:
    await store.save_turn(Turn(id="t1", session_id="s1"))
    await store.save_turn(Turn(id="t2", session_id="s1"))
    await store.save_turn(Turn(id="t3", session_id="s2"))
    result = await store.list_turns("s1")
    assert len(result) == 2


async def test_save_and_list_events(store: SQLiteStore) -> None:
    e1 = TurnStarted(session_id="s1", turn_id="t1")
    e2 = TextDelta(session_id="s1", turn_id="t1", text="hi")
    await store.save_event(e1)
    await store.save_event(e2)
    result = await store.list_events("t1")
    assert len(result) == 2


async def test_save_and_get_hash(store: SQLiteStore) -> None:
    await store.save_hash("s1", "abc123")
    result = await store.get_hash("s1")
    assert result == "abc123"


async def test_overwrite_hash(store: SQLiteStore) -> None:
    await store.save_hash("s1", "abc123")
    await store.save_hash("s1", "def456")
    result = await store.get_hash("s1")
    assert result == "def456"


async def test_get_nonexistent_hash(store: SQLiteStore) -> None:
    result = await store.get_hash("nonexistent")
    assert result is None


async def test_save_and_list_prefixes(store: SQLiteStore) -> None:
    await store.save_prefix("s1", "prefix1")
    await store.save_prefix("s1", "prefix2")
    result = await store.list_prefixes("s1")
    assert result == ["prefix1", "prefix2"]


async def test_save_and_list_tool_calls(store: SQLiteStore) -> None:
    await store.save_tool_call("t1", {"tool": "bash", "input": "ls"})
    await store.save_tool_call("t1", {"tool": "read", "input": "f.py"})
    result = await store.list_tool_calls("t1")
    assert len(result) == 2


async def test_save_and_list_tool_results(store: SQLiteStore) -> None:
    await store.save_tool_result("t1", {"tool": "bash", "output": "ok"})
    result = await store.list_tool_results("t1")
    assert len(result) == 1


async def test_save_and_get_metadata(store: SQLiteStore) -> None:
    await store.save_metadata("s1", "model_used", "claude-code")
    result = await store.get_metadata("s1", "model_used")
    assert result == "claude-code"


async def test_does_not_persist_api_keys(store: SQLiteStore) -> None:
    with pytest.raises(ValueError, match="api_key|authorization|token"):
        await store.save_metadata("s1", "api_key", "secret")

    with pytest.raises(ValueError, match="api_key|authorization|token"):
        await store.save_metadata("s1", "authorization", "Bearer xxx")


async def test_storage_health(store: SQLiteStore) -> None:
    assert await store.is_healthy() is True


async def test_update_session(store: SQLiteStore) -> None:
    s = Session(
        id="s1", state=SessionState.READY, working_dir="/tmp",
        model_id="m", permission_mode="default",
    )
    await store.save_session(s)
    s.state = SessionState.BUSY
    await store.save_session(s)
    result = await store.get_session("s1")
    assert result is not None
    assert result.state == SessionState.BUSY


async def test_metadata_overwrite(store: SQLiteStore) -> None:
    await store.save_metadata("s1", "key", "val1")
    await store.save_metadata("s1", "key", "val2")
    result = await store.get_metadata("s1", "key")
    assert result == "val2"


async def test_get_nonexistent_metadata(store: SQLiteStore) -> None:
    result = await store.get_metadata("s1", "nope")
    assert result is None
