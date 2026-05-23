"""Wire Pty + Hooks end-to-end real text (ISL-84).

Uses PtyTransport stub (not real CC) to prove the full pipeline
from HTTP through to transport events and back.
"""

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


async def test_pty_path_returns_completion(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions",
        json={"model": "claude-code", "messages": [{"role": "user", "content": "hello"}]},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"]["content"] is not None


async def test_hook_callback_accepted(client: AsyncClient):
    resp = await client.post(
        "/hooks/callback",
        json={
            "hook_type": "tool_result",
            "session_id": "s1",
            "turn_id": "t1",
            "payload": {"result": "ok"},
        },
    )
    assert resp.status_code == 200
