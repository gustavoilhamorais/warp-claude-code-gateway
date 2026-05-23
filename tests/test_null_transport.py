"""Tests for ClaudeTransport ABC + NullTransport (ISL-74 acceptance criteria)."""

import ast
import inspect

import pytest


def test_no_anthropic_imports():
    import gateway.transport.base
    import gateway.transport.null

    for mod in (gateway.transport.base, gateway.transport.null):
        source = inspect.getsource(mod)
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "anthropic" not in alias.name.lower()
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert "anthropic" not in node.module.lower()


def test_abc_has_all_methods():
    from gateway.transport.base import ClaudeTransport

    expected_methods = {
        "start_session",
        "send_turn",
        "receive_events",
        "await_final",
        "abort_turn",
        "reset_session",
        "query_status",
        "end_session",
        "check_auth_mode",
        "check_version",
    }
    actual = {
        name
        for name, _ in inspect.getmembers(
            ClaudeTransport, predicate=inspect.isfunction
        )
        if not name.startswith("_")
    }
    assert expected_methods <= actual


def test_abc_cannot_be_instantiated():
    from gateway.transport.base import ClaudeTransport

    with pytest.raises(TypeError):
        ClaudeTransport()  # type: ignore[abstract]


def test_null_transport_is_subclass():
    from gateway.transport.base import ClaudeTransport
    from gateway.transport.null import NullTransport

    assert issubclass(NullTransport, ClaudeTransport)


def test_null_transport_instantiates():
    from gateway.transport.null import NullTransport

    t = NullTransport()
    assert t is not None


async def test_null_transport_start_session():
    from gateway.transport.null import NullTransport

    t = NullTransport()
    result = await t.start_session(working_dir="/tmp", model_id="test")
    assert result is not None


async def test_null_transport_receive_events_scripted():
    from gateway.events.types import FinalMessage, TextDelta
    from gateway.transport.null import NullTransport

    scripted = [
        TextDelta(session_id="s1", turn_id="t1", text="hello"),
        FinalMessage(session_id="s1", turn_id="t1", content="hello"),
    ]
    t = NullTransport(scripted_events=scripted)
    await t.start_session(working_dir="/tmp", model_id="test")

    received = []
    async for event in t.receive_events("t1"):
        received.append(event)

    assert len(received) == 2
    assert received[0].event_type == "TextDelta"
    assert received[1].event_type == "FinalMessage"


async def test_null_transport_check_version():
    from gateway.transport.null import NullTransport

    t = NullTransport()
    version = await t.check_version()
    assert isinstance(version, str)
    assert len(version) > 0


async def test_null_transport_check_auth_mode():
    from gateway.transport.null import NullTransport

    t = NullTransport()
    mode = await t.check_auth_mode()
    assert isinstance(mode, str)
