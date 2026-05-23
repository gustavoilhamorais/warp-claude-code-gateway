"""Tests for detailed health (ISL-129)."""


async def test_detailed_health_ok():
    from gateway.ops.detailed_health import build_detailed_health
    from gateway.persistence.memory import InMemoryStore

    store = InMemoryStore()
    health = await build_detailed_health(
        store=store, transports=["null", "pty"], uptime=42.5
    )
    assert health.status == "ok"
    assert health.storage_ok is True
    assert health.session_count == 0
    assert health.version == "0.1.0"


async def test_detailed_health_to_dict():
    from gateway.ops.detailed_health import build_detailed_health
    from gateway.persistence.memory import InMemoryStore

    store = InMemoryStore()
    health = await build_detailed_health(
        store=store, transports=["null"], uptime=1.0
    )
    d = health.to_dict()
    assert d["status"] == "ok"
    assert isinstance(d["transports"], list)


async def test_detailed_health_with_preflight():
    from gateway.ops.detailed_health import build_detailed_health
    from gateway.persistence.memory import InMemoryStore
    from gateway.transport.preflight import PreflightResult

    store = InMemoryStore()
    preflight = PreflightResult(ok=True, version="1.0.0", auth_mode="oauth")
    health = await build_detailed_health(
        store=store, transports=["pty"], uptime=10.0,
        preflight=preflight,
    )
    d = health.to_dict()
    assert d["preflight"]["ok"] is True  # type: ignore[index]
