from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from gateway.api.auth import require_bearer_token
from gateway.api.schemas import ChatCompletionRequest
from gateway.compat.mappers import openai_to_turn, turn_to_completion
from gateway.compat.types import CompletedTurn
from gateway.config import Settings
from gateway.engine.turn_engine import TurnEngine
from gateway.events.bus import EventBus
from gateway.persistence.memory import InMemoryStore
from gateway.routing.router import SessionRouter
from gateway.transport.null import NullTransport

router = APIRouter()

_store = InMemoryStore()
_bus = EventBus()
_router = SessionRouter(store=_store)
_engine = TurnEngine(bus=_bus)
_transport = NullTransport()


def _get_settings() -> Settings:
    return Settings()


def _auth(request: Request, settings: Settings = Depends(_get_settings)) -> None:
    require_bearer_token(request, settings)


@router.post("/v1/chat/completions", dependencies=[Depends(_auth)])
async def chat_completions(
    body: ChatCompletionRequest,
) -> JSONResponse:
    turn_input = openai_to_turn(
        messages=[m.model_dump() for m in body.messages],
        model=body.model,
    )

    decision = await _router.route(turn_input)
    session = await _store.get_session(decision.session_id)
    if session is None:
        return JSONResponse(
            status_code=500,
            content={"error": {"message": "Session not found", "type": "server_error"}},
        )

    result = await _engine.execute(
        session=session,
        content=turn_input.messages[-1].content or "",
        transport=_transport,
    )

    completed = CompletedTurn(
        turn_id=result.turn_id,
        model=body.model,
        content=result.content,
    )
    completion = turn_to_completion(completed)
    return JSONResponse(status_code=200, content=completion)
