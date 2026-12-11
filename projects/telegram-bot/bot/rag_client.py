# -*- coding: utf-8 -*-
"""Client for the production RAG API (hub/rag/module_12_api.py).

The API returns:

    POST /query {"question": "...", "top_k": 5, "strategy": "hybrid"}
    -> {"answer": str, "sources": [{"text_snippet", "source", "score", "lang"}],
        "unsupported": bool, "cached": bool, "latency_ms": float}

Only the fields the bot needs are exposed here, so a schema change is a
one-file fix. Standard library only: no requests, no SDK.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class RagError(RuntimeError):
    """The RAG API could not answer (network, timeout, bad status, bad JSON)."""


@dataclass(frozen=True)
class Source:
    title: str
    url: str = ""
    score: float = 0.0

    def label(self) -> str:
        return self.title or self.url or "source"


@dataclass(frozen=True)
class Answer:
    text: str
    sources: list[Source] = field(default_factory=list)
    unsupported: bool = False
    cached: bool = False
    latency_ms: float = 0.0


def _title_and_url(raw: str, ident: str = "") -> Source:
    """`source` is either a URL, a file path, or a short document id."""
    value = (raw or "").strip()
    if value.startswith(("http://", "https://")):
        # Keep the host plus the last path segment: short enough for a chat bubble.
        host = value.split("//", 1)[-1].split("/", 1)[0]
        tail = value.rstrip("/").rsplit("/", 1)[-1]
        return Source(title=f"{host}/{tail}" if tail and tail != host else host, url=value)
    # A plain corpus name repeats for every hit ("msmarco"), so the document id
    # from the API is what actually tells the passages apart.
    if not value:
        return Source(title=ident or "source", url="")
    if ident and ident != value:
        title = ident if "#" in ident else f"{value}#{ident}"
        return Source(title=title, url="")
    return Source(title=value, url="")


class RagClient:
    def __init__(self, url: str, token: str = "", top_k: int = 5, strategy: str = "",
                 timeout: int = 60, max_sources: int = 3, auth_header: str = "x-api-key"):
        self.url = url.rstrip("/") + "/query"
        self.token = token
        self.top_k = top_k
        self.strategy = strategy
        self.timeout = timeout
        self.max_sources = max_sources
        self.auth_header = (auth_header or "x-api-key").strip().lower()

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.token:
            # hub/rag/module_12_api.py reads X-API-Key; other deployments expect
            # a Bearer token. The header name is configurable, nothing else differs.
            if self.auth_header == "authorization":
                headers["Authorization"] = f"Bearer {self.token}"
            else:
                headers["X-API-Key"] = self.token
        return headers

    def ask(self, question: str) -> Answer:
        payload = {"question": question, "top_k": self.top_k}
        if self.strategy:
            payload["strategy"] = self.strategy

        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(self.url, data=body, headers=self._headers(), method="POST")

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise RagError(f"RAG API returned HTTP {code}") from exc
        except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            raise RagError(f"RAG API is unreachable: {exc}") from exc

        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RagError("RAG API returned invalid JSON") from exc

        answer = (data.get("answer") or "").strip()
        if not answer:
            raise RagError("RAG API returned an empty answer")

        sources = []
        for item in (data.get("sources") or [])[: self.max_sources]:
            if isinstance(item, dict):
                sources.append(_title_and_url(str(item.get("source") or ""), str(item.get("id") or "")))

        return Answer(
            text=answer,
            sources=sources,
            unsupported=bool(data.get("unsupported")),
            cached=bool(data.get("cached")),
            latency_ms=float(data.get("latency_ms") or 0.0),
        )

    def health(self) -> dict:
        request = urllib.request.Request(self.url.rsplit("/query", 1)[0] + "/health",
                                         headers=self._headers())
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # health is advisory, never fatal
            return {"status": "unknown", "error": str(exc)}
