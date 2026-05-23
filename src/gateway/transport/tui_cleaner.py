from __future__ import annotations

import re

_ANSI_RE = re.compile(
    rb"\x1b\[[0-9;]*[A-Za-z]"
    rb"|\x1b\([A-Za-z]"
    rb"|\x1b\[\?[0-9;]*[A-Za-z]"
)

_PROMPT_PATTERNS = [
    re.compile(r"claude-code>\s*$"),
    re.compile(r"^[╭╰]─"),
    re.compile(r"❯\s*$"),
    re.compile(r"^>\s*$"),
]


def strip_ansi(raw: bytes) -> str:
    cleaned = _ANSI_RE.sub(b"", raw)
    return cleaned.decode("utf-8", errors="replace")


def detect_prompt(text: str) -> bool:
    return any(pattern.search(text) for pattern in _PROMPT_PATTERNS)


def extract_delta(
    raw_frame: bytes, prev_state: str
) -> tuple[str, str]:
    current = strip_ansi(raw_frame)
    delta = current[len(prev_state):] if current.startswith(prev_state) else current
    return delta, current
