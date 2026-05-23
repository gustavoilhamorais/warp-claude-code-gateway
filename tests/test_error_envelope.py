"""Tests for error envelope + codes infrastructure (ISL-133)."""

import json


def test_error_envelope_openai_shape():
    from gateway.api.errors import ErrorEnvelope

    env = ErrorEnvelope(
        type="invalid_request_error",
        message="Missing model",
        code="model_required",
    )
    result = env.to_dict()
    assert "error" in result
    assert result["error"]["type"] == "invalid_request_error"
    assert result["error"]["message"] == "Missing model"
    assert result["error"]["code"] == "model_required"


def test_error_envelope_serializes_to_json():
    from gateway.api.errors import ErrorEnvelope

    env = ErrorEnvelope(type="server_error", message="oops")
    raw = json.dumps(env.to_dict())
    parsed = json.loads(raw)
    assert parsed["error"]["type"] == "server_error"


def test_error_codes_exist():
    from gateway.api.errors import ErrorCode

    codes = [
        "AUTH_MISSING", "AUTH_INVALID", "MODEL_UNKNOWN",
        "VALIDATION_ERROR", "NOT_IMPLEMENTED", "SERVER_ERROR",
        "SESSION_DIRTY", "TRANSPORT_ERROR", "TIMEOUT",
    ]
    for code in codes:
        assert hasattr(ErrorCode, code)


def test_map_exception_auth_error():
    from fastapi import HTTPException

    from gateway.api.errors import map_exception_to_envelope

    exc = HTTPException(status_code=401, detail="Missing token")
    env = map_exception_to_envelope(exc)
    assert env.type == "authentication_error"


def test_map_exception_generic():
    from gateway.api.errors import map_exception_to_envelope

    exc = RuntimeError("something broke")
    env = map_exception_to_envelope(exc)
    assert env.type == "server_error"
    assert "something broke" not in env.message


def test_redaction_strips_internal_details():
    from gateway.api.errors import map_exception_to_envelope

    exc = ValueError("DB connection to postgres://user:pass@host failed")
    env = map_exception_to_envelope(exc)
    assert "postgres" not in env.message
    assert "pass" not in env.message
