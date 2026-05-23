from __future__ import annotations

from fastapi import HTTPException, Request

from gateway.config import Settings


def require_bearer_token(request: Request, settings: Settings) -> None:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = auth.removeprefix("Bearer ")
    if not settings.api_token or token != settings.api_token:
        raise HTTPException(status_code=403, detail="Invalid token")
