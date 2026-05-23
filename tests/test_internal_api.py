"""Tests for internal control plane skeleton (ISL-76)."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "public-token")
    monkeypatch.setenv("GATEWAY_INTERNAL_TOKEN", "internal-token")
    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _internal_headers() -> dict[str, str]:
    return {"Authorization": "Bearer internal-token"}


def _public_headers() -> dict[str, str]:
    return {"Authorization": "Bearer public-token"}


async def test_list_sessions(client: AsyncClient):
    resp = await client.get(
        "/internal/sessions", headers=_internal_headers()
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_internal_requires_internal_token(
    client: AsyncClient,
):
    resp = await client.get("/internal/sessions")
    assert resp.status_code == 401


async def test_public_token_rejected_on_internal(
    client: AsyncClient,
):
    resp = await client.get(
        "/internal/sessions", headers=_public_headers()
    )
    assert resp.status_code == 403
