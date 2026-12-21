from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("APP_DB", str(BASE_DIR / "data" / "app.db")))
    )

    tracker_mode: str = field(default_factory=lambda: os.getenv("TRACKER_MODE", "demo").strip().lower())
    schedule_api_url: str = field(
        default_factory=lambda: os.getenv("SCHEDULE_API_URL", "http://localhost:8000").rstrip("/")
    )
    schedule_timeout: float = field(default_factory=lambda: float(os.getenv("SCHEDULE_TIMEOUT", "10")))

    lti_consumer_key: str = field(default_factory=lambda: os.getenv("LTI_CONSUMER_KEY", ""))
    lti_consumer_secret: str = field(default_factory=lambda: os.getenv("LTI_CONSUMER_SECRET", ""), repr=False)

    llm_base_url: str = field(
        default_factory=lambda: os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    )
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gemma4:e4b-it-q4_K_M"))
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "ollama"), repr=False)
    llm_temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0")))
    llm_max_tokens: int = field(default_factory=lambda: _int("LLM_MAX_TOKENS", 700))
    llm_keep_alive: str = field(default_factory=lambda: os.getenv("LLM_KEEP_ALIVE", "30m"))
    llm_timeout: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT", "180")))

    max_tool_steps: int = field(default_factory=lambda: _int("MAX_TOOL_STEPS", 4))
    history_limit: int = field(default_factory=lambda: _int("HISTORY_LIMIT", 12))

    def __post_init__(self) -> None:
        if self.tracker_mode not in {"demo", "schedule"}:
            raise ValueError("TRACKER_MODE должен быть demo или schedule")
        if self.schedule_timeout <= 0:
            raise ValueError("SCHEDULE_TIMEOUT должен быть больше нуля")


settings = Settings()
