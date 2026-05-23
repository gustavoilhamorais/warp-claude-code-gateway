"""Tests for TmuxTransport debug/fallback (ISL-89)."""

from gateway.transport.base import ClaudeTransport


def test_tmux_transport_is_subclass():
    from gateway.transport.tmux import TmuxTransport

    assert issubclass(TmuxTransport, ClaudeTransport)


def test_tmux_transport_instantiates():
    from gateway.transport.tmux import TmuxTransport

    t = TmuxTransport(
        claude_code_bin="claude", working_dir="/tmp"
    )
    assert t is not None


async def test_tmux_transport_start_session():
    from gateway.transport.tmux import TmuxTransport

    t = TmuxTransport(
        claude_code_bin="claude", working_dir="/tmp"
    )
    sid = await t.start_session(working_dir="/tmp", model_id="m")
    assert sid.startswith("tmux-")
