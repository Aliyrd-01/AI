# -*- coding: utf-8 -*-
"""Append-only JSONL log with secret redaction.

One line per event, written with a single `write` so a crash cannot interleave
two records. Questions are stored only when `log_questions` is on: a public demo
must not keep what strangers ask about.
"""

from __future__ import annotations

import json
import os
import re
import time

_REDACTED = "***"


class EventLog:
    def __init__(self, path: str, log_questions: bool = False, secrets: tuple[str, ...] = ()):
        self.path = path
        self.log_questions = log_questions
        self._secrets = tuple(s for s in secrets if s)

    def _clean(self, value: str) -> str:
        text = str(value)
        for secret in self._secrets:
            text = text.replace(secret, _REDACTED)
        # Long digit runs look like tokens; keep the first bite only.
        text = re.sub(r"(?<=\d{6})\d{4,}", _REDACTED, text)
        return text[:600]

    def event(self, name: str, **fields) -> None:
        record = {"ts": round(time.time(), 3), "event": name}
        for key, value in fields.items():
            if value is None:
                continue
            if isinstance(value, str):
                record[key] = self._clean(value)
            else:
                record[key] = value
        if not self.log_questions:
            record.pop("question", None)

        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(line)
