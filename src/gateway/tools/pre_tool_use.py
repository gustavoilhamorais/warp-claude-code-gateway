"""PreToolUse enforcement (ISL-119).

Checks permissions before tool execution. Returns approved/denied decisions.
"""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING

from gateway.tools.errors import ToolPermissionDeniedError

if TYPE_CHECKING:
    from gateway.modes.types import ModeConfig
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy


class ToolDecision(Enum):
    """Result of a pre-tool-use permission check."""

    APPROVED = "approved"
    DENIED = "denied"


class PreToolUseEnforcer:
    """Enforces permission checks before tool execution."""

    def __init__(
        self,
        *,
        policy: PermissionPolicy,
        mode_config: ModeConfig | None = None,
    ) -> None:
        self._policy = policy
        self._mode_config = mode_config

    def check(self, intent: ToolIntent) -> ToolDecision:
        """Check if a tool intent is permitted.

        Args:
            intent: The tool intent to check.

        Returns:
            ToolDecision.APPROVED or ToolDecision.DENIED.
        """
        if self._policy.check_permission(
            intent.tool_name, mode_config=self._mode_config
        ):
            return ToolDecision.APPROVED
        return ToolDecision.DENIED

    def check_with_reason(
        self, intent: ToolIntent
    ) -> tuple[ToolDecision, str | None]:
        """Check if a tool intent is permitted, with reason on denial.

        Args:
            intent: The tool intent to check.

        Returns:
            Tuple of (decision, reason). Reason is None if approved.
        """
        decision = self.check(intent)
        if decision == ToolDecision.DENIED:
            return decision, f"Tool {intent.tool_name!r} is not permitted by policy"
        return decision, None

    def enforce(self, intent: ToolIntent) -> None:
        """Enforce permission check, raising on denial.

        Args:
            intent: The tool intent to check.

        Raises:
            ToolPermissionDeniedError: If the tool is not permitted.
        """
        decision, reason = self.check_with_reason(intent)
        if decision == ToolDecision.DENIED:
            raise ToolPermissionDeniedError(
                intent.tool_name,
                reason or "Not permitted",
            )
