"""Tests for Persistence interface + in-memory backend (ISL-79)."""

import pytest


@pytest.fixture
def store():
    from gateway.persistence.memory import InMemoryStore

    return InMemoryStore()


async def test_save_and_get_session(store):  # type: ignore[no-untyped-def]
    from gateway.domain.session import Session, SessionState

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


async def test_list_sessions(store):  # type: ignore[no-untyped-def]
    from gateway.domain.session import Session, SessionState

    kw = {"working_dir": "/tmp", "model_id": "m", "permission_mode": "d"}
    s1 = Session(id="s1", state=SessionState.READY, **kw)
    s2 = Session(id="s2", state=SessionState.BUSY, **kw)
    await store.save_session(s1)
    await store.save_session(s2)
    result = await store.list_sessions()
    assert len(result) == 2


async def test_delete_session(store):  # type: ignore[no-untyped-def]
    from gateway.domain.session import Session, SessionState

    s = Session(
        id="s1", state=SessionState.READY, working_dir="/tmp",
        model_id="m", permission_mode="d",
    )
    await store.save_session(s)
    await store.delete_session("s1")
    assert await store.get_session("s1") is None


async def test_save_and_get_turn(store):  # type: ignore[no-untyped-def]
    from gateway.domain.turn import Turn

    t = Turn(id="t1", session_id="s1")
    await store.save_turn(t)
    result = await store.get_turn("t1")
    assert result is not None
    assert result.session_id == "s1"


async def test_list_turns_for_session(store):  # type: ignore[no-untyped-def]
    from gateway.domain.turn import Turn

    await store.save_turn(Turn(id="t1", session_id="s1"))
    await store.save_turn(Turn(id="t2", session_id="s1"))
    await store.save_turn(Turn(id="t3", session_id="s2"))
    result = await store.list_turns("s1")
    assert len(result) == 2


async def test_save_and_list_events(store):  # type: ignore[no-untyped-def]
    from gateway.events.types import TextDelta, TurnStarted

    e1 = TurnStarted(session_id="s1", turn_id="t1")
    e2 = TextDelta(session_id="s1", turn_id="t1", text="hi")
    await store.save_event(e1)
    await store.save_event(e2)
    result = await store.list_events("t1")
    assert len(result) == 2


async def test_save_and_get_hash(store):  # type: ignore[no-untyped-def]
    await store.save_hash("s1", "abc123")
    result = await store.get_hash("s1")
    assert result == "abc123"


async def test_save_and_list_prefixes(store):  # type: ignore[no-untyped-def]
    await store.save_prefix("s1", "prefix1")
    await store.save_prefix("s1", "prefix2")
    result = await store.list_prefixes("s1")
    assert result == ["prefix1", "prefix2"]


async def test_save_and_list_tool_calls(store):  # type: ignore[no-untyped-def]
    await store.save_tool_call("t1", {"tool": "bash", "input": "ls"})
    await store.save_tool_call("t1", {"tool": "read", "input": "f.py"})
    result = await store.list_tool_calls("t1")
    assert len(result) == 2


async def test_save_and_list_tool_results(store):  # type: ignore[no-untyped-def]
    await store.save_tool_result("t1", {"tool": "bash", "output": "ok"})
    result = await store.list_tool_results("t1")
    assert len(result) == 1


async def test_save_and_get_metadata(store):  # type: ignore[no-untyped-def]
    await store.save_metadata("s1", "model_used", "claude-code")
    result = await store.get_metadata("s1", "model_used")
    assert result == "claude-code"


async def test_does_not_persist_api_keys(store):  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError, match="api_key|authorization|token"):
        await store.save_metadata("s1", "api_key", "secret")

    with pytest.raises(ValueError, match="api_key|authorization|token"):
        await store.save_metadata("s1", "authorization", "Bearer xxx")


async def test_storage_health(store):  # type: ignore[no-untyped-def]
    assert await store.is_healthy() is True
