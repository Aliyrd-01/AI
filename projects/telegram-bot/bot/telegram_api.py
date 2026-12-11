# -*- coding: utf-8 -*-
"""Thin Telegram Bot API client built on the standard library.

Only the four methods the bot needs, so a change in the Bot API is a one-file
fix. The token is never logged: errors carry the API description, not the URL.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

API_BASE = "https://api.telegram.org"


class TelegramError(RuntimeError):
    """The Bot API refused the call or could not be reached."""

    def __init__(self, message: str, status: int = 0, retry_after: int = 0):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


class TelegramClient:
    def __init__(self, token: str, timeout: int = 35, api_base: str = API_BASE):
        self.token = token
        self.timeout = timeout
        self.base = f"{api_base.rstrip('/')}/bot{token}"

    # ------------------------------------------------------------------ core

    def _call(self, method: str, payload: dict | None = None, timeout: int | None = None):
        request = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload or {}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout or self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = self._error_body(exc)
            raise TelegramError(
                detail.get("description") or f"HTTP {exc.code}",
                status=exc.code,
                retry_after=int((detail.get("parameters") or {}).get("retry_after") or 0),
            ) from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            raise TelegramError(f"network error: {exc}") from exc

        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TelegramError("Telegram returned invalid JSON") from exc

        if not parsed.get("ok"):
            raise TelegramError(parsed.get("description") or "Telegram returned ok=false")
        return parsed.get("result")

    @staticmethod
    def _error_body(exc: urllib.error.HTTPError) -> dict:
        try:
            raw = exc.read()
        except OSError:
            return {}
        finally:
            exc.close()
        try:
            return json.loads(raw.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    # -------------------------------------------------------------- methods

    def get_me(self) -> dict:
        return self._call("getMe", timeout=15) or {}

    def get_updates(self, offset: int, timeout: int = 30) -> list[dict]:
        # The HTTP timeout must outlive the long poll, otherwise every request
        # would be killed one second before Telegram answers.
        return self._call(
            "getUpdates",
            {"offset": offset, "timeout": timeout, "allowed_updates": ["message"]},
            timeout=timeout + 10,
        ) or []

    def send_message(self, chat_id: int, text: str, preview: bool = False) -> dict:
        return self._call(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": not preview,
            },
        ) or {}

    def send_plain(self, chat_id: int, text: str) -> dict:
        """Fallback used when Telegram rejects our HTML."""
        return self._call(
            "sendMessage",
            {"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        ) or {}

    def send_typing(self, chat_id: int) -> None:
        try:
            self._call("sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=10)
        except TelegramError:
            pass  # a missing typing hint must never break an answer

    def set_my_commands(self, commands: list[dict]) -> None:
        try:
            self._call("setMyCommands", {"commands": commands}, timeout=15)
        except TelegramError:
            pass
