"""Real-Warp integration test harness (ISL-128).

These tests simulate Warp's actual request patterns against the gateway.
They run against the in-memory/null-transport stack — real CC is not required.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from tests.fixtures.warp_payloads import (
    CHAT_WITH_HISTORY,
    CHAT_WITH_SYSTEM,
    SIMPLE_CHAT,
    TOOL_RESULT_FOLLOWUP,
)


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "warp-test")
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
    return {"Authorization": "Bearer warp-test"}


async def test_simple_chat(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions", json=SIMPLE_CHAT, headers=_h()
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"


async def test_chat_with_system(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions", json=CHAT_WITH_SYSTEM, headers=_h()
    )
    assert resp.status_code == 200


async def test_chat_with_history(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions", json=CHAT_WITH_HISTORY, headers=_h()
    )
    assert resp.status_code == 200


async def test_tool_result_followup(client: AsyncClient):
    resp = await client.post(
        "/v1/chat/completions", json=TOOL_RESULT_FOLLOWUP, headers=_h()
    )
    assert resp.status_code == 200


async def test_sequential_turns(client: AsyncClient):
    for i in range(3):
        resp = await client.post(
            "/v1/chat/completions",
            json={
                "model": "claude-code",
                "messages": [
                    {"role": "user", "content": f"Turn {i}"}
                ],
            },
            headers=_h(),
        )
        assert resp.status_code == 200
