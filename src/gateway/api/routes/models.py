from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Request

from gateway.api.auth import require_bearer_token
from gateway.config import Settings

router = APIRouter()


def _get_settings() -> Settings:
    return Settings()


def _auth(request: Request, settings: Settings = Depends(_get_settings)) -> None:
    require_bearer_token(request, settings)


@router.get("/v1/models", dependencies=[Depends(_auth)])
async def list_models(
    settings: Settings = Depends(_get_settings),
) -> dict[str, object]:
    return {
        "object": "list",
        "data": [
            {
                "id": model_id,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "gateway",
            }
            for model_id in settings.model_ids
        ],
    }
