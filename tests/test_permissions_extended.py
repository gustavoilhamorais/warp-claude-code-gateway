"""Extended tests for PermissionPolicy."""

from __future__ import annotations

from gateway.tools.permissions import PermissionPolicy


def test_case_insensitive_allow_exact_match():
    policy = PermissionPolicy(allow=["Bash"], deny=[])
    assert policy.check_permission("bash") is True
    assert policy.check_permission("BASH") is True
    assert policy.check_permission("BaSh") is True


def test_case_insensitive_deny_exact_match():
    policy = PermissionPolicy(allow=["*"], deny=["Shell"])
    assert policy.check_permission("shell") is False
    assert policy.check_permission("SHELL") is False
    assert policy.check_permission("ShElL") is False


def test_glob_star_prefix_allow():
    policy = PermissionPolicy(allow=["shell*"], deny=[])
    assert policy.check_permission("shell") is True
    assert policy.check_permission("shell_exec") is True
    assert policy.check_permission("shell_run_cmd") is True
    assert policy.check_permission("read_file") is False


def test_glob_star_suffix_allow():
    policy = PermissionPolicy(allow=["*_file"], deny=[])
    assert policy.check_permission("read_file") is True
    assert policy.check_permission("write_file") is True
    assert policy.check_permission("delete_file") is True
    assert policy.check_permission("read_dir") is False


def test_glob_dot_star_allow():
    policy = PermissionPolicy(allow=["mcp.*"], deny=[])
    assert policy.check_permission("mcp.read") is True
    assert policy.check_permission("mcp.write") is True
    assert policy.check_permission("mcp.search") is True
    assert policy.check_permission("other.read") is False


def test_glob_question_mark_allow():
    policy = PermissionPolicy(allow=["tool_?"], deny=[])
    assert policy.check_permission("tool_a") is True
    assert policy.check_permission("tool_b") is True
    assert policy.check_permission("tool_ab") is False
    assert policy.check_permission("tool") is False


def test_glob_deny_overrides_allow():
    policy = PermissionPolicy(allow=["*"], deny=["shell*"])
    assert policy.check_permission("shell_exec") is False
    assert policy.check_permission("shell") is False
    assert policy.check_permission("safe_tool") is True


def test_glob_deny_pattern_blocks():
    policy = PermissionPolicy(allow=["*"], deny=["mcp.*"])
    assert policy.check_permission("mcp.read") is False
    assert policy.check_permission("mcp.write") is False
    assert policy.check_permission("local.read") is True


def test_deny_by_default_no_allow_rules():
    policy = PermissionPolicy(allow=[], deny=[])
    assert policy.check_permission("any_tool") is False
    assert policy.check_permission("another_tool") is False
    assert policy.check_permission("bash") is False


def test_deny_by_default_allow_does_not_match():
    policy = PermissionPolicy(allow=["read_*"], deny=[])
    assert policy.check_permission("write_file") is False
    assert policy.check_permission("delete_file") is False
    assert policy.check_permission("read_file") is True


def test_explicit_allow_overrides_deny_for_different_tool():
    policy = PermissionPolicy(allow=["safe_*"], deny=["dangerous_*"])
    assert policy.check_permission("safe_tool") is True
    assert policy.check_permission("dangerous_tool") is False
    assert policy.check_permission("unknown_tool") is False


def test_deny_takes_precedence_over_allow_same_tool():
    policy = PermissionPolicy(allow=["bash"], deny=["bash"])
    assert policy.check_permission("bash") is False


def test_deny_glob_overrides_allow_exact():
    policy = PermissionPolicy(allow=["bash"], deny=["b*"])
    assert policy.check_permission("bash") is False


def test_mixed_case_tool_name_with_glob():
    policy = PermissionPolicy(allow=["Shell*"], deny=[])
    assert policy.check_permission("shell_exec") is True
    assert policy.check_permission("SHELL_RUN") is True
    assert policy.check_permission("ShElLaBrA") is True


def test_empty_rules_deny_all():
    policy = PermissionPolicy(allow=[], deny=[])
    assert policy.check_permission("bash") is False
    assert policy.check_permission("shell") is False
    assert policy.check_permission("read") is False
    assert policy.check_permission("") is False


def test_multiple_allow_patterns():
    policy = PermissionPolicy(allow=["read_*", "write_*", "mcp.*"], deny=[])
    assert policy.check_permission("read_file") is True
    assert policy.check_permission("write_file") is True
    assert policy.check_permission("mcp.search") is True
    assert policy.check_permission("delete_file") is False


def test_multiple_deny_patterns():
    policy = PermissionPolicy(allow=["*"], deny=["shell*", "mcp.*", "*_secret"])
    assert policy.check_permission("shell_exec") is False
    assert policy.check_permission("mcp.read") is False
    assert policy.check_permission("read_secret") is False
    assert policy.check_permission("safe_tool") is True


def test_case_insensitive_deny_glob():
    policy = PermissionPolicy(allow=["*"], deny=["SHELL*"])
    assert policy.check_permission("shell_exec") is False
    assert policy.check_permission("Shell_Run") is False
    assert policy.check_permission("safe_tool") is True


def test_wildcard_deny_all():
    policy = PermissionPolicy(allow=["*", "specific_tool"], deny=["*"])
    assert policy.check_permission("specific_tool") is False
    assert policy.check_permission("any_tool") is False


def test_from_bundle_preserves_case_insensitive_glob():
    policy = PermissionPolicy.from_bundle("default")
    assert policy.check_permission("Bash") is True
    assert policy.check_permission("bash") is True