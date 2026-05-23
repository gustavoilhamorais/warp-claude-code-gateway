from __future__ import annotations

from gateway.modes.types import ModeConfig, OperatingMode


class UnknownModelError(Exception):
    pass


_MODE_SUFFIX_MAP: dict[str, OperatingMode] = {
    "pseudo": OperatingMode.PSEUDO_MODEL,
}


class ModeResolver:
    def __init__(self, configs: dict[str, ModeConfig]) -> None:
        self._configs = configs

    @classmethod
    def from_model_ids(cls, model_ids: list[str]) -> ModeResolver:
        configs: dict[str, ModeConfig] = {}
        for model_id in model_ids:
            mode = OperatingMode.AGENT_IN_AGENT
            for suffix, m in _MODE_SUFFIX_MAP.items():
                if model_id.endswith(suffix):
                    mode = m
                    break
            configs[model_id] = ModeConfig(
                mode=mode,
                policy_bundle="default",
                prompt_template="default",
            )
        return cls(configs)

    def resolve(self, model_id: str) -> ModeConfig:
        config = self._configs.get(model_id)
        if config is None:
            msg = f"Unknown model: {model_id}"
            raise UnknownModelError(msg)
        return config
