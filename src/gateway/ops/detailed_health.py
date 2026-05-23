"""Detailed health endpoint (ISL-129)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.persistence.base import PersistenceBackend
    from gateway.transport.preflight import PreflightResult


@dataclass
class DetailedHealth:
    status: str
    storage_ok: bool
    transports: list[str]
    session_count: int
    uptime_seconds: float
    preflight: PreflightResult | None = None
    version: str = "0.1.0"

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "status": self.status,
            "storage_ok": self.storage_ok,
            "transports": self.transports,
            "session_count": self.session_count,
            "uptime_seconds": self.uptime_seconds,
            "version": self.version,
        }
        if self.preflight is not None:
            result["preflight"] = {
                "ok": self.preflight.ok,
                "version": self.preflight.version,
                "auth_mode": self.preflight.auth_mode,
                "error": self.preflight.error,
            }
        return result


async def build_detailed_health(
    *,
    store: PersistenceBackend,
    transports: list[str],
    uptime: float,
    preflight: PreflightResult | None = None,
) -> DetailedHealth:
    storage_ok = await store.is_healthy()
    sessions = await store.list_sessions()
    return DetailedHealth(
        status="ok" if storage_ok else "degraded",
        storage_ok=storage_ok,
        transports=transports,
        session_count=len(sessions),
        uptime_seconds=round(uptime, 1),
        preflight=preflight,
    )
