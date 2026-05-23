"""Tests for mode-selection plumbing (ISL-73 acceptance criteria)."""

import pytest


def test_resolve_agent_in_agent_mode():
    from gateway.modes.resolver import ModeResolver
    from gateway.modes.types import OperatingMode

    resolver = ModeResolver.from_model_ids(["claude-code", "claude-code-pseudo"])
    config = resolver.resolve("claude-code")
    assert config.mode == OperatingMode.AGENT_IN_AGENT
    assert config.policy_bundle is not None
    assert config.prompt_template is not None


def test_resolve_pseudo_model_mode():
    from gateway.modes.resolver import ModeResolver
    from gateway.modes.types import OperatingMode

    resolver = ModeResolver.from_model_ids(["claude-code", "claude-code-pseudo"])
    config = resolver.resolve("claude-code-pseudo")
    assert config.mode == OperatingMode.PSEUDO_MODEL


def test_unknown_model_raises():
    from gateway.modes.resolver import ModeResolver, UnknownModelError

    resolver = ModeResolver.from_model_ids(["claude-code"])
    with pytest.raises(UnknownModelError):
        resolver.resolve("nonexistent-model")


def test_no_cli_flags_or_transport_names():
    from gateway.modes.resolver import ModeResolver

    resolver = ModeResolver.from_model_ids(["claude-code", "claude-code-pseudo"])
    for model_id in ("claude-code", "claude-code-pseudo"):
        config = resolver.resolve(model_id)
        assert config.transport_preference is None


def test_mode_config_fields():
    from gateway.modes.types import ModeConfig, OperatingMode

    config = ModeConfig(
        mode=OperatingMode.AGENT_IN_AGENT,
        policy_bundle="default",
        prompt_template="default",
    )
    assert config.transport_preference is None
    assert config.executor_hint is None
