"""Control plane extensions (ISL-124).

Write operations: reset session, abort turn, clean expired sessions.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gateway.config import Settings
from gateway.domain.session import SessionState
from gateway.persistence.memory import InMemoryStore

router = APIRouter(prefix="/internal")

_store = InMemoryStore()


def _get_settings() -> Settings:
    return Settings()


def _require_internal_token(
    request: Request,
    settings: Settings = Depends(_get_settings),
) -> None:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = auth.removeprefix("Bearer ")
    if not settings.internal_token or token != settings.internal_token:
        raise HTTPException(status_code=403, detail="Invalid token")
    if settings.api_token and token == settings.api_token:
        raise HTTPException(
            status_code=403, detail="Public token not allowed"
        )


@router.post(
    "/sessions/{session_id}/reset",
    dependencies=[Depends(_require_internal_token)],
)
async def reset_session(session_id: str) -> dict[str, str]:
    session = await _store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.state != SessionState.DIRTY:
        raise HTTPException(
            status_code=409, detail="Session is not dirty"
        )
    session.state = SessionState.READY
    session.dirty_reason = None
    await _store.save_session(session)
    return {"status": "reset"}


@router.post(
    "/sessions/{session_id}/abort",
    dependencies=[Depends(_require_internal_token)],
)
async def abort_session(session_id: str) -> dict[str, str]:
    session = await _store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    session.state = SessionState.STOPPED
    await _store.save_session(session)
    return {"status": "aborted"}


@router.delete(
    "/sessions/{session_id}",
    dependencies=[Depends(_require_internal_token)],
)
async def delete_session(session_id: str) -> dict[str, str]:
    await _store.delete_session(session_id)
    return {"status": "deleted"}
