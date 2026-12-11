# -*- coding: utf-8 -*-
"""Configuration: environment variables only, with sane defaults.

Secrets are never logged. Missing required values fail at startup with a clear
message instead of a traceback.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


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
    max_question_chars: int = 2000
    chunk_size: int = 3800
    max_sources: int = 3

    @property
    def health_url(self) -> str:
        return self.rag_api_url.rstrip("/") + "/health"

    @property
    def query_url(self) -> str:
        return self.rag_api_url.rstrip("/") + "/query"


def load(env: dict | None = None) -> Config:
    """Build a Config from os.environ (or the given mapping)."""
    source = os.environ if env is None else env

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
        max_question_chars=_int("MAX_QUESTION_CHARS", 2000),
        chunk_size=_int("CHUNK_SIZE", 3800),
        max_sources=_int("MAX_SOURCES", 3),
    )
