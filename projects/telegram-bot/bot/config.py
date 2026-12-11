# -*- coding: utf-8 -*-
"""Configuration: environment variables only, with sane defaults.

Secrets are never logged. Missing required values fail at startup with a clear
message instead of a traceback.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class ConfigError(RuntimeError):
    """Raised when the bot cannot start with the current environment."""


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    telegram_token: str
    rag_api_url: str
    rag_api_token: str = ""
    rag_auth_header: str = "x-api-key"
    top_k: int = 5
    strategy: str = ""
    request_timeout: int = 60

    daily_per_user: int = 20
    daily_global: int = 500
    state_file: str = "state/limits.json"
    offset_file: str = "state/offset.json"
    log_file: str = "logs/bot.jsonl"
    log_questions: bool = False
    poll_timeout: int = 30
    escalation_webhook_url: str = ""

    max_answer_chars: int = 8000
    max_question_chars: int = 1000
    chunk_size: int = 3800
    max_sources: int = 3

    @property
    def health_url(self) -> str:
        return self.rag_api_url.rstrip("/") + "/health"

    @property
    def query_url(self) -> str:
        return self.rag_api_url.rstrip("/") + "/query"


def read_dotenv(path: Path) -> dict[str, str]:
    """Minimal .env reader: no dependency, no interpolation, no surprises."""
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[7:].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def load(env: dict | None = None) -> Config:
    """Build a Config from the environment, with .env as a fallback."""
    if env is None:
        source: dict[str, str] = dict(os.environ)
        for key, value in read_dotenv(ENV_FILE).items():
            source.setdefault(key, value)
    else:
        source = env

    def get(name: str, default: str = "") -> str:
        return (source.get(name) or default).strip()

    token = get("TELEGRAM_BOT_TOKEN")
    api = get("RAG_API_URL")

    missing = [name for name, value in (("TELEGRAM_BOT_TOKEN", token), ("RAG_API_URL", api)) if not value]
    if missing:
        raise ConfigError(
            "missing required environment: " + ", ".join(missing)
            + " (see projects/telegram-bot/.env.example)"
        )

    if not api.startswith(("http://", "https://")):
        raise ConfigError("RAG_API_URL must start with http:// or https://")

    return Config(
        telegram_token=token,
        rag_api_url=api.rstrip("/"),
        rag_api_token=get("RAG_API_TOKEN"),
        rag_auth_header=get("RAG_AUTH_HEADER", "x-api-key"),
        top_k=_int("RAG_TOP_K", 5),
        strategy=get("RAG_STRATEGY"),
        request_timeout=_int("RAG_TIMEOUT", 60),
        daily_per_user=_int("DAILY_LIMIT_PER_USER", 20),
        daily_global=_int("DAILY_LIMIT_GLOBAL", 500),
        state_file=get("STATE_FILE", "state/limits.json"),
        offset_file=get("OFFSET_FILE", "state/offset.json"),
        log_file=get("LOG_FILE", "logs/bot.jsonl"),
        log_questions=_bool("LOG_QUESTIONS", False),
        poll_timeout=_int("POLL_TIMEOUT", 30),
        escalation_webhook_url=get("ESCALATION_WEBHOOK_URL"),
        max_answer_chars=_int("MAX_ANSWER_CHARS", 8000),
        max_question_chars=_int("MAX_QUESTION_CHARS", 1000),
        chunk_size=_int("CHUNK_SIZE", 3800),
        max_sources=_int("MAX_SOURCES", 3),
    )
