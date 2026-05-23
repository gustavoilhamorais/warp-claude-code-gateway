"""Tests for session router with last-message match (ISL-100)."""

from gateway.compat.types import TurnInput, TurnMessage
from gateway.domain.session import Session, SessionState
from gateway.persistence.memory import InMemoryStore
from gateway.routing.router import SessionRouter


def _turn(content: str = "hi", model: str = "claude-code") -> TurnInput:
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


async def test_last_message_match_reuses_session() -> None:
    """When last message content matches, reuse that session."""
    store = InMemoryStore()
    router = SessionRouter(store=store)

    # Create a session with first turn
    d1 = await router.route(_turn("hello"))
    # Simulate the session having the last message stored
    session = await store.get_session(d1.session_id)
    assert session is not None

    # Second turn with continuation (same beginning + new message)
    turn2 = TurnInput(
        model="claude-code",
        messages=[
            TurnMessage(role="user", content="hello"),
            TurnMessage(role="assistant", content="hi there"),
            TurnMessage(role="user", content="next question"),
        ],
    )
    d2 = await router.route(turn2)
    # Should reuse the same session since it matches by last seen content
    assert d2.session_id == d1.session_id
    assert d2.reason == "reused"


async def test_creates_new_session_when_no_match() -> None:
    """Completely different conversation creates a new session."""
    store = InMemoryStore()
    router = SessionRouter(store=store)

    d1 = await router.route(_turn("hello"))

    # Reset the router's current session to force matching logic
    router._current_session_id = None

    d2 = await router.route(_turn("completely different"))
    assert d2.reason == "created"
    assert d2.session_id != d1.session_id


async def test_route_populates_hash_key() -> None:
    """Route decisions include the hash key."""
    store = InMemoryStore()
    router = SessionRouter(store=store)
    decision = await router.route(_turn("hello"))
    assert decision.hash_key is not None
    assert len(decision.hash_key) == 64  # SHA-256 hex


async def test_route_stores_last_messages() -> None:
    """Router stores the last messages for later matching."""
    store = InMemoryStore()
    router = SessionRouter(store=store)
    await router.route(_turn("hello"))
    # The router should track last messages internally
    assert router._session_messages is not None
