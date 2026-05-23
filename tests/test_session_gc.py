"""Tests for session GC + resource limits (ISL-130)."""

from datetime import UTC, datetime, timedelta

from gateway.domain.session import Session, SessionState


def _session(
    sid: str, *, age_seconds: int = 0
) -> Session:
    created = datetime.now(UTC) - timedelta(seconds=age_seconds)
    return Session(
        id=sid, state=SessionState.READY, working_dir="/tmp",
        model_id="m", permission_mode="d",
        created_at=created, updated_at=created,
    )


async def test_gc_removes_expired_sessions():
    from gateway.ops.session_gc import SessionGC
    from gateway.persistence.memory import InMemoryStore

    store = InMemoryStore()
    await store.save_session(_session("old", age_seconds=7200))
    await store.save_session(_session("new", age_seconds=10))

    gc = SessionGC(store=store, max_idle_seconds=3600)
    removed = await gc.collect()

    assert "old" in removed
    assert "new" not in removed
    assert await store.get_session("old") is None
    assert await store.get_session("new") is not None


async def test_gc_enforces_max_sessions():
    from gateway.ops.session_gc import SessionGC
    from gateway.persistence.memory import InMemoryStore

    store = InMemoryStore()
    for i in range(5):
        await store.save_session(_session(f"s{i}", age_seconds=i * 10))

    gc = SessionGC(store=store, max_sessions=3, max_idle_seconds=99999)
    removed = await gc.collect()

    assert len(removed) == 2
    remaining = await store.list_sessions()
    assert len(remaining) == 3


async def test_gc_no_sessions_to_remove():
    from gateway.ops.session_gc import SessionGC
    from gateway.persistence.memory import InMemoryStore

    store = InMemoryStore()
    await store.save_session(_session("s1"))

    gc = SessionGC(store=store, max_sessions=10, max_idle_seconds=3600)
    removed = await gc.collect()
    assert removed == []
