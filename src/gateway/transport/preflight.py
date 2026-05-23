from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.transport.base import ClaudeTransport


@dataclass
class PreflightResult:
    ok: bool
    version: str | None = None
    auth_mode: str | None = None
    error: str | None = None


class PreflightChecker:
    async def check(self, transport: ClaudeTransport) -> PreflightResult:
        try:
            version = await transport.check_version()
            auth_mode = await transport.check_auth_mode()
            return PreflightResult(
                ok=True, version=version, auth_mode=auth_mode
            )
        except Exception as exc:
            return PreflightResult(ok=False, error=str(exc))
