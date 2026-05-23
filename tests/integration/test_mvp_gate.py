"""MVP gate — §34 acceptance suite (ISL-90).

Validates all Fase 0/1 components work together as a cohesive system.
"""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "mvp-token")
    monkeypatch.setenv("GATEWAY_INTERNAL_TOKEN", "admin-token")
    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["storage_ok"] is True


async def test_models_endpoint(client: AsyncClient):
    resp = await client.get(
        "/v1/models", headers={"Authorization": "Bearer mvp-token"}
    )
    assert resp.status_code == 200
    assert len(resp.json()["data"]) >= 1


async def test_chat_completion_roundtrip(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json={"model": "claude-code", "messages": [{"role": "user", "content": "test"}]},
        headers={"Authorization": "Bearer mvp-token"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["finish_reason"] == "stop"


async def test_auth_enforcement(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json={"model": "claude-code", "messages": [{"role": "user", "content": "x"}]},
    )
    assert resp.status_code == 401


async def test_internal_auth_separation(client: AsyncClient):
    resp = await client.get(
        "/internal/sessions",
        headers={"Authorization": "Bearer mvp-token"},
    )
    assert resp.status_code == 403

    resp = await client.get(
        "/internal/sessions",
        headers={"Authorization": "Bearer admin-token"},
    )
    assert resp.status_code == 200


async def test_hook_receiver(client: AsyncClient):
    resp = await client.post(
        "/hooks/callback",
        json={
            "hook_type": "notification",
            "session_id": "s1",
            "turn_id": "t1",
            "payload": {},
        },
    )
    assert resp.status_code == 200
