from __future__ import annotations

_STRIPPED_KEYS = frozenset({
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
})


class ClaudeCodeProcessEnv:
    @staticmethod
    def build(
        *, base_env: dict[str, str], working_dir: str
    ) -> dict[str, str]:
        env = {
            k: v for k, v in base_env.items() if k not in _STRIPPED_KEYS
        }
        env["CLAUDE_CODE_WORKDIR"] = working_dir
        return env
