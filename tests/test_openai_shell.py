"""Tests for Public OpenAI HTTP shell (ISL-72 acceptance criteria)."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "test-token-123")
    monkeypatch.setenv("GATEWAY_INTERNAL_TOKEN", "internal-token-456")

    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _auth_header(token: str = "test-token-123") -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _valid_chat_payload() -> dict[str, object]:
    return {
        "model": "claude-code",
        "messages": [{"role": "user", "content": "Hello"}],
    }


async def test_chat_completions_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions", json=_valid_chat_payload()
    )
    assert resp.status_code == 401


async def test_chat_completions_rejects_wrong_token(
    client: AsyncClient,
):
    resp = await client.post(
        "/v1/chat/completions",
        json=_valid_chat_payload(),
        headers=_auth_header("wrong-token"),
    )
    assert resp.status_code == 403


async def test_chat_completions_returns_501(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json=_valid_chat_payload(),
        headers=_auth_header(),
    )
    assert resp.status_code == 501
    body = resp.json()
    assert "error" in body
    assert body["error"]["type"] == "not_implemented"


async def test_chat_completions_rejects_invalid_payload(
    client: AsyncClient,
):
    resp = await client.post(
        "/v1/chat/completions",
        json={"model": "claude-code"},  # missing messages
        headers=_auth_header(),
    )
    assert resp.status_code == 422


async def test_chat_completions_tolerates_extra_fields(
    client: AsyncClient,
):
    payload = _valid_chat_payload()
    payload["unknown_field"] = "should be ignored"
    resp = await client.post(
        "/v1/chat/completions",
        json=payload,
        headers=_auth_header(),
    )
    assert resp.status_code == 501


async def test_models_endpoint(client: AsyncClient):
    resp = await client.get("/v1/models", headers=_auth_header())
    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "list"
    assert len(body["data"]) >= 1
    model_ids = [m["id"] for m in body["data"]]
    assert "claude-code" in model_ids


async def test_healthz_returns_200(client: AsyncClient):
    resp = await client.get("/healthz")
    assert resp.status_code == 200
