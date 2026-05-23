"""Network exposure profiles (ISL-126)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ExposureLevel(Enum):
    LOCAL = "local"
    PRIVATE = "private"
    PUBLIC = "public"


@dataclass
class NetworkProfile:
    level: ExposureLevel
    bind_host: str
    allowed_origins: list[str]
    require_tls: bool


PROFILES: dict[str, NetworkProfile] = {
    "local": NetworkProfile(
        level=ExposureLevel.LOCAL,
        bind_host="127.0.0.1",
        allowed_origins=["http://localhost:*"],
        require_tls=False,
    ),
    "private": NetworkProfile(
        level=ExposureLevel.PRIVATE,
        bind_host="0.0.0.0",
        allowed_origins=["*"],
        require_tls=False,
    ),
    "public": NetworkProfile(
        level=ExposureLevel.PUBLIC,
        bind_host="0.0.0.0",
        allowed_origins=[],
        require_tls=True,
    ),
}


def get_profile(name: str) -> NetworkProfile:
    if name not in PROFILES:
        msg = f"Unknown network profile: {name}"
        raise ValueError(msg)
    return PROFILES[name]
