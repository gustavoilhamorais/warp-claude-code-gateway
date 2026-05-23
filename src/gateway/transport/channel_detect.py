"""Channel transport capability detection (ISL-94).

Pure function to detect if the Claude Code CLI supports channel transport
based on its reported version string.
"""

from __future__ import annotations


def detect_channel_support(version: str) -> bool:
    """Return True if the given version string indicates channel transport support.

    Channel transport is available in Claude Code CLI >= 2.0.
    Only pure numeric version strings (e.g. "2.0", "2.0.0") are recognized.
    Prefixed strings like "pty-stub-2.0.0" return False.
    """
    if not version:
        return False

    parts = version.split(".")
    try:
        major = int(parts[0])
    except ValueError:
        return False

    return major >= 2
