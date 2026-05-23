"""Tests for network exposure profiles (ISL-126)."""

import pytest


def test_local_profile():
    from gateway.ops.network_profiles import ExposureLevel, get_profile

    p = get_profile("local")
    assert p.level == ExposureLevel.LOCAL
    assert p.bind_host == "127.0.0.1"
    assert p.require_tls is False


def test_private_profile():
    from gateway.ops.network_profiles import get_profile

    p = get_profile("private")
    assert p.bind_host == "0.0.0.0"
    assert p.require_tls is False


def test_public_profile():
    from gateway.ops.network_profiles import get_profile

    p = get_profile("public")
    assert p.require_tls is True


def test_unknown_profile_raises():
    from gateway.ops.network_profiles import get_profile

    with pytest.raises(ValueError, match="Unknown"):
        get_profile("nonexistent")
