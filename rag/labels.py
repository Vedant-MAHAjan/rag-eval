"""Chunk-level relevance labels derived from MultiHop-RAG evidence facts.

A fact is a verbatim span of its article body. A retrieved passage covers
a fact when it holds at least COVER of the fact's characters.
"""
from __future__ import annotations

import re

COVER = 0.5


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def find_span(body: str, fact: str) -> tuple[int, int] | None:
    """Character span of fact in body; tolerant of whitespace differences."""
    i = body.find(fact)
    if i >= 0:
        return i, i + len(fact)
    # Fall back to a whitespace-insensitive regex.
    words = [re.escape(w) for w in _norm_ws(fact).split(" ") if w]
    if not words:
        return None
    m = re.search(r"\s+".join(words), body)
    return (m.start(), m.end()) if m else None


def overlap(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def covers(passage: tuple[int, int], fact: tuple[int, int],
           threshold: float = COVER) -> bool:
    length = fact[1] - fact[0]
    return length > 0 and overlap(passage, fact) / length >= threshold
