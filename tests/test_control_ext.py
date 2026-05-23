"""Tests for control plane extensions (ISL-124)."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "pub")
    monkeypatch.setenv("GATEWAY_INTERNAL_TOKEN", "admin")
    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _h() -> dict[str, str]:
    return {"Authorization": "Bearer admin"}


async def test_delete_session(client: AsyncClient):
    resp = await client.delete("/internal/sessions/nonexistent", headers=_h())
    assert resp.status_code == 200


async def test_abort_session_not_found(client: AsyncClient):
    resp = await client.post("/internal/sessions/x/abort", headers=_h())
    assert resp.status_code == 404
