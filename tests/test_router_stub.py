"""Tests for Router stub + persistence integration (ISL-75)."""

from gateway.compat.types import TurnInput, TurnMessage


def _turn_input() -> TurnInput:
    return TurnInput(
        model="claude-code",
        messages=[TurnMessage(role="user", content="hi")],
    )


async def test_route_creates_session_first_call():
    from gateway.persistence.memory import InMemoryStore
    from gateway.routing.router import SessionRouter

    store = InMemoryStore()
    router = SessionRouter(store=store)
    decision = await router.route(_turn_input())
    assert decision.session_id is not None
    assert decision.reason == "created"


async def test_route_reuses_session_on_subsequent():
    from gateway.persistence.memory import InMemoryStore
    from gateway.routing.router import SessionRouter

    store = InMemoryStore()
    router = SessionRouter(store=store)
    d1 = await router.route(_turn_input())
    d2 = await router.route(_turn_input())
    assert d1.session_id == d2.session_id
    assert d2.reason == "reused"


async def test_route_decision_has_hash_key():
    from gateway.persistence.memory import InMemoryStore
    from gateway.routing.router import SessionRouter

    store = InMemoryStore()
    router = SessionRouter(store=store)
    decision = await router.route(_turn_input())
    assert hasattr(decision, "hash_key")


async def test_session_persisted_after_route():
    from gateway.persistence.memory import InMemoryStore
    from gateway.routing.router import SessionRouter

    store = InMemoryStore()
    router = SessionRouter(store=store)
    decision = await router.route(_turn_input())
    session = await store.get_session(decision.session_id)
    assert session is not None
