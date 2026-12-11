# -*- coding: utf-8 -*-
"""Telegram-safe formatting: HTML escaping and chunking under the 4096 limit."""

from __future__ import annotations

import re

from .rag_client import Answer

MAX_TELEGRAM_CHARS = 4096

_CITATION = re.compile(r"\s*\[\d+\]\([^)]*\)")


def strip_citations(text: str) -> str:
    """Drops inline `[1](msmarco#12)` markers: the sources are listed below."""
    return _CITATION.sub("", text or "").strip()


def esc(text: str) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def split_plain(text: str, size: int) -> list[str]:
    """Splits already-escaped text into chunks without cutting HTML entities."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks: list[str] = []
    rest = text
    while len(rest) > size:
        window = rest[:size]
        cut = window.rfind("\n\n")
        if cut < size // 2:
            cut = window.rfind("\n")
        if cut < size // 2:
            cut = window.rfind(" ")
        if cut < size // 2:
            cut = size
        # Never cut inside an entity like &amp; or &lt;
        amp = rest.rfind("&", 0, cut)
        if amp != -1 and ";" not in rest[amp:cut]:
            cut = amp
        if cut <= 0:
            cut = size
        chunks.append(rest[:cut].rstrip())
        rest = rest[cut:].lstrip()
    if rest:
        chunks.append(rest)
    return chunks


def render_answer(answer: Answer, chunk_size: int = 3800, max_chars: int = 8000,
                  max_sources: int = 3, note: str = "", sources_label: str = "Источники",
                  truncated_label: str = "<i>…ответ сокращён</i>") -> list[str]:
    """Turns an Answer into one or more Telegram HTML messages."""
    body = strip_citations(answer.text)
    truncated = False
    if len(body) > max_chars:
        body = body[:max_chars].rsplit(" ", 1)[0]
        truncated = True

    parts: list[str] = []
    if note:
        parts.append(note)
    parts.append(esc(body))
    if truncated:
        parts.append(truncated_label)

    sources = answer.sources[:max_sources]
    if sources:
        lines = [f"<b>{esc(sources_label)}</b>"]
        for index, source in enumerate(sources, start=1):
            name = esc(source.label())
            if source.url:
                lines.append(f'{index}. <a href="{esc(source.url)}">{name}</a>')
            else:
                lines.append(f"{index}. {name}")
        parts.append("\n".join(lines))

    text = "\n\n".join(parts)
    chunks = split_plain(text, min(chunk_size, MAX_TELEGRAM_CHARS - 8))
    return chunks or [text[:MAX_TELEGRAM_CHARS]]
