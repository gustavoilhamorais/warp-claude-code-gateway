"""Tests for tool error lifecycle (ISL-114)."""

from __future__ import annotations


def test_tool_execution_error_message():
    from gateway.tools.errors import ToolExecutionError

    err = ToolExecutionError("read_file", "File not found")
    assert err.tool_name == "read_file"
    assert err.detail == "File not found"
    assert "read_file" in str(err)
    assert "File not found" in str(err)


def test_tool_timeout_error_message():
    from gateway.tools.errors import ToolTimeoutError

    err = ToolTimeoutError("slow_tool", timeout=30.0)
    assert err.tool_name == "slow_tool"
    assert err.timeout == 30.0
    assert "slow_tool" in str(err)
    assert "30.0" in str(err)


def test_tool_permission_denied_message():
    from gateway.tools.errors import ToolPermissionDeniedError

    err = ToolPermissionDeniedError("bash", "Blocked by policy")
    assert err.tool_name == "bash"
    assert err.reason == "Blocked by policy"
    assert "bash" in str(err)


def test_all_errors_inherit_from_tool_error():
    from gateway.tools.errors import (
        ToolError,
        ToolExecutionError,
        ToolPermissionDeniedError,
        ToolTimeoutError,
    )

    assert issubclass(ToolExecutionError, ToolError)
    assert issubclass(ToolTimeoutError, ToolError)
    assert issubclass(ToolPermissionDeniedError, ToolError)


def test_to_event_execution_error():
    from gateway.tools.errors import ToolExecutionError

    err = ToolExecutionError("read_file", "Not found")
    event = err.to_event(session_id="s1", turn_id="t1")
    assert event.session_id == "s1"
    assert event.turn_id == "t1"
    assert event.tool_name == "read_file"
    assert "Not found" in event.reason


def test_to_event_timeout_error():
    from gateway.tools.errors import ToolTimeoutError

    err = ToolTimeoutError("slow_tool", timeout=30.0)
    event = err.to_event(session_id="s1", turn_id="t1")
    assert event.tool_name == "slow_tool"
    assert "timed out" in event.reason.lower()


def test_to_event_permission_denied():
    from gateway.tools.errors import ToolPermissionDeniedError

    err = ToolPermissionDeniedError("bash", "Blocked by policy")
    event = err.to_event(session_id="s1", turn_id="t1")
    assert event.tool_name == "bash"
    assert "Blocked" in event.reason


def test_tool_error_is_exception():
    from gateway.tools.errors import ToolError

    assert issubclass(ToolError, Exception)
