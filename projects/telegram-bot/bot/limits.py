# -*- coding: utf-8 -*-
"""Daily request limits, persisted to a small JSON file.

A public demo spends real tokens, so every question costs money. Two ceilings:
per user and globally. Counters reset at 00:00 UTC.

The file is written atomically (write + os.replace), so a crash cannot leave a
half-written state behind.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class Decision:
    allowed: bool
    remaining: int
    limit: int
    reason: str = ""
    retry_after_seconds: int = 0


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _seconds_to_midnight() -> int:
    now = datetime.now(timezone.utc)
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((tomorrow - now).total_seconds()))


class Limiter:
    def __init__(self, path: str, per_user: int = 20, global_limit: int = 500):
        self.path = path
        self.per_user = per_user
        self.global_limit = global_limit
        self._state = self._load()

    # ------------------------------------------------------------------ state

    def _empty(self) -> dict:
        return {"date": _today(), "total": 0, "users": {}}

    def _load(self) -> dict:
        try:
            with open(self.path, encoding="utf-8") as fh:
                state = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return self._empty()

        if not isinstance(state, dict) or state.get("date") != _today():
            return self._empty()
        state.setdefault("total", 0)
        state.setdefault("users", {})
        return state

    def _save(self) -> None:
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".limits-", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._state, fh, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    def _roll(self) -> None:
        if self._state.get("date") != _today():
            self._state = self._empty()

    # ------------------------------------------------------------------- api

    def peek(self, user_id: int) -> Decision:
        """Checks a limit without consuming a question."""
        self._roll()
        if self.global_limit and self._state["total"] >= self.global_limit:
            return Decision(False, 0, self.global_limit, "global", _seconds_to_midnight())
        used = int(self._state["users"].get(str(user_id), 0))
        remaining = max(0, self.per_user - used)
        if remaining <= 0:
            return Decision(False, 0, self.per_user, "user", _seconds_to_midnight())
        return Decision(True, remaining, self.per_user)

    def consume(self, user_id: int) -> Decision:
        """Consumes one question; returns the decision plus what is left."""
        decision = self.peek(user_id)
        if not decision.allowed:
            return decision
        self._state["users"][str(user_id)] = int(self._state["users"].get(str(user_id), 0)) + 1
        self._state["total"] = int(self._state["total"]) + 1
        self._save()
        remaining = max(0, self.per_user - int(self._state["users"][str(user_id)]))
        return Decision(True, remaining, self.per_user)

    def used_today(self, user_id: int) -> int:
        self._roll()
        return int(self._state["users"].get(str(user_id), 0))
