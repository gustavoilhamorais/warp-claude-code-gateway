"""Tests for operational logs §32 (ISL-85 acceptance criteria)."""

import json


def test_ops_logger_emits_structured_json(capsys):  # type: ignore[no-untyped-def]
    from gateway.observability.logger import OpsLogger

    logger = OpsLogger(debug_content=False)
    logger.log_event(
        event_type="request_received",
        session_id="s1",
        turn_id="t1",
        details={"model": "claude-code"},
    )

    captured = capsys.readouterr()
    line = captured.err.strip().split("\n")[-1]
    record = json.loads(line)
    assert record["event_type"] == "request_received"
    assert record["session_id"] == "s1"
    assert record["turn_id"] == "t1"
    assert "timestamp" in record


def test_default_mode_redacts_content(capsys):  # type: ignore[no-untyped-def]
    from gateway.observability.logger import OpsLogger

    logger = OpsLogger(debug_content=False)
    logger.log_event(
        event_type="turn_started",
        session_id="s1",
        turn_id="t1",
        details={"prompt": "secret prompt text", "model": "m"},
    )

    captured = capsys.readouterr()
    line = captured.err.strip().split("\n")[-1]
    record = json.loads(line)
    assert "secret prompt text" not in json.dumps(record)
    assert record["details"]["model"] == "m"


def test_debug_mode_includes_content(capsys):  # type: ignore[no-untyped-def]
    from gateway.observability.logger import OpsLogger

    logger = OpsLogger(debug_content=True)
    logger.log_event(
        event_type="turn_started",
        session_id="s1",
        turn_id="t1",
        details={"prompt": "visible prompt"},
    )

    captured = capsys.readouterr()
    line = captured.err.strip().split("\n")[-1]
    record = json.loads(line)
    assert record["details"]["prompt"] == "visible prompt"


def test_all_event_types_accepted():
    from gateway.observability.logger import OpsLogger

    logger = OpsLogger(debug_content=False)
    event_types = [
        "request_received",
        "model_selected",
        "session_routed",
        "session_created",
        "hash_calculated",
        "prefix_calculated",
        "turn_started",
        "transport_used",
        "hook_received",
        "turn_finalized",
        "error",
    ]
    for et in event_types:
        logger.log_event(
            event_type=et, session_id="s", turn_id="t", details={}
        )
