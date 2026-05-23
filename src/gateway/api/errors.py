from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ErrorCode(Enum):
    AUTH_MISSING = "auth_missing"
    AUTH_INVALID = "auth_invalid"
    MODEL_UNKNOWN = "model_unknown"
    VALIDATION_ERROR = "validation_error"
    NOT_IMPLEMENTED = "not_implemented"
    SERVER_ERROR = "server_error"
    SESSION_DIRTY = "session_dirty"
    TRANSPORT_ERROR = "transport_error"
    TIMEOUT = "timeout"


@dataclass
class ErrorEnvelope:
    type: str
    message: str
    code: str | None = None
    param: str | None = None

    def to_dict(self) -> dict[str, object]:
        error: dict[str, object] = {
            "type": self.type,
            "message": self.message,
        }
        if self.code is not None:
            error["code"] = self.code
        if self.param is not None:
            error["param"] = self.param
        return {"error": error}


def map_exception_to_envelope(exc: BaseException) -> ErrorEnvelope:
    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        if exc.status_code == 401:
            return ErrorEnvelope(
                type="authentication_error",
                message="Authentication required",
                code=ErrorCode.AUTH_MISSING.value,
            )
        if exc.status_code == 403:
            return ErrorEnvelope(
                type="authentication_error",
                message="Invalid credentials",
                code=ErrorCode.AUTH_INVALID.value,
            )
        if exc.status_code == 404:
            return ErrorEnvelope(
                type="invalid_request_error",
                message=str(exc.detail),
                code=ErrorCode.MODEL_UNKNOWN.value,
            )
        return ErrorEnvelope(
            type="invalid_request_error",
            message=str(exc.detail),
        )

    return ErrorEnvelope(
        type="server_error",
        message="An internal error occurred",
        code=ErrorCode.SERVER_ERROR.value,
    )
