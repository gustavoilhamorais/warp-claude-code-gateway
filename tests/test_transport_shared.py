"""Tests for shared transport contract + env builder (ISL-91)."""

import pytest


def test_env_builder_strips_api_key():
    from gateway.transport.env import ClaudeCodeProcessEnv

    env = ClaudeCodeProcessEnv.build(
        base_env={"PATH": "/usr/bin", "ANTHROPIC_API_KEY": "secret", "HOME": "/home/user"},
        working_dir="/tmp",
    )
    assert "ANTHROPIC_API_KEY" not in env
    assert env["PATH"] == "/usr/bin"
    assert env["HOME"] == "/home/user"


def test_env_builder_preserves_claude_auth():
    from gateway.transport.env import ClaudeCodeProcessEnv

    env = ClaudeCodeProcessEnv.build(
        base_env={"CLAUDE_CODE_AUTH": "oauth_token_here"},
        working_dir="/tmp",
    )
    assert env.get("CLAUDE_CODE_AUTH") == "oauth_token_here"


def test_env_builder_sets_working_dir():
    from gateway.transport.env import ClaudeCodeProcessEnv

    env = ClaudeCodeProcessEnv.build(base_env={}, working_dir="/project")
    assert env.get("CLAUDE_CODE_WORKDIR") == "/project"


def test_transport_registry():
    from gateway.transport.null import NullTransport
    from gateway.transport.registry import TransportRegistry

    registry = TransportRegistry()
    registry.register("null", lambda: NullTransport())
    t = registry.get("null")
    assert t is not None
    assert isinstance(t, NullTransport)


def test_transport_registry_unknown_raises():
    from gateway.transport.registry import TransportRegistry

    registry = TransportRegistry()
    with pytest.raises(KeyError):
        registry.get("nonexistent")


def test_lifecycle_errors_exist():
    from gateway.transport.errors import (
        AbortFailed,
        ReadFailed,
        SendFailed,
        StartupFailed,
        TransportError,
    )

    assert issubclass(StartupFailed, TransportError)
    assert issubclass(SendFailed, TransportError)
    assert issubclass(ReadFailed, TransportError)
    assert issubclass(AbortFailed, TransportError)
