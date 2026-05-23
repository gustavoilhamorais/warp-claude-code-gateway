from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RouteDecision:
    session_id: str
    reason: str
    hash_key: str | None = None
