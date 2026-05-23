from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from gateway.config import Settings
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


@router.get("/sessions", dependencies=[Depends(_require_internal_token)])
async def list_sessions() -> list[dict[str, object]]:
    sessions = await _store.list_sessions()
    return [
        {"id": s.id, "state": s.state.value, "model_id": s.model_id}
        for s in sessions
    ]


@router.get(
    "/sessions/{session_id}",
    dependencies=[Depends(_require_internal_token)],
)
async def get_session(session_id: str) -> dict[str, object]:
    session = await _store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "id": session.id,
        "state": session.state.value,
        "model_id": session.model_id,
        "working_dir": session.working_dir,
    }


@router.get(
    "/sessions/{session_id}/turns",
    dependencies=[Depends(_require_internal_token)],
)
async def list_turns(session_id: str) -> list[dict[str, object]]:
    turns = await _store.list_turns(session_id)
    return [
        {"id": t.id, "state": t.state.value, "session_id": t.session_id}
        for t in turns
    ]


@router.get(
    "/sessions/{session_id}/turns/{turn_id}/events",
    dependencies=[Depends(_require_internal_token)],
)
async def list_events(session_id: str, turn_id: str) -> list[dict[str, object]]:
    events = await _store.list_events(turn_id)
    return [
        {"event_type": e.event_type, "session_id": e.session_id, "turn_id": e.turn_id}
        for e in events
    ]
