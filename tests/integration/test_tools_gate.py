"""Pseudo-modelo + tools gate §37 acceptance (ISL-117).

Integration tests validating all Fase 5 tool-use components
work together as a cohesive system.
"""

from __future__ import annotations

import json

import pytest


def test_permission_policy_from_bundle_integration():
    """PermissionPolicy bundles integrate with PreToolUseEnforcer."""
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    policy = PermissionPolicy.from_bundle("restrictive")
    enforcer = PreToolUseEnforcer(policy=policy)

    # read_file is allowed under restrictive
    intent = ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={})
    assert enforcer.check(intent) == ToolDecision.APPROVED

    # bash is blocked under restrictive
    intent_bash = ToolIntent(tool_call_id="c2", tool_name="bash", arguments={})
    assert enforcer.check(intent_bash) == ToolDecision.DENIED


def test_intent_parse_validate_enforce_pipeline():
    """Full pipeline: parse -> validate -> enforce."""
    from gateway.tools.intent import ToolIntent, parse_tool_calls, validate_intent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    raw_output = json.dumps({
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "read_file",
                    "arguments": json.dumps({"path": "/test.txt"}),
                },
            }
        ]
    })

    # Parse
    intents = parse_tool_calls(raw_output)
    assert len(intents) == 1

    # Validate
    schema: dict[str, object] = {
        "name": "read_file",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    }
    assert validate_intent(intents[0], schema) is True

    # Enforce
    policy = PermissionPolicy(allow=["*"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy)
    assert enforcer.check(intents[0]) == ToolDecision.APPROVED


def test_mvp_policy_with_outbound_conversion():
    """MVP policy filters tool calls, outbound converts to OpenAI format."""
    from gateway.tools.intent import ToolIntent
    from gateway.tools.mvp_policy import MvpToolPolicy
    from gateway.tools.outbound import intents_to_openai_response

    intents = [
        ToolIntent(tool_call_id="c1", tool_name="read_file", arguments={"path": "/a.txt"}),
        ToolIntent(tool_call_id="c2", tool_name="write_file", arguments={"path": "/b.txt"}),
    ]

    policy = MvpToolPolicy()
    allowed, queued = policy.apply(intents)
    assert len(allowed) == 1

    # Convert allowed tool call to OpenAI format
    response = intents_to_openai_response(
        allowed,
        model="claude-code",
        content=None,
    )
    choices = response["choices"]
    assert isinstance(choices, list)
    choice = choices[0]
    assert isinstance(choice, dict)
    assert choice["finish_reason"] == "tool_calls"

    # Drain the remaining
    next_batch = policy.drain_next()
    assert len(next_batch) == 1
    assert next_batch[0].tool_call_id == "c2"


def test_inbound_to_outbound_roundtrip():
    """Tool results can be parsed from OpenAI format and injected back."""
    from gateway.tools.inbound import ToolResult, extract_tool_results
    from gateway.tools.renderer import render_tool_result

    messages: list[dict[str, object]] = [
        {"role": "tool", "tool_call_id": "call_1", "content": "file data"},
    ]

    results = extract_tool_results(messages)
    assert len(results) == 1

    # Render back to OpenAI format
    rendered = render_tool_result(results[0])
    assert rendered["role"] == "tool"
    assert rendered["tool_call_id"] == "call_1"
    assert rendered["content"] == "file data"


def test_error_lifecycle_to_event_integration():
    """Tool errors can be mapped to events for the bus."""
    from gateway.events.types import InternalToolBlocked
    from gateway.tools.errors import (
        ToolExecutionError,
        ToolPermissionDeniedError,
        ToolTimeoutError,
    )

    errors = [
        ToolExecutionError("read_file", "Not found"),
        ToolTimeoutError("slow_tool", timeout=30.0),
        ToolPermissionDeniedError("bash", "Blocked by policy"),
    ]

    for err in errors:
        event = err.to_event(session_id="s1", turn_id="t1")
        assert isinstance(event, InternalToolBlocked)
        assert event.session_id == "s1"
        assert event.tool_name == err.tool_name


def test_streaming_policy_with_outbound_chunks():
    """Streaming policy gates tool call chunk emission."""
    from gateway.tools.intent import ToolIntent
    from gateway.tools.streaming_policy import StreamingToolPolicy

    policy = StreamingToolPolicy()
    intent = ToolIntent(
        tool_call_id="c1",
        tool_name="read_file",
        arguments={"path": "/test.txt"},
    )

    # First emission succeeds
    chunk = policy.gate_and_emit(intent, model="claude-code", index=0)
    assert chunk is not None
    assert chunk["object"] == "chat.completion.chunk"

    # Second emission blocked
    chunk2 = policy.gate_and_emit(intent, model="claude-code", index=0)
    assert chunk2 is None


def test_renderer_blocked_and_error_messages():
    """Renderer produces proper messages for blocked/error tools."""
    from gateway.tools.renderer import render_blocked_tool_message, render_tool_error_message

    blocked = render_blocked_tool_message(
        tool_name="bash",
        tool_call_id="c1",
        reason="Denied by policy",
    )
    assert blocked["role"] == "tool"
    assert "bash" in str(blocked["content"])

    error = render_tool_error_message(
        tool_name="read_file",
        tool_call_id="c2",
        error="Permission denied",
    )
    assert error["role"] == "tool"
    assert "error" in str(error["content"]).lower()


async def test_continuation_loop_integration():
    """Continuation loop integrates permissions, events, and transport."""
    from collections.abc import AsyncIterator

    from gateway.engine.continuation import ContinuationLoop
    from gateway.events.types import BaseEvent, FinalMessage, TurnCompleted
    from gateway.tools.permissions import PermissionPolicy

    class InlineTransport:
        async def send_turn(self, turn_id: str, content: str) -> None:
            pass

        async def receive_events(self, turn_id: str) -> AsyncIterator[BaseEvent]:
            yield FinalMessage(session_id="s1", turn_id=turn_id, content="Answer")
            yield TurnCompleted(session_id="s1", turn_id=turn_id)

    policy = PermissionPolicy.from_bundle("default")
    loop = ContinuationLoop(policy=policy, max_iterations=5)
    result = await loop.run(
        transport=InlineTransport(),
        session_id="s1",
        turn_id="t1",
    )
    assert result.content == "Answer"
    assert result.iterations == 1
    assert result.max_iterations_reached is False


def test_pseudo_model_mode_blocks_shell_tools():
    """In pseudo_model mode, shell tools are blocked at every layer."""
    from gateway.modes.types import ModeConfig, OperatingMode
    from gateway.tools.intent import ToolIntent
    from gateway.tools.permissions import PermissionPolicy
    from gateway.tools.pre_tool_use import PreToolUseEnforcer, ToolDecision

    mode = ModeConfig(
        mode=OperatingMode.PSEUDO_MODEL,
        policy_bundle="default",
        prompt_template="default",
    )
    policy = PermissionPolicy(allow=["*"], deny=[])
    enforcer = PreToolUseEnforcer(policy=policy, mode_config=mode)

    for tool_name in ("bash", "shell", "execute", "terminal"):
        intent = ToolIntent(tool_call_id=f"c-{tool_name}", tool_name=tool_name, arguments={})
        assert enforcer.check(intent) == ToolDecision.DENIED, (
            f"Expected {tool_name} to be DENIED in pseudo_model mode"
        )

    # Non-shell tools should be allowed
    intent_ok = ToolIntent(tool_call_id="c-ok", tool_name="read_file", arguments={})
    assert enforcer.check(intent_ok) == ToolDecision.APPROVED
