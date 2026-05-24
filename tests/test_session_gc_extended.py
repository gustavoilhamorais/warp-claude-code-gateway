"""Extended tests for SessionGC: expired sessions, max_sessions, edges."""

from datetime import UTC, datetime, timedelta

from gateway.domain.session import Session, SessionState
from gateway.ops.session_gc import SessionGC
from gateway.persistence.memory import InMemoryStore


def _session(
    sid: str,
    *,
    age_seconds: int = 0,
    idle_seconds: int | None = None,
) -> Session:
    created = datetime.now(UTC) - timedelta(seconds=age_seconds)
    updated = (
        datetime.now(UTC) - timedelta(seconds=idle_seconds)
        if idle_seconds is not None
        else created
    )
    return Session(
        id=sid,
        state=SessionState.READY,
        working_dir="/tmp",
        model_id="m",
        permission_mode="d",
        created_at=created,
        updated_at=updated,
    )


async def test_no_sessions_to_collect():
    store = InMemoryStore()
    gc = SessionGC(store=store, max_sessions=10, max_idle_seconds=3600)
    removed = await gc.collect()
    assert removed == []


async def test_remove_expired_sessions_past_max_idle():
    store = InMemoryStore()
    await store.save_session(_session("expired1", idle_seconds=7200))
    await store.save_session(_session("expired2", idle_seconds=5000))
    await store.save_session(_session("fresh", idle_seconds=10))

    gc = SessionGC(store=store, max_idle_seconds=3600)
    removed = await gc.collect()

    assert sorted(removed) == ["expired1", "expired2"]
    assert await store.get_session("expired1") is None
    assert await store.get_session("expired2") is None
    assert await store.get_session("fresh") is not None


async def test_keep_non_expired_sessions():
    store = InMemoryStore()
    await store.save_session(_session("a", idle_seconds=0))
    await store.save_session(_session("b", idle_seconds=1800))
    await store.save_session(_session("c", idle_seconds=3599))

    gc = SessionGC(store=store, max_idle_seconds=3600)
    removed = await gc.collect()

    assert removed == []
    assert len(await store.list_sessions()) == 3


async def test_enforce_max_sessions_removes_oldest():
    store = InMemoryStore()
    await store.save_session(_session("oldest", age_seconds=100))
    await store.save_session(_session("middle", age_seconds=50))
    await store.save_session(_session("newest", age_seconds=10))
    await store.save_session(_session("extra", age_seconds=200))

    gc = SessionGC(store=store, max_sessions=2, max_idle_seconds=999999)
    removed = await gc.collect()

    assert len(removed) == 2
    remaining_ids = {s.id for s in await store.list_sessions()}
    assert "newest" in remaining_ids
    assert "middle" in remaining_ids
    assert "oldest" not in remaining_ids
    assert "extra" not in remaining_ids


async def test_combined_expired_and_over_limit():
    store = InMemoryStore()
    await store.save_session(_session("expired_old", age_seconds=5000, idle_seconds=5000))
    await store.save_session(_session("expired_mid", age_seconds=3000, idle_seconds=4000))
    await store.save_session(_session("alive_old", age_seconds=2000, idle_seconds=100))
    await store.save_session(_session("alive_mid", age_seconds=1000, idle_seconds=50))
    await store.save_session(_session("alive_new", age_seconds=10, idle_seconds=10))

    gc = SessionGC(store=store, max_sessions=2, max_idle_seconds=3600)
    removed = await gc.collect()

    assert "expired_old" in removed
    assert "expired_mid" in removed
    assert len(removed) >= 3
    remaining = await store.list_sessions()
    assert len(remaining) == 2


async def test_exactly_at_max_sessions():
    store = InMemoryStore()
    for i in range(3):
        await store.save_session(_session(f"s{i}", age_seconds=i * 10))

    gc = SessionGC(store=store, max_sessions=3, max_idle_seconds=999999)
    removed = await gc.collect()

    assert removed == []
    assert len(await store.list_sessions()) == 3


async def test_session_just_at_idle_threshold():
    store = InMemoryStore()
    threshold = 3600
    await store.save_session(_session("boundary", idle_seconds=threshold))
    await store.save_session(_session("just_under", idle_seconds=threshold - 1))

    gc = SessionGC(store=store, max_idle_seconds=threshold)
    removed = await gc.collect()

    assert "boundary" in removed
    assert "just_under" not in removed