"""State phase gate section 35 acceptance suite (ISL-97).

Integration tests validating all Fase 2 state/routing features work together:
- Canonicalization + prefix hashing
- Session routing with last-message match
- Longest-prefix match
- PreCompact/PostCompact hash invalidation
- SQLite persistence
- Dirty-state enforcement
"""

import pytest

from gateway.compat.types import TurnInput, TurnMessage
from gateway.domain.session import Session, SessionState
from gateway.domain.state_machine import (
    InvalidTransitionError,
    SessionStateMachine,
)
from gateway.persistence.memory import InMemoryStore
from gateway.persistence.sqlite import SQLiteStore
from gateway.routing.canonicalize import canonicalize_messages
from gateway.routing.compact import post_compact, pre_compact
from gateway.routing.dirty import (
    DirtySessionError,
    enforce_not_dirty,
    mark_dirty,
    reset_dirty,
)
from gateway.routing.prefix_hash import hash_prefix
from gateway.routing.prefix_match import find_best_prefix_match
from gateway.routing.router import SessionRouter

# --- Helpers ---

def _session(
    sid: str = "s1",
    state: SessionState = SessionState.READY,
) -> Session:
    return Session(
        id=sid,
        state=state,
        working_dir="/tmp",
        model_id="claude-code",
        permission_mode="default",
    )


def _turn(content: str, model: str = "claude-code") -> TurnInput:
    return TurnInput(
        model=model,
        messages=[TurnMessage(role="user", content=content)],
    )


def _multi_turn(*contents: str) -> TurnInput:
    msgs = []
    roles = ["user", "assistant"]
    for i, c in enumerate(contents):
        msgs.append(TurnMessage(role=roles[i % 2], content=c))
    return TurnInput(model="claude-code", messages=msgs)


# === E2E: Canonicalize -> Hash -> Route ===

class TestCanonicalizationHashingPipeline:
    """Verify that canonicalization feeds into hashing deterministically."""

    def test_canonicalized_messages_produce_stable_hash(self) -> None:
        m1 = [TurnMessage(role="USER", content="  hello  ")]
        m2 = [TurnMessage(role="user", content="hello")]
        h1 = hash_prefix(canonicalize_messages(m1))
        h2 = hash_prefix(canonicalize_messages(m2))
        assert h1 == h2

    def test_non_canonical_messages_produce_different_hash(self) -> None:
        """Raw hashing without canonicalization treats whitespace differently."""
        m1 = [TurnMessage(role="USER", content="  hello  ")]
        m2 = [TurnMessage(role="user", content="hello")]
        h1 = hash_prefix(m1)
        h2 = hash_prefix(m2)
        assert h1 != h2

    def test_tool_call_sorting_produces_stable_hash(self) -> None:
        tc_a = [
            {"function": {"name": "a_tool", "arguments": "{}"}},
            {"function": {"name": "z_tool", "arguments": "{}"}},
        ]
        tc_z = [
            {"function": {"name": "z_tool", "arguments": "{}"}},
            {"function": {"name": "a_tool", "arguments": "{}"}},
        ]
        m1 = [TurnMessage(role="assistant", tool_calls=tc_a)]
        m2 = [TurnMessage(role="assistant", tool_calls=tc_z)]
        h1 = hash_prefix(canonicalize_messages(m1))
        h2 = hash_prefix(canonicalize_messages(m2))
        assert h1 == h2


# === E2E: Router + Prefix Match ===

class TestRouterWithPrefixMatch:
    async def test_router_creates_then_reuses_session(self) -> None:
        store = InMemoryStore()
        router = SessionRouter(store=store)
        d1 = await router.route(_turn("hello"))
        assert d1.reason == "created"

        d2 = await router.route(_turn("hello"))
        assert d2.reason == "reused"
        assert d2.session_id == d1.session_id

    async def test_router_hash_key_stable_after_canonicalization(self) -> None:
        store = InMemoryStore()
        router = SessionRouter(store=store)
        d1 = await router.route(
            TurnInput(
                model="claude-code",
                messages=[TurnMessage(role="USER", content="  hello  ")],
            )
        )
        d2 = await router.route(
            TurnInput(
                model="claude-code",
                messages=[TurnMessage(role="user", content="hello")],
            )
        )
        assert d1.hash_key == d2.hash_key

    async def test_router_with_multi_turn_continuation(self) -> None:
        store = InMemoryStore()
        router = SessionRouter(store=store)

        # Start session with single message
        d1 = await router.route(_turn("what is python?"))

        # Continue with expanded conversation
        d2 = await router.route(
            _multi_turn(
                "what is python?",
                "Python is a programming language.",
                "tell me more",
            )
        )
        assert d2.session_id == d1.session_id
        assert d2.reason == "reused"

    async def test_prefix_match_selects_longest(self) -> None:
        """Verify longest-prefix selection across multiple sessions."""
        prefixes = {
            "sess-short": [
                TurnMessage(role="user", content="hello"),
            ],
            "sess-long": [
                TurnMessage(role="user", content="hello"),
                TurnMessage(role="assistant", content="hi there"),
            ],
        }
        incoming = [
            TurnMessage(role="user", content="hello"),
            TurnMessage(role="assistant", content="hi there"),
            TurnMessage(role="user", content="what next?"),
        ]
        result = find_best_prefix_match(incoming, prefixes)
        assert result == "sess-long"


# === E2E: Compact + Hash ===

class TestCompactHashIntegration:
    def test_full_compact_cycle(self) -> None:
        """pre_compact -> post_compact produces valid rehashed session."""
        session = _session()
        session.current_hash = hash_prefix(
            [TurnMessage(role="user", content="original")]
        )
        original_hash = session.current_hash

        # Pre-compact: invalidate hash
        compacted = pre_compact(session)
        assert compacted.current_hash is None
        assert compacted.state == SessionState.COMPACTED

        # Post-compact: recalculate from new prefix
        new_prefix = [TurnMessage(role="user", content="compacted summary")]
        ready = post_compact(compacted, new_prefix)
        assert ready.state == SessionState.READY
        assert ready.current_hash is not None
        assert ready.current_hash != original_hash

    def test_compact_preserves_known_prefixes(self) -> None:
        session = _session()
        session.known_prefixes = ["prefix1"]
        compacted = pre_compact(session)
        ready = post_compact(
            compacted,
            [TurnMessage(role="user", content="new")],
        )
        assert len(ready.known_prefixes) == 2
        assert ready.known_prefixes[0] == "prefix1"

    def test_compact_rejected_for_dirty_session(self) -> None:
        session = _session(state=SessionState.DIRTY)
        with pytest.raises(ValueError, match="dirty"):
            pre_compact(session)


# === E2E: Dirty State + Router ===

class TestDirtyStateEnforcement:
    def test_dirty_blocks_turn_start_via_state_machine(self) -> None:
        session = _session(state=SessionState.DIRTY)
        with pytest.raises(InvalidTransitionError):
            SessionStateMachine.transition(session, "turn_started")

    def test_enforce_not_dirty_raises(self) -> None:
        session = mark_dirty(_session(), reason="timeout")
        with pytest.raises(DirtySessionError, match="timeout"):
            enforce_not_dirty(session)

    def test_reset_then_enforce_passes(self) -> None:
        dirty = mark_dirty(_session(), reason="timeout")
        clean = reset_dirty(dirty)
        enforce_not_dirty(clean)  # Should not raise

    def test_dirty_allows_reset_transition(self) -> None:
        session = _session(state=SessionState.DIRTY)
        new_state = SessionStateMachine.transition(session, "reset")
        assert new_state == SessionState.READY

    def test_dirty_allows_stop_transition(self) -> None:
        session = _session(state=SessionState.DIRTY)
        new_state = SessionStateMachine.transition(session, "stop")
        assert new_state == SessionState.STOPPING


# === E2E: SQLite Persistence ===

class TestSQLitePersistenceIntegration:
    async def test_session_roundtrip(self) -> None:
        store = SQLiteStore(":memory:")
        await store.initialize()
        try:
            session = _session()
            await store.save_session(session)
            loaded = await store.get_session("s1")
            assert loaded is not None
            assert loaded.id == "s1"
            assert loaded.state == SessionState.READY
        finally:
            await store.close()

    async def test_hash_roundtrip(self) -> None:
        store = SQLiteStore(":memory:")
        await store.initialize()
        try:
            h = hash_prefix([TurnMessage(role="user", content="test")])
            await store.save_hash("s1", h)
            loaded = await store.get_hash("s1")
            assert loaded == h
        finally:
            await store.close()

    async def test_prefix_roundtrip(self) -> None:
        store = SQLiteStore(":memory:")
        await store.initialize()
        try:
            await store.save_prefix("s1", "prefix_hash_1")
            await store.save_prefix("s1", "prefix_hash_2")
            loaded = await store.list_prefixes("s1")
            assert loaded == ["prefix_hash_1", "prefix_hash_2"]
        finally:
            await store.close()

    async def test_router_with_sqlite_backend(self) -> None:
        store = SQLiteStore(":memory:")
        await store.initialize()
        try:
            router = SessionRouter(store=store)
            d1 = await router.route(_turn("hello"))
            assert d1.reason == "created"

            d2 = await router.route(_turn("hello"))
            assert d2.reason == "reused"
            assert d2.session_id == d1.session_id
        finally:
            await store.close()


# === E2E: Full Lifecycle ===

class TestFullLifecycle:
    async def test_create_route_dirty_reset_compact(self) -> None:
        """Walk through the complete Fase 2 lifecycle."""
        store = InMemoryStore()
        router = SessionRouter(store=store)

        # 1. Create a session via routing
        d1 = await router.route(_turn("hello"))
        session = await store.get_session(d1.session_id)
        assert session is not None
        assert session.state == SessionState.READY
        assert d1.hash_key is not None

        # 2. Mark dirty (e.g., timeout)
        dirty = mark_dirty(session, reason="timeout")
        await store.save_session(dirty)
        with pytest.raises(DirtySessionError):
            enforce_not_dirty(dirty)

        # 3. Reset
        clean = reset_dirty(dirty)
        await store.save_session(clean)
        enforce_not_dirty(clean)  # Should not raise

        # 4. Pre-compact
        clean.current_hash = d1.hash_key
        compacted = pre_compact(clean)
        assert compacted.current_hash is None

        # 5. Post-compact with new prefix
        ready = post_compact(
            compacted,
            [TurnMessage(role="user", content="summary")],
        )
        assert ready.state == SessionState.READY
        assert ready.current_hash is not None
        await store.save_session(ready)

        # 6. Route again - should still reuse
        d2 = await router.route(_turn("next question"))
        assert d2.session_id == d1.session_id
