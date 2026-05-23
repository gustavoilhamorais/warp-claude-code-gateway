"""Tests for PreToolUse enforcement (ISL-119)."""

from __future__ import annotations

import pytest


def test_approve_permitted_tool():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    policy = PermissionPolicy(allow=["read_file"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    decision = enforcer.check(intent)
    assert decision == ToolDecision.APPROVED


def test_deny_blocked_tool():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    policy = PermissionPolicy(allow=["read_file"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="bash", arguments={})
    decision = enforcer.check(intent)
    assert decision == ToolDecision.DENIED


def test_check_with_mode_config():
    from gateway.modes.types import ModeConfig, OperatingMode
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    mode = ModeConfig(
        mode=OperatingMode.PSEUDO_MODEL,
        policy_bundle="default",
        prompt_template="default",
    )
    policy = PermissionPolicy(allow=["*"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy, mode_config=mode)

    # bash is blocked in pseudo_model mode
    intent = ToolIntent(tool_call_id="c1", tool_name="bash", arguments={})
    assert enforcer.check(intent) == ToolDecision.DENIED

    # read_file is allowed
    intent2 = ToolIntent(tool_call_id="c2", tool_name="read_file", arguments={})
    assert enforcer.check(intent2) == ToolDecision.APPROVED


def test_check_returns_reason_on_denial():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer

    policy = PermissionPolicy(allow=["read_file"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="bash", arguments={})
    decision, reason = enforcer.check_with_reason(intent)
    assert reason is not None
    assert "denied" in reason.lower() or "not permitted" in reason.lower()


def test_check_approved_returns_no_reason():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer

    policy = PermissionPolicy(allow=["*"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    decision, reason = enforcer.check_with_reason(intent)
    assert reason is None


def test_enforce_raises_on_denied():
    from gateway.tools.errors import ToolPermissionDeniedError
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer

    policy = PermissionPolicy(allow=["read_file"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="bash", arguments={})
    with pytest.raises(ToolPermissionDeniedError, match="bash"):
        enforcer.enforce(intent)


def test_enforce_passes_on_approved():
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer

    policy = PermissionPolicy(allow=["*"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    # Should not raise
    enforcer.enforce(intent)
