# -*- coding: utf-8 -*-
"""Entry point: long polling with a persisted offset.

Run it with `python -m bot` from projects/telegram-bot. One process, one loop,
no external dependencies: `pip install -r` is not needed for the bot itself.
"""

from __future__ import annotations

import json
import os
import signal
import sys
import time

from .config import Config, ConfigError, load
from .handlers import Bot
from .limits import Limiter
from .logging_utils import EventLog
from .rag_client import RagClient
from .telegram_api import TelegramClient, TelegramError

COMMANDS = [
    {"command": "start", "description": "Приветствие и возможности"},
    {"command": "help", "description": "Что умеет бот"},
    {"command": "stats", "description": "Сколько вопросов осталось"},
    {"command": "health", "description": "Состояние базы знаний"},
]


def read_offset(path: str) -> int:
    try:
        with open(path, encoding="utf-8") as handle:
            return int(json.load(handle).get("offset", 0))
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError, AttributeError):
        return 0


def write_offset(path: str, offset: int) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump({"offset": offset}, handle)
    os.replace(tmp, path)


def build(cfg: Config) -> Bot:
    telegram = TelegramClient(cfg.telegram_token, timeout=max(35, cfg.poll_timeout + 10))
    rag = RagClient(
        cfg.rag_api_url,
        token=cfg.rag_api_token,
        top_k=cfg.top_k,
        strategy=cfg.strategy,
        timeout=cfg.request_timeout,
        max_sources=cfg.max_sources,
        auth_header=cfg.rag_auth_header,
    )
    limiter = Limiter(cfg.state_file, per_user=cfg.daily_per_user, global_limit=cfg.daily_global)
    log = EventLog(cfg.log_file, log_questions=cfg.log_questions, secrets=(cfg.telegram_token, cfg.rag_api_token))
    return Bot(cfg, telegram, rag, limiter, log)


def run(cfg: Config, bot: Bot, stop_after: int | None = None) -> int:
    """Polls Telegram until Ctrl+C (or `stop_after` batches, used by tests)."""
    offset = read_offset(cfg.offset_file)
    try:
        me = bot.tg.get_me()
        bot.tg.set_my_commands(COMMANDS)
    except TelegramError as exc:
        if exc.status == 401:
            print("FATAL: TELEGRAM_BOT_TOKEN is rejected by Telegram (401).", file=sys.stderr)
        else:
            print(f"FATAL: Telegram is unreachable: {exc}", file=sys.stderr)
        return 2
    print(f"bot @{me.get('username', '?')} is up, offset {offset}", flush=True)
    bot.log.event("start", offset=offset)

    batches = 0
    while True:
        try:
            updates = bot.tg.get_updates(offset, timeout=cfg.poll_timeout)
        except TelegramError as exc:
            if exc.status == 401:
                print("FATAL: TELEGRAM_BOT_TOKEN is rejected by Telegram (401).", file=sys.stderr)
                return 2
            if exc.status == 429:
                time.sleep(min(exc.retry_after or 5, 60))
                continue
            bot.log.event("poll_error", error=str(exc))
            time.sleep(3)
            continue

        for update in updates:
            try:
                bot.handle_update(update)
            except Exception as exc:  # one bad update must not kill the loop
                bot.log.event("update_error", error=f"{type(exc).__name__}: {exc}")
            offset = int(update.get("update_id", offset)) + 1
            write_offset(cfg.offset_file, offset)

        batches += 1
        if stop_after is not None and batches >= stop_after:
            return 0


def main() -> int:
    try:
        cfg = load()
    except ConfigError as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        return 2

    bot = build(cfg)

    def _stop(signum, frame):  # noqa: ARG001 - signal handler signature
        raise KeyboardInterrupt

    for name in ("SIGINT", "SIGTERM"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), _stop)
            except (ValueError, OSError):
                pass

    try:
        return run(cfg, bot)
    except KeyboardInterrupt:
        print("stopped", flush=True)
        bot.log.event("stop")
        return 0
    except TelegramError as exc:
        print(f"FATAL: Telegram error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
