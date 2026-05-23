"""Tests for ChannelTransport stub (ISL-106)."""

from __future__ import annotations

from gateway.events.types import FinalMessage, TextDelta
from gateway.transport.base import ClaudeTransport
from gateway.transport.channel import ChannelTransport


class TestChannelTransportClass:
    def test_is_subclass_of_claude_transport(self) -> None:
        assert issubclass(ChannelTransport, ClaudeTransport)

    def test_instantiates(self) -> None:
        t = ChannelTransport()
        assert t is not None

    def test_instantiates_with_custom_bin(self) -> None:
        t = ChannelTransport(claude_code_bin="/usr/bin/claude")
        assert t is not None

    def test_instantiates_with_custom_working_dir(self) -> None:
        t = ChannelTransport(working_dir="/home/user")
        assert t is not None


class TestChannelTransportStartSession:
    async def test_returns_session_id(self) -> None:
        t = ChannelTransport()
        sid = await t.start_session(working_dir="/tmp", model_id="test")
        assert sid.startswith("channel-")

    async def test_session_id_is_unique(self) -> None:
        t = ChannelTransport()
        s1 = await t.start_session(working_dir="/tmp", model_id="a")
        await t.end_session()
        s2 = await t.start_session(working_dir="/tmp", model_id="b")
        assert s1 != s2


class TestChannelTransportSendTurn:
    async def test_send_turn_does_not_raise(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        await t.send_turn("t1", "hello")


class TestChannelTransportReceiveEvents:
    async def test_yields_text_delta_and_final_message(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")

        events = []
        async for event in t.receive_events("t1"):
            events.append(event)

        assert len(events) == 2
        assert isinstance(events[0], TextDelta)
        assert isinstance(events[1], FinalMessage)


class TestChannelTransportAwaitFinal:
    async def test_returns_event(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        event = await t.await_final("t1")
        assert event.event_type == "TurnCompleted"


class TestChannelTransportAbortTurn:
    async def test_does_not_raise(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        await t.abort_turn("t1")


class TestChannelTransportSessionLifecycle:
    async def test_reset_session(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        await t.reset_session()

    async def test_end_session(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        await t.end_session()

    async def test_query_status(self) -> None:
        t = ChannelTransport()
        await t.start_session(working_dir="/tmp", model_id="test")
        status = await t.query_status()
        assert status["transport"] == "channel"

    async def test_check_auth_mode(self) -> None:
        t = ChannelTransport()
        mode = await t.check_auth_mode()
        assert isinstance(mode, str)

    async def test_check_version(self) -> None:
        t = ChannelTransport()
        version = await t.check_version()
        assert isinstance(version, str)
        assert len(version) > 0
