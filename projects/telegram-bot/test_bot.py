# -*- coding: utf-8 -*-
"""Offline tests for the bot: no Telegram token, no network, no RAG server.

A local HTTP stub plays both Telegram and the RAG API, so the real clients are
exercised over a real socket: urllib, JSON parsing, timeouts and error mapping
are covered, not mocked away.

Run from projects/telegram-bot:

    python -m unittest test_bot -v
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bot import config, textfmt
from bot.handlers import Bot
from bot.logging_utils import EventLog
from bot.limits import Limiter
from bot.rag_client import Answer, RagClient, RagError, Source, _title_and_url
from bot.telegram_api import TelegramClient, TelegramError

TOKEN = "123456:TEST-TOKEN"


class Stub(BaseHTTPRequestHandler):
    """Telegram + RAG in one local server."""

    sent: list[dict] = []
    headers: list[dict] = []
    rag_answer = "Ответ по документации."
    rag_status = 200
    fail_html = False
    rate_limit_once = False
    unauthorized = False
    health = {"status": "ok", "chunks": 120}

    def log_message(self, *args):  # keep the test output clean
        pass

    def _reply(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - http.server naming
        if self.path == "/health":
            return self._reply(200, Stub.health)
        return self._reply(404, {"error": "not found"})

    def do_POST(self):  # noqa: N802 - http.server naming
        Stub.headers.append({k.lower(): v for k, v in self.headers.items()})
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        payload = json.loads(raw.decode("utf-8") or "{}")
        path = self.path

        if path.startswith("/bot"):
            method = path.rsplit("/", 1)[-1]
            if method == "getMe":
                if Stub.unauthorized:
                    return self._reply(401, {"ok": False, "description": "Unauthorized"})
                return self._reply(200, {"ok": True, "result": {"username": "demo_bot", "id": 1}})
            if method == "getUpdates":
                return self._reply(200, {"ok": True, "result": []})
            if method == "sendChatAction":
                return self._reply(200, {"ok": True, "result": True})
            if method == "setMyCommands":
                return self._reply(200, {"ok": True, "result": True})
            if method == "sendMessage":
                text = payload.get("text", "")
                if Stub.rate_limit_once:
                    Stub.rate_limit_once = False
                    return self._reply(
                        429,
                        {"ok": False, "description": "Too Many Requests", "parameters": {"retry_after": 1}},
                    )
                if Stub.fail_html and payload.get("parse_mode") == "HTML" and "BAD_HTML" in text:
                    return self._reply(400, {"ok": False, "description": "Bad Request: can't parse entities"})
                Stub.sent.append({"method": method, "payload": payload})
                return self._reply(200, {"ok": True, "result": {"message_id": len(Stub.sent)}})
            return self._reply(404, {"ok": False, "description": "unknown method"})

        if path == "/query":
            if Stub.rag_status != 200:
                return self._reply(Stub.rag_status, {"detail": "boom"})
            return self._reply(
                200,
                {
                    "answer": Stub.rag_answer,
                    "sources": [
                        {"source": "https://example.org/docs/rag.md", "score": 0.9},
                        {"source": "notes/architecture.pdf", "score": 0.5},
                        {"source": "https://example.org/a", "score": 0.4},
                        {"source": "https://example.org/b", "score": 0.3},
                    ],
                    "unsupported": False,
                    "cached": False,
                    "latency_ms": 42.0,
                },
            )
        if path == "/health":
            return self._reply(200, Stub.health)

        return self._reply(404, {"error": "not found"})


class BotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Stub.sent = []
        Stub.headers = []
        Stub.rag_answer = "Ответ по документации."
        Stub.rag_status = 200
        Stub.fail_html = False
        Stub.rate_limit_once = False
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    # ------------------------------------------------------------- helpers

    def make(self, **overrides) -> Bot:
        cfg = config.Config(
            telegram_token=TOKEN,
            rag_api_url=self.base,
            state_file=os.path.join(self.tmp.name, "limits.json"),
            offset_file=os.path.join(self.tmp.name, "offset.json"),
            log_file=os.path.join(self.tmp.name, "bot.jsonl"),
            daily_per_user=overrides.pop("daily_per_user", 2),
            daily_global=overrides.pop("daily_global", 100),
            **overrides,
        )
        telegram = TelegramClient(cfg.telegram_token, api_base=self.base)
        rag = RagClient(cfg.rag_api_url, max_sources=cfg.max_sources, timeout=5)
        limiter = Limiter(cfg.state_file, per_user=cfg.daily_per_user, global_limit=cfg.daily_global)
        log = EventLog(cfg.log_file, log_questions=cfg.log_questions, secrets=(cfg.telegram_token,))
        return Bot(cfg, telegram, rag, limiter, log)

    @staticmethod
    def update(text: str, user_id: int = 7) -> dict:
        return {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "from": {"id": user_id, "is_bot": False},
                "chat": {"id": user_id, "type": "private"},
                "text": text,
            },
        }

    def texts(self) -> list[str]:
        return [item["payload"]["text"] for item in Stub.sent if item["method"] == "sendMessage"]

    # -------------------------------------------------------------- config

    def test_config_requires_token_and_url(self):
        with self.assertRaises(config.ConfigError) as caught:
            config.load({})
        self.assertIn("TELEGRAM_BOT_TOKEN", str(caught.exception))

        with self.assertRaises(config.ConfigError):
            config.load({"TELEGRAM_BOT_TOKEN": "x", "RAG_API_URL": "ftp://no"})

    def test_dotenv_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text(
                "# comment\nA=1\nexport B = \"two\"\nC='three'\nbroken\n",
                encoding="utf-8",
            )
            values = config.read_dotenv(path)
            self.assertEqual(values, {"A": "1", "B": "two", "C": "three"})
            self.assertEqual(config.read_dotenv(Path(tmp) / "missing"), {})

    def test_config_defaults_and_overrides(self):
        cfg = config.load({"TELEGRAM_BOT_TOKEN": "x", "RAG_API_URL": "http://127.0.0.1:8000/"})
        self.assertEqual(cfg.rag_api_url, "http://127.0.0.1:8000")
        self.assertEqual(cfg.daily_per_user, 20)
        self.assertFalse(cfg.log_questions)
        self.assertEqual(cfg.query_url, "http://127.0.0.1:8000/query")

    # -------------------------------------------------------------- limits

    def test_limit_per_user_and_reset(self):
        path = os.path.join(self.tmp.name, "l.json")
        lim = Limiter(path, per_user=2, global_limit=100)
        self.assertTrue(lim.consume(1).allowed)
        self.assertTrue(lim.consume(1).allowed)
        blocked = lim.consume(1)
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.reason, "user")
        self.assertTrue(lim.consume(2).allowed)  # another user is unaffected
        self.assertEqual(lim.used_today(1), 2)

        # yesterday's file is ignored
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"date": "2000-01-01", "total": 99, "users": {"1": 99}}, handle)
        fresh = Limiter(path, per_user=2, global_limit=100)
        self.assertTrue(fresh.consume(1).allowed)

    def test_global_limit(self):
        lim = Limiter(os.path.join(self.tmp.name, "g.json"), per_user=10, global_limit=2)
        lim.consume(1)
        lim.consume(2)
        blocked = lim.consume(3)
        self.assertFalse(blocked.allowed)
        self.assertEqual(blocked.reason, "global")

    # ----------------------------------------------------------- formatting

    def test_escape_and_chunking(self):
        self.assertEqual(textfmt.esc("<b>a & b</b>"), "&lt;b&gt;a &amp; b&lt;/b&gt;")
        chunks = textfmt.split_plain("a " * 3000, 1000)
        self.assertTrue(all(len(chunk) <= 1000 for chunk in chunks))
        self.assertGreater(len(chunks), 2)

        # an entity must never be cut in half: every & needs its ; inside the chunk
        chunks = textfmt.split_plain("x" * 9 + "&amp; y" * 500, 40)
        for chunk in chunks:
            if "&" in chunk:
                self.assertTrue(chunk.rstrip().endswith(";") or ";" in chunk.split("&", 1)[1])
            self.assertFalse(chunk.endswith(("&", "&a", "&am", "&amp")))

    def test_render_answer_has_sources_and_limit(self):
        answer = Answer(
            text="Текст ответа.",
            sources=[Source("h/p1", "https://h/p1"), Source("file.pdf")],
        )
        chunks = textfmt.render_answer(answer, chunk_size=2000, max_chars=8000, max_sources=3)
        joined = "\n".join(chunks)
        self.assertIn("Источники", joined)
        self.assertIn('<a href="https://h/p1">h/p1</a>', joined)
        self.assertIn("file.pdf", joined)

    def test_citations_are_stripped(self):
        self.assertEqual(
            textfmt.strip_citations("Thunder is caused [1](msmarco#12) by lightning [2](msmarco#13)."),
            "Thunder is caused by lightning.",
        )
        chunks = textfmt.render_answer(Answer(text="Ответ [1](msmarco#12) готов."), chunk_size=2000)
        self.assertNotIn("msmarco#12", "\n".join(chunks))
        self.assertIn("Ответ готов.", "\n".join(chunks))

    def test_source_title_prefers_document_id(self):
        self.assertEqual(_title_and_url("msmarco", "msmarco#77").title, "msmarco#77")
        self.assertEqual(_title_and_url("msmarco", "127818").title, "msmarco#127818")
        self.assertEqual(_title_and_url("msmarco").title, "msmarco")
        self.assertEqual(_title_and_url("", "42").title, "42")
        self.assertEqual(_title_and_url("https://h/p1/p2.md", "id").title, "h/p2.md")

    def test_render_answer_truncates(self):
        chunks = textfmt.render_answer(Answer(text="word " * 1000), max_chars=50)
        self.assertIn("сокращён", "\n".join(chunks))

    # ------------------------------------------------------------- rag client

    def test_rag_answer_and_errors(self):
        rag = RagClient(self.base, timeout=5)
        answer = rag.ask("вопрос")
        self.assertIn("Ответ", answer.text)
        self.assertEqual(len(answer.sources), 3)  # max_sources default
        self.assertEqual(answer.sources[0].title, "example.org/rag.md")

        Stub.rag_status = 500
        with self.assertRaises(RagError):
            rag.ask("вопрос")
        Stub.rag_status = 200
        Stub.rag_answer = "   "
        with self.assertRaises(RagError):
            rag.ask("вопрос")

    def test_rag_auth_headers(self):
        RagClient(self.base, token="secret", timeout=5).ask("вопрос")
        self.assertEqual(Stub.headers[-1].get("x-api-key"), "secret")
        self.assertNotIn("authorization", Stub.headers[-1])

        RagClient(self.base, token="secret", timeout=5, auth_header="authorization").ask("вопрос")
        self.assertEqual(Stub.headers[-1].get("authorization"), "Bearer secret")
        self.assertNotIn("x-api-key", Stub.headers[-1])

    def test_rag_unreachable(self):
        rag = RagClient("http://127.0.0.1:1", timeout=2)
        with self.assertRaises(RagError):
            rag.ask("вопрос")

    # -------------------------------------------------------------- handlers

    def test_start_help_and_unknown_command(self):
        bot = self.make()
        bot.handle_update(self.update("/start"))
        self.assertIn("Бот с доступом", self.texts()[0])
        self.assertIn("2 вопросов в сутки", self.texts()[0])

        Stub.sent = []
        bot.handle_update(self.update("/help"))
        self.assertIn("/stats", self.texts()[0])

        Stub.sent = []
        bot.handle_update(self.update("/nope"))
        self.assertIn("Не знаю такую команду", self.texts()[0])

    def test_stats_and_health(self):
        bot = self.make()
        bot.handle_update(self.update("/stats"))
        self.assertIn("Использовано сегодня: 0 из 2", self.texts()[0])

        Stub.sent = []
        bot.handle_update(self.update("/health"))
        self.assertIn("ok", self.texts()[0])

    def test_question_answers_with_sources(self):
        bot = self.make()
        bot.handle_update(self.update("как устроен RAG?"))
        text = self.texts()[0]
        self.assertIn("Ответ по документации", text)
        self.assertIn("Источники", text)
        self.assertEqual(bot.limiter.used_today(7), 1)

    def test_question_limit_and_no_charge_on_error(self):
        bot = self.make(daily_per_user=1)
        bot.handle_update(self.update("первый"))
        self.assertEqual(bot.limiter.used_today(7), 1)

        Stub.sent = []
        bot.handle_update(self.update("второй"))
        self.assertIn("Лимит на сегодня исчерпан", self.texts()[0])

        # a failing RAG must not consume the other user's question
        Stub.rag_status = 500
        bot.handle_update(self.update("третий", user_id=8))
        self.assertIn("не отвечает", " ".join(self.texts()))
        self.assertEqual(bot.limiter.used_today(8), 0)

    def test_long_question_rejected(self):
        bot = self.make(max_question_chars=10)
        bot.handle_update(self.update("x" * 11))
        self.assertIn("Слишком длинный вопрос", self.texts()[0])
        self.assertEqual(bot.limiter.used_today(7), 0)

    def test_non_text_message(self):
        bot = self.make()
        update = self.update("")
        update["message"]["text"] = ""
        update["message"]["sticker"] = {"file_id": "x"}
        bot.handle_update(update)
        self.assertIn("только текст", self.texts()[0])

    def test_unsupported_answer_is_flagged(self):
        bot = self.make()
        original = RagClient.ask

        def fake(self, question):
            return Answer(text="Не знаю.", unsupported=True)

        RagClient.ask = fake
        try:
            bot.handle_update(self.update("что-то сложное"))
        finally:
            RagClient.ask = original
        self.assertIn("нет прямого ответа", self.texts()[0])

    def test_escalation_posts_to_webhook(self):
        bot = self.make(escalation_webhook_url=self.base + "/query")
        original = RagClient.ask
        RagClient.ask = lambda self, question: Answer(text="Не знаю.", unsupported=True)
        try:
            bot.handle_update(self.update("сложный вопрос"))
        finally:
            RagClient.ask = original
        self.assertIn("Передал вопрос оператору", self.texts()[0])

    def test_html_failure_falls_back_to_plain(self):
        Stub.fail_html = True
        bot = self.make()
        bot._send(7, ["BAD_HTML <b>текст</b>"])
        self.assertNotIn("parse_mode", Stub.sent[-1]["payload"])
        self.assertIn("BAD_HTML текст", Stub.sent[-1]["payload"]["text"])

    def test_rate_limit_is_retried(self):
        Stub.rate_limit_once = True
        bot = self.make()
        bot._send(7, ["привет"])
        self.assertEqual(len(Stub.sent), 1)
        self.assertEqual(Stub.sent[0]["payload"]["text"], "привет")

    def test_bot_ignores_other_bots(self):
        bot = self.make()
        update = self.update("привет")
        update["message"]["from"]["is_bot"] = True
        bot.handle_update(update)
        self.assertEqual(Stub.sent, [])

    # -------------------------------------------------------------- logging

    def test_log_hides_question_by_default(self):
        bot = self.make()
        bot.handle_update(self.update("секретный вопрос"))
        with open(bot.cfg.log_file, encoding="utf-8") as handle:
            body = handle.read()
        self.assertIn('"event": "answer"', body)
        self.assertNotIn("секретный вопрос", body)

    def test_log_keeps_question_when_enabled(self):
        bot = self.make(log_questions=True)
        bot.handle_update(self.update("нужный вопрос"))
        with open(bot.cfg.log_file, encoding="utf-8") as handle:
            body = handle.read()
        self.assertIn("нужный вопрос", body)

    def test_log_redacts_token(self):
        log = EventLog(os.path.join(self.tmp.name, "r.jsonl"), secrets=(TOKEN,))
        log.event("test", error=f"url https://api.telegram.org/bot{TOKEN}/getMe failed")
        with open(log.path, encoding="utf-8") as handle:
            body = handle.read()
        self.assertNotIn(TOKEN, body)
        self.assertIn("***", body)


class OffsetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_round_trip_and_corrupt_file(self):
        from bot.__main__ import read_offset, write_offset

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "state", "offset.json")
            self.assertEqual(read_offset(path), 0)
            write_offset(path, 42)
            self.assertEqual(read_offset(path), 42)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            self.assertEqual(read_offset(path), 0)

    def test_run_starts_and_stops(self):
        from bot.__main__ import read_offset, run, write_offset

        Stub.sent = []
        with tempfile.TemporaryDirectory() as tmp:
            cfg = config.Config(
                telegram_token=TOKEN,
                rag_api_url=self.base,
                state_file=os.path.join(tmp, "limits.json"),
                offset_file=os.path.join(tmp, "state", "offset.json"),
                log_file=os.path.join(tmp, "bot.jsonl"),
            )
            write_offset(cfg.offset_file, 5)
            telegram = TelegramClient(cfg.telegram_token, api_base=self.base)
            bot = Bot(
                cfg,
                telegram,
                RagClient(cfg.rag_api_url, timeout=5),
                Limiter(cfg.state_file, per_user=2, global_limit=10),
                EventLog(cfg.log_file),
            )
            run(cfg, bot, stop_after=1)
            # No updates arrived, so the stored offset is untouched.
            self.assertEqual(read_offset(cfg.offset_file), 5)
            with open(cfg.log_file, encoding="utf-8") as handle:
                self.assertIn('"event": "start"', handle.read())

    def test_bad_token_is_reported_not_raised(self):
        from bot.__main__ import run

        Stub.unauthorized = True
        self.addCleanup(setattr, Stub, "unauthorized", False)
        with tempfile.TemporaryDirectory() as tmp:
            cfg = config.Config(
                telegram_token=TOKEN,
                rag_api_url=self.base,
                state_file=os.path.join(tmp, "limits.json"),
                offset_file=os.path.join(tmp, "state", "offset.json"),
                log_file=os.path.join(tmp, "bot.jsonl"),
            )
            telegram = TelegramClient(cfg.telegram_token, api_base=self.base)
            bot = Bot(
                cfg,
                telegram,
                RagClient(cfg.rag_api_url, timeout=5),
                Limiter(cfg.state_file, per_user=2, global_limit=10),
                EventLog(cfg.log_file),
            )
            self.assertEqual(run(cfg, bot, stop_after=1), 2)  # reports, does not raise
            # Nothing was logged: the loop never started.
            self.assertFalse(os.path.exists(cfg.log_file))


if __name__ == "__main__":
    unittest.main(verbosity=2)
