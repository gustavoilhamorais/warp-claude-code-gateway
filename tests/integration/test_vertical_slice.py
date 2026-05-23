"""Integration test: full vertical slice (ISL-69 acceptance criteria)."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "test-token")

    import importlib

    import gateway.config
    importlib.reload(gateway.config)
    import gateway.main
    importlib.reload(gateway.main)
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def _headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-token"}


async def test_chat_completion_returns_200(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json={
            "model": "claude-code",
            "messages": [{"role": "user", "content": "Hello"}],
        },
        headers=_headers(),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"
    assert body["model"] == "claude-code"
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert body["choices"][0]["message"]["content"] is not None
    assert len(body["choices"][0]["message"]["content"]) > 0
    assert "usage" in body
    assert "id" in body


async def test_no_raw_tui_in_response(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json={
            "model": "claude-code",
            "messages": [{"role": "user", "content": "test"}],
        },
        headers=_headers(),
    )
    body = resp.json()
    content = body["choices"][0]["message"]["content"]
    assert "\x1b[" not in content
    assert "\x1b(" not in content
