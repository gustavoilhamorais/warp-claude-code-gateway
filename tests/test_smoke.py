"""Smoke tests for the gateway bootstrap (ISL-80 acceptance criteria)."""

import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    from gateway.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_root_returns_200(client: AsyncClient):
    resp = await client.get("/")
    assert resp.status_code == 200
    body = resp.json()
    assert "status" in body
    assert body["status"] == "ok"


async def test_config_loads_from_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_HOST", "0.0.0.0")
    monkeypatch.setenv("GATEWAY_PORT", "9999")
    monkeypatch.setenv("GATEWAY_LOG_LEVEL", "DEBUG")

    from gateway.config import Settings

    settings = Settings()
    assert settings.host == "0.0.0.0"
    assert settings.port == 9999
    assert settings.log_level == "DEBUG"


async def test_config_defaults(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("GATEWAY_HOST", raising=False)
    monkeypatch.delenv("GATEWAY_PORT", raising=False)
    monkeypatch.delenv("GATEWAY_LOG_LEVEL", raising=False)

    from gateway.config import Settings

    settings = Settings()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.log_level == "INFO"


def test_structured_logging_outputs_json(capsys: pytest.CaptureFixture[str]):
    from gateway.logging import setup_logging

    setup_logging(level="INFO")
    logger = logging.getLogger("gateway.test")
    logger.info("test message", extra={"request_id": "abc123"})

    captured = capsys.readouterr()
    line = captured.err.strip().split("\n")[-1]
    record = json.loads(line)
    assert record["message"] == "test message"
    assert record["request_id"] == "abc123"
    assert "timestamp" in record
    assert record["logger"] == "gateway.test"
