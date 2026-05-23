"""Tests for PermissionPolicy – allow/deny rules for tools (ISL-109)."""

from __future__ import annotations


def test_empty_policy_denies_everything():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=[], deny=[])
    assert policy.check_permission("any_tool") is False


def test_allow_rule_permits_tool():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["read_file", "write_file"], deny=[])
    assert policy.check_permission("read_file") is True
    assert policy.check_permission("write_file") is True
    assert policy.check_permission("delete_file") is False


def test_deny_rule_overrides_allow():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=["dangerous_tool"])
    assert policy.check_permission("safe_tool") is True
    assert policy.check_permission("dangerous_tool") is False


def test_wildcard_allows_all():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=[])
    assert policy.check_permission("any_tool") is True
    assert policy.check_permission("another_tool") is True


def test_wildcard_deny_blocks_all():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy(allow=["*"], deny=["*"])
    assert policy.check_permission("any_tool") is False


def test_check_permission_with_mode_config():
    from gateway.modes.types import ModeConfig, OperatingMode
    from gateway.tools.permissions import PermissionPolicy

    mode = ModeConfig(
        mode=OperatingMode.PSEUDO_MODEL,
        policy_bundle="restrictive",
        prompt_template="default",
    )
    policy = PermissionPolicy(allow=["read_file"], deny=[])
    assert policy.check_permission("read_file", mode_config=mode) is True
    assert policy.check_permission("write_file", mode_config=mode) is False


def test_check_permission_pseudo_model_denies_shell():
    from gateway.modes.types import ModeConfig, OperatingMode
    from gateway.tools.permissions import PermissionPolicy

    mode = ModeConfig(
        mode=OperatingMode.PSEUDO_MODEL,
        policy_bundle="restrictive",
        prompt_template="default",
    )
    policy = PermissionPolicy(allow=["*"], deny=[])
    # In pseudo_model mode, shell tools are always denied
    assert policy.check_permission("bash", mode_config=mode) is False
    assert policy.check_permission("shell", mode_config=mode) is False


def test_from_bundle_default():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy.from_bundle("default")
    assert policy.check_permission("read_file") is True


def test_from_bundle_restrictive():
    from gateway.tools.permissions import PermissionPolicy

    policy = PermissionPolicy.from_bundle("restrictive")
    assert policy.check_permission("bash") is False
    assert policy.check_permission("read_file") is True


def test_from_bundle_unknown_raises():
    import pytest

    from gateway.tools.permissions import PermissionPolicy

    with pytest.raises(ValueError, match="Unknown policy bundle"):
        PermissionPolicy.from_bundle("nonexistent")
