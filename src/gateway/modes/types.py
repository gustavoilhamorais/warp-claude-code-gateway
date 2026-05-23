from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class OperatingMode(Enum):
    AGENT_IN_AGENT = "agent_in_agent"
    PSEUDO_MODEL = "pseudo_model"


@dataclass
class ModeConfig:
    mode: OperatingMode
    policy_bundle: str
    prompt_template: str
    transport_preference: str | None = None
    executor_hint: str | None = None
