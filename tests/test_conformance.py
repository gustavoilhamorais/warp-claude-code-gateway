"""Tests for conformance fixtures (ISL-120, ISL-121, ISL-127)."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GATEWAY_API_TOKEN", "tok")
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
    return {"Authorization": "Bearer tok"}


async def test_basic_chat_conformance(client: AsyncClient):
    from gateway.conformance.basic import (
        BASIC_CHAT_REQUEST,
        validate_completion_shape,
    )

    resp = await client.post(
        "/v1/chat/completions", json=BASIC_CHAT_REQUEST, headers=_h()
    )
    assert resp.status_code == 200
    errors = validate_completion_shape(resp.json())
    assert errors == []


async def test_system_message_conformance(client: AsyncClient):
    from gateway.conformance.basic import SYSTEM_MESSAGE_REQUEST

    resp = await client.post(
        "/v1/chat/completions", json=SYSTEM_MESSAGE_REQUEST, headers=_h()
    )
    assert resp.status_code == 200


async def test_multi_turn_conformance(client: AsyncClient):
    from gateway.conformance.basic import MULTI_TURN_REQUEST

    resp = await client.post(
        "/v1/chat/completions", json=MULTI_TURN_REQUEST, headers=_h()
    )
    assert resp.status_code == 200


async def test_auth_missing_conformance(client: AsyncClient):
    from gateway.conformance.basic import BASIC_CHAT_REQUEST

    resp = await client.post(
        "/v1/chat/completions", json=BASIC_CHAT_REQUEST
    )
    assert resp.status_code == 401


async def test_auth_invalid_conformance(client: AsyncClient):
    from gateway.conformance.basic import BASIC_CHAT_REQUEST

    resp = await client.post(
        "/v1/chat/completions",
        json=BASIC_CHAT_REQUEST,
        headers={"Authorization": "Bearer wrong"},
    )
    assert resp.status_code == 403


def test_state_conformance_valid_transitions():
    from gateway.conformance.state import VALID_SESSION_TRANSITIONS
    from gateway.domain.session import Session
    from gateway.domain.state_machine import SessionStateMachine

    for from_state, event, expected in VALID_SESSION_TRANSITIONS:
        s = Session(
            id="s", state=from_state, working_dir="/tmp",
            model_id="m", permission_mode="d",
        )
        result = SessionStateMachine.transition(s, event)
        assert result == expected, f"{from_state}+{event} -> {result} != {expected}"


def test_state_conformance_invalid_transitions():
    from gateway.conformance.state import INVALID_SESSION_TRANSITIONS
    from gateway.domain.session import Session
    from gateway.domain.state_machine import (
        InvalidTransitionError,
        SessionStateMachine,
    )

    for from_state, event in INVALID_SESSION_TRANSITIONS:
        s = Session(
            id="s", state=from_state, working_dir="/tmp",
            model_id="m", permission_mode="d",
        )
        with pytest.raises(InvalidTransitionError):
            SessionStateMachine.transition(s, event)


def test_error_codes_coverage():
    from gateway.api.errors import ErrorCode

    required = [
        "AUTH_MISSING", "AUTH_INVALID", "MODEL_UNKNOWN",
        "VALIDATION_ERROR", "NOT_IMPLEMENTED", "SERVER_ERROR",
        "SESSION_DIRTY", "TRANSPORT_ERROR", "TIMEOUT",
    ]
    for code in required:
        assert hasattr(ErrorCode, code), f"Missing error code: {code}"
