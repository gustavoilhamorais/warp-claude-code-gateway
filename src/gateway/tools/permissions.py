"""Permission policy module for tool access control (ISL-109).

Provides allow/deny rules for tools with glob/wildcard pattern support
and case-insensitive matching. Deny rules always override allow rules.
When no allow rules match, the tool is denied by default.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gateway.modes.types import ModeConfig

# Tools that are always blocked in pseudo_model mode
_PSEUDO_MODEL_BLOCKED: frozenset[str] = frozenset({"bash", "shell", "execute", "terminal"})

# Pre-defined policy bundles
_BUNDLES: dict[str, dict[str, list[str]]] = {
    "default": {
        "allow": ["*"],
        "deny": [],
    },
    "restrictive": {
        "allow": ["*"],
        "deny": ["bash", "shell", "execute", "terminal"],
    },
}


@dataclass
class PermissionPolicy:
    """Policy that checks whether a tool is allowed to execute."""

    allow: list[str] = field(default_factory=lambda: list[str]())
    deny: list[str] = field(default_factory=lambda: list[str]())

    def check_permission(
        self,
        tool_name: str,
        mode_config: ModeConfig | None = None,
    ) -> bool:
        """Check if a tool is permitted under this policy.

        Args:
            tool_name: Name of the tool to check.
            mode_config: Optional mode configuration for mode-specific rules.

        Returns:
            True if the tool is allowed, False otherwise.
        """
        # Mode-specific blocks
        if mode_config is not None:
            from gateway.modes.types import OperatingMode

            if (
                mode_config.mode == OperatingMode.PSEUDO_MODEL
                and tool_name in _PSEUDO_MODEL_BLOCKED
            ):
                return False

        # Deny rules always take precedence
        if self._matches(tool_name, self.deny):
            return False

        # Check allow rules
        return self._matches(tool_name, self.allow)

    @staticmethod
    def _matches(tool_name: str, rules: list[str]) -> bool:
        """Check if a tool name matches any rule in the list.

        Supports glob patterns (e.g. 'shell*', 'mcp.*') and
        case-insensitive matching.
        """
        tool_lower = tool_name.lower()
        return any(
            fnmatch.fnmatch(tool_lower, rule.lower()) for rule in rules
        )

    @classmethod
    def from_bundle(cls, bundle_name: str) -> PermissionPolicy:
        """Create a policy from a predefined bundle.

        Args:
            bundle_name: Name of the bundle (e.g., 'default', 'restrictive').

        Returns:
            A new PermissionPolicy instance.

        Raises:
            ValueError: If the bundle name is not recognized.
        """
        if bundle_name not in _BUNDLES:
            msg = f"Unknown policy bundle: {bundle_name!r}"
            raise ValueError(msg)

        bundle = _BUNDLES[bundle_name]
        return cls(allow=list(bundle["allow"]), deny=list(bundle["deny"]))
