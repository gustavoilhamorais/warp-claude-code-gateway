"""Tests for PtyTransport (ISL-92)."""

from gateway.transport.base import ClaudeTransport


def test_pty_transport_is_subclass():
    from gateway.transport.pty import PtyTransport

    assert issubclass(PtyTransport, ClaudeTransport)


def test_pty_transport_instantiates():
    from gateway.transport.pty import PtyTransport

    t = PtyTransport(
        claude_code_bin="claude",
        working_dir="/tmp",
    )
    assert t is not None


def test_pty_transport_uses_env_builder():
    from gateway.transport.pty import PtyTransport

    t = PtyTransport(
        claude_code_bin="claude",
        working_dir="/project",
    )
    env = t._build_env()
    assert "ANTHROPIC_API_KEY" not in env
    assert env.get("CLAUDE_CODE_WORKDIR") == "/project"
