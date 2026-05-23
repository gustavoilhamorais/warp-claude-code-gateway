"""Tests for PostToolUse handler (ISL-132)."""


def test_record_and_get():
    from gateway.ops.post_tool_use import PostToolUseHandler

    handler = PostToolUseHandler()
    handler.record(
        tool_name="bash", success=True,
        duration_ms=150.0, output_size=256,
    )
    results = handler.get_results()
    assert len(results) == 1
    assert results[0].tool_name == "bash"
    assert results[0].success is True


def test_multiple_records():
    from gateway.ops.post_tool_use import PostToolUseHandler

    handler = PostToolUseHandler()
    handler.record(
        tool_name="bash", success=True,
        duration_ms=100.0, output_size=50,
    )
    handler.record(
        tool_name="read", success=False,
        duration_ms=5000.0, output_size=0,
    )
    assert len(handler.get_results()) == 2
