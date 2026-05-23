from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/hooks")


class HookCallback(BaseModel):
    hook_type: str
    session_id: str
    turn_id: str
    payload: dict[str, object]

    model_config = {"extra": "allow"}


@router.post("/callback")
async def receive_hook(body: HookCallback) -> dict[str, str]:
    return {"status": "accepted"}
