"""Tests for Hook Receiver (ISL-82)."""


import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "t")
    monkeypatch.setenv("GATEWAY_INTERNAL_TOKEN", "int")
    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_hook_endpoint_accepts_post(client: AsyncClient):
    resp = await client.post(
        "/hooks/callback",
        json={
            "hook_type": "notification",
            "session_id": "s1",
            "turn_id": "t1",
            "payload": {"text": "done"},
        },
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"


async def test_hook_rejects_invalid_payload(client: AsyncClient):
    resp = await client.post(
        "/hooks/callback",
        json={"invalid": "data"},
    )
    assert resp.status_code == 422
