from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    tg_bot_token: str = ""
    tg_chat_id: str = ""
    redis_url: str = "redis://localhost:6379"
    throttle_limit: int = 3
    content_file: str = str(Path(__file__).parent / "content.yaml")


@lru_cache
def get_settings() -> Settings:
    return Settings()


_CONTENT_FILE = Path(__file__).parent / "content.yaml"


def load_content() -> dict[str, Any]:
    """Load landing content from YAML. Called at startup and on reload."""
    path = Path(get_settings().content_file)
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)
