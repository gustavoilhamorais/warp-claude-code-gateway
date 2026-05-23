from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    model_config = {"env_prefix": "GATEWAY_"}

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: LogLevel = "INFO"
    api_token: str = ""
    internal_token: str = ""
    model_ids: list[str] = Field(
        default=["claude-code", "claude-code-pseudo"]
    )
