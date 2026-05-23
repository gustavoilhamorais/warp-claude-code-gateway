from __future__ import annotations

import time

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from gateway.persistence.memory import InMemoryStore

router = APIRouter()

_store = InMemoryStore()
_start_time = time.monotonic()


@router.get("/healthz")
async def healthz() -> JSONResponse:
    storage_ok = await _store.is_healthy()
    sessions = await _store.list_sessions()
    status = "ok" if storage_ok else "degraded"
    code = 200 if storage_ok else 503

    return JSONResponse(
        status_code=code,
        content={
            "status": status,
            "storage_ok": storage_ok,
            "transports": ["null"],
            "session_count": len(sessions),
            "uptime_seconds": round(time.monotonic() - _start_time, 1),
        },
    )
