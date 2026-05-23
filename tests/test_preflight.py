"""Tests for Claude Code preflight gate (ISL-81)."""



async def test_preflight_passes_with_valid_transport():
    from gateway.transport.null import NullTransport
    from gateway.transport.preflight import PreflightChecker

    checker = PreflightChecker()
    transport = NullTransport()
    result = await checker.check(transport)
    assert result.ok is True
    assert result.version is not None


async def test_preflight_result_has_fields():
    from gateway.transport.preflight import PreflightResult

    result = PreflightResult(
        ok=True, version="1.0.0", auth_mode="oauth"
    )
    assert result.ok is True
    assert result.version == "1.0.0"
    assert result.auth_mode == "oauth"


async def test_preflight_failure_result():
    from gateway.transport.preflight import PreflightResult

    result = PreflightResult(
        ok=False, error="Claude Code not found"
    )
    assert result.ok is False
    assert result.error is not None
