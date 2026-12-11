# -*- coding: utf-8 -*-
"""Message handling: commands, the question flow, limits and answers.

The bot is a thin shell around three parts that are tested on their own: the RAG
client, the daily limiter and the Telegram formatter. This module only decides
what to do with an update and never talks HTTP itself.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from .config import Config
from .limits import Limiter
from .logging_utils import EventLog
from .rag_client import RagClient, RagError
from .telegram_api import TelegramClient, TelegramError
from .textfmt import render_answer

START = (
    "👋 <b>Демо-бот с доступом к базе знаний</b>\n\n"
    "Задайте вопрос — отвечу с источниками.\n"
    "База знаний англоязычная (MSMARCO), поэтому вопросы лучше задавать по-английски: "
    "например, <i>what causes thunder</i>.\n\n"
    "Команды: /help · /stats · /health\n\n"
    "Это публичное демо: {limit} вопросов в сутки на человека."
)

HELP = (
    "<b>Что умею</b>\n"
    "• отвечаю на вопросы по базе знаний и показываю источники;\n"
    "• держу лимит {limit} вопросов в сутки на человека;\n"
    "• если ответа в базе нет, говорю об этом прямо.\n\n"
    "<b>Команды</b>\n"
    "/start — приветствие\n"
    "/help — эта справка\n"
    "/stats — сколько вопросов осталось\n"
    "/health — состояние базы знаний\n\n"
    "Просто отправьте вопрос обычным сообщением."
)

LIMIT_USER = (
    "Лимит на сегодня исчерпан: {limit} вопросов. "
    "Счётчик обнулится через {left}."
)
LIMIT_GLOBAL = (
    "Общий дневной лимит демо исчерпан. Счётчик обнулится через {left}."
)
TOO_LONG = "Слишком длинный вопрос: {chars} символов при пределе {limit}."
NOT_TEXT = "Пока понимаю только текст: напишите вопрос сообщением."
EMPTY = "Пришлите вопрос текстом — например: «как устроен RAG-поиск?»."
RAG_DOWN = (
    "Не получилось получить ответ: база знаний не отвечает. "
    "Попробуйте позже — вопрос не списан с лимита."
)
UNSUPPORTED = "<i>В базе знаний нет прямого ответа на этот вопрос.</i>"
ESCALATED = "<i>Передал вопрос оператору.</i>"
FALLBACK = "Что-то пошло не так. Попробуйте ещё раз или напишите /help."


def _human_left(seconds: int) -> str:
    minutes = max(1, seconds // 60)
    if minutes < 60:
        return f"{minutes} мин"
    hours, rest = divmod(minutes, 60)
    return f"{hours} ч {rest} мин" if rest else f"{hours} ч"


def _plain(html: str) -> str:
    """Tags out, entities back — for the no-HTML fallback."""
    text = html.replace("<b>", "").replace("</b>", "")
    text = text.replace("<i>", "").replace("</i>", "")
    text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    # Links become "name (url)" so nothing is lost without markup.
    while "<a href=\"" in text:
        start = text.index("<a href=\"")
        end = text.index("</a>", start)
        url = text[start + 9 : text.index("\"", start + 9)]
        inner = text[text.index(">", start) + 1 : end]
        text = text[:start] + f"{inner} ({url})" + text[end + 4 :]
    return text


class Bot:
    def __init__(
        self,
        cfg: Config,
        telegram: TelegramClient,
        rag: RagClient,
        limiter: Limiter,
        log: EventLog,
    ):
        self.cfg = cfg
        self.tg = telegram
        self.rag = rag
        self.limiter = limiter
        self.log = log

    # --------------------------------------------------------------- updates

    def handle_update(self, update: dict) -> None:
        message = update.get("message") or {}
        if not message:
            return
        sender = message.get("from") or {}
        if sender.get("is_bot"):
            return
        chat_id = (message.get("chat") or {}).get("id")
        user_id = sender.get("id") or chat_id
        if chat_id is None:
            return

        text = (message.get("text") or "").strip()
        if not text:
            self._send(chat_id, [NOT_TEXT])
            return
        if text.startswith("/"):
            self._command(chat_id, user_id, text)
        else:
            self._question(chat_id, user_id, text)

    # -------------------------------------------------------------- commands

    def _command(self, chat_id: int, user_id: int, text: str) -> None:
        name = text.split()[0].split("@")[0].lower()
        if name == "/start":
            self._send(chat_id, [START.format(limit=self.cfg.daily_per_user)])
        elif name == "/help":
            self._send(chat_id, [HELP.format(limit=self.cfg.daily_per_user)])
        elif name == "/stats":
            decision = self.limiter.peek(user_id)
            used = self.limiter.used_today(user_id)
            lines = [
                "<b>Ваш лимит</b>",
                f"Использовано сегодня: {used} из {self.cfg.daily_per_user}.",
            ]
            if decision.allowed:
                lines.append(f"Осталось: {decision.remaining}.")
            else:
                lines.append(f"Лимит исчерпан, обнулится через {_human_left(decision.retry_after_seconds)}.")
            self._send(chat_id, ["\n".join(lines)])
        elif name == "/health":
            health = self.rag.health()
            status = str(health.get("status") or "unknown")
            ok = status.lower() in {"ok", "healthy", "ready", "up"}
            self._send(
                chat_id,
                [
                    f"<b>База знаний</b>: {'✅ ' + status if ok else '⚠️ ' + status}\n"
                    f"<b>Лимит на человека</b>: {self.cfg.daily_per_user} в сутки"
                ],
            )
        else:
            self._send(chat_id, ["Не знаю такую команду. Список — /help."])
        self.log.event("command", chat_id=chat_id, user_id=user_id, command=name)

    # -------------------------------------------------------------- question

    def _question(self, chat_id: int, user_id: int, text: str) -> None:
        if len(text) > self.cfg.max_question_chars:
            self._send(
                chat_id,
                [TOO_LONG.format(chars=len(text), limit=self.cfg.max_question_chars)],
            )
            return

        decision = self.limiter.peek(user_id)
        if not decision.allowed:
            template = LIMIT_GLOBAL if decision.reason == "global" else LIMIT_USER
            self._send(
                chat_id,
                [template.format(limit=decision.limit, left=_human_left(decision.retry_after_seconds))],
            )
            self.log.event(
                "limit_blocked", chat_id=chat_id, user_id=user_id, reason=decision.reason
            )
            return

        self.tg.send_typing(chat_id)
        started = time.monotonic()
        try:
            answer = self.rag.ask(text)
        except RagError as exc:
            self.log.event("rag_error", chat_id=chat_id, user_id=user_id, error=str(exc))
            self._send(chat_id, [RAG_DOWN])
            return

        # Only a real answer costs a question: a failure above keeps the limit intact.
        self.limiter.consume(user_id)
        latency = round(time.monotonic() - started, 3)

        note = UNSUPPORTED if answer.unsupported else ""
        if answer.unsupported and self.cfg.escalation_webhook_url:
            if self._escalate(user_id, chat_id, text):
                note = f"{UNSUPPORTED}\n{ESCALATED}"

        chunks = render_answer(
            answer,
            chunk_size=self.cfg.chunk_size,
            max_chars=self.cfg.max_answer_chars,
            max_sources=self.cfg.max_sources,
            note=note,
        )
        self._send(chat_id, chunks)
        self.log.event(
            "answer",
            chat_id=chat_id,
            user_id=user_id,
            question=text,
            chars=len(answer.text),
            sources=len(answer.sources),
            unsupported=answer.unsupported,
            cached=answer.cached,
            latency_ms=round(answer.latency_ms or latency * 1000),
            chunks=len(chunks),
        )

    # ------------------------------------------------------------- escalation

    def _escalate(self, user_id: int, chat_id: int, question: str) -> bool:
        payload = json.dumps(
            {
                "source": "telegram-bot",
                "user_id": user_id,
                "chat_id": chat_id,
                "question": question if self.cfg.log_questions else "",
                "handled": False,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            self.cfg.escalation_webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                response.read()
        except (urllib.error.URLError, OSError) as exc:
            self.log.event("escalation_error", chat_id=chat_id, error=str(exc))
            return False
        self.log.event("escalated", chat_id=chat_id, user_id=user_id)
        return True

    # ------------------------------------------------------------------ send

    def _send(self, chat_id: int, chunks: list[str]) -> None:
        for chunk in chunks:
            if not chunk.strip():
                continue
            try:
                self.tg.send_message(chat_id, chunk)
            except TelegramError as exc:
                if exc.status == 429:
                    time.sleep(min(exc.retry_after or 3, 30))
                    try:
                        self.tg.send_message(chat_id, chunk)
                    except TelegramError as again:
                        self.log.event("send_error", chat_id=chat_id, error=str(again))
                        return
                elif exc.status == 400:
                    # Bad HTML: resend the same text without markup.
                    try:
                        self.tg.send_plain(chat_id, _plain(chunk))
                    except TelegramError as again:
                        self.log.event("send_error", chat_id=chat_id, error=str(again))
                        return
                else:
                    # 403 means the user blocked the bot: nothing to do, keep going.
                    self.log.event("send_error", chat_id=chat_id, error=str(exc))
                    return
