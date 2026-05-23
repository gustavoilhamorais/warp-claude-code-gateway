from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from gateway.api.auth import require_bearer_token
from gateway.api.schemas import ChatCompletionRequest
from gateway.config import Settings

router = APIRouter()


def _get_settings() -> Settings:
    return Settings()


def _auth(request: Request, settings: Settings = Depends(_get_settings)) -> None:
    require_bearer_token(request, settings)


@router.post("/v1/chat/completions", dependencies=[Depends(_auth)])
async def chat_completions(
    body: ChatCompletionRequest,
) -> JSONResponse:
    return JSONResponse(
        status_code=501,
        content={
            "error": {
                "message": "Chat completions not yet wired",
                "type": "not_implemented",
                "code": "not_implemented",
            }
        },
    )
