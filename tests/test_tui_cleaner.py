"""Tests for TUI cleaning/normalization module (ISL-86)."""

import ast
import inspect


def test_no_transport_imports():
    import gateway.transport.tui_cleaner as mod

    source = inspect.getsource(mod)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert "transport" not in node.module.split(".")[-1:]


def test_strip_ansi_removes_sequences():
    from gateway.transport.tui_cleaner import strip_ansi

    raw = b"\x1b[32mHello\x1b[0m \x1b[1;34mworld\x1b[0m"
    result = strip_ansi(raw)
    assert result == "Hello world"


def test_strip_ansi_handles_plain_text():
    from gateway.transport.tui_cleaner import strip_ansi

    assert strip_ansi(b"plain text") == "plain text"


def test_strip_ansi_removes_cursor_sequences():
    from gateway.transport.tui_cleaner import strip_ansi

    raw = b"\x1b[2J\x1b[H\x1b[?25lHello\x1b[?25h"
    result = strip_ansi(raw)
    assert result == "Hello"


def test_detect_prompt_positive():
    from gateway.transport.tui_cleaner import detect_prompt

    assert detect_prompt("claude-code> ") is True
    assert detect_prompt("╭─") is True
    assert detect_prompt("❯ ") is True


def test_detect_prompt_negative():
    from gateway.transport.tui_cleaner import detect_prompt

    assert detect_prompt("Hello world") is False
    assert detect_prompt("Some regular output") is False


def test_extract_delta():
    from gateway.transport.tui_cleaner import extract_delta

    delta, state = extract_delta(
        b"\x1b[32mHello\x1b[0m world", prev_state=""
    )
    assert "Hello" in delta
    assert "world" in delta
    assert isinstance(state, str)


def test_extract_delta_incremental():
    from gateway.transport.tui_cleaner import extract_delta

    delta1, state1 = extract_delta(b"Hello ", prev_state="")
    delta2, state2 = extract_delta(b"Hello world", prev_state=state1)
    assert delta2 == "world"
    assert state2 == "Hello world"
