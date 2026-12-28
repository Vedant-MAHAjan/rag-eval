"""Three chunking strategies that all keep character offsets into the body.

Offsets matter: the eval labels a chunk relevant by overlap with the
evidence fact's character span, so every chunk must map back exactly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_TOKEN = re.compile(r"\w+|[^\w\s]")
_WORD = re.compile(r"\S+")
# Split after . ! ? (optionally followed by a closing quote/bracket).
_SENT_END = re.compile(r"(?<=[.!?])[\"'\u201d\u2019)\]]*\s+")
_PARA = re.compile(r"\n\s*\n")


def approx_tokens(text: str) -> int:
    """Word-piece-ish count: words plus punctuation marks."""
    return len(_TOKEN.findall(text))


@dataclass(frozen=True)
class Chunk:
    ord: int
    start: int  # span of the indexed unit
    end: int
    ctx_start: int  # span of the passage handed to the generator
    ctx_end: int
    heading: str | None = None

    def text(self, body: str) -> str:
        return body[self.start:self.end]

    def context(self, body: str) -> str:
        return body[self.ctx_start:self.ctx_end]


def _spans(pattern: re.Pattern, text: str, base: int = 0):
    return [(m.start() + base, m.end() + base) for m in pattern.finditer(text)]


def sentences(body: str, start: int = 0, end: int | None = None):
    """Sentence spans (start, end) within body[start:end], whitespace trimmed."""
    end = len(body) if end is None else end
    out, cur = [], start
    for m in _SENT_END.finditer(body, start, end):
        out.append((cur, m.start()))
        cur = m.end()
    out.append((cur, end))
    return [_trim(body, s, e) for s, e in out if body[s:e].strip()]


def _trim(body: str, s: int, e: int):
    while s < e and body[s].isspace():
        s += 1
    while e > s and body[e - 1].isspace():
        e -= 1
    return s, e


def fixed_size(body: str, size: int = 200, overlap: int = 40) -> list[Chunk]:
    """Windows of `size` words, stepping size - overlap words."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = _spans(_WORD, body)
    out: list[Chunk] = []
    step = size - overlap
    for i in range(0, max(len(words), 1), step):
        win = words[i:i + size]
        if not win:
            break
        s, e = win[0][0], win[-1][1]
        out.append(Chunk(len(out), s, e, s, e))
        if i + size >= len(words):
            break
    return out


def sentence_window(body: str, window: int = 2) -> list[Chunk]:
    """Index single sentences; hand the generator +-`window` sentences."""
    sents = sentences(body)
    out = []
    for i, (s, e) in enumerate(sents):
        lo = sents[max(0, i - window)][0]
        hi = sents[min(len(sents) - 1, i + window)][1]
        out.append(Chunk(i, s, e, lo, hi))
    return out


def _is_heading(text: str) -> bool:
    t = text.strip()
    return (0 < len(t.split()) <= 12 and "\n" not in t
            and not re.search(r"[.!?:;,\"\u201d]$", t))


def structure_aware(body: str, max_words: int = 200) -> list[Chunk]:
    """Pack whole paragraphs under their heading; never cross a heading.

    Paragraphs longer than max_words are split on sentence boundaries.
    """
    paras = []
    cur = 0
    for m in _PARA.finditer(body):
        paras.append(_trim(body, cur, m.start()))
        cur = m.end()
    paras.append(_trim(body, cur, len(body)))
    paras = [p for p in paras if p[1] > p[0]]

    out: list[Chunk] = []
    heading: str | None = None
    buf: list[tuple[int, int]] = []
    buf_words = 0

    def flush():
        nonlocal buf, buf_words
        if buf:
            s, e = buf[0][0], buf[-1][1]
            out.append(Chunk(len(out), s, e, s, e, heading))
        buf, buf_words = [], 0

    for s, e in paras:
        text = body[s:e]
        if _is_heading(text):
            flush()
            heading = text.strip()
            continue
        pieces = [(s, e)]
        if len(text.split()) > max_words:
            pieces = _pack_sentences(body, s, e, max_words)
        for ps, pe in pieces:
            n = len(body[ps:pe].split())
            if buf and buf_words + n > max_words:
                flush()
            buf.append((ps, pe))
            buf_words += n
    flush()
    return out


def _pack_sentences(body, s, e, max_words):
    out, cur, words = [], None, 0
    for ss, se in sentences(body, s, e):
        n = len(body[ss:se].split())
        if cur and words + n > max_words:
            out.append(cur)
            cur, words = None, 0
        cur = (cur[0], se) if cur else (ss, se)
        words += n
    if cur:
        out.append(cur)
    return out


STRATEGIES = {
    "fixed": fixed_size,
    "sentence": sentence_window,
    "structure": structure_aware,
}


def chunk(body: str, strategy: str) -> list[Chunk]:
    return STRATEGIES[strategy](body)


def index_text(chunk_text: str, title: str, source: str | None,
               heading: str | None, prefix: bool = True) -> str:
    """Text that is embedded and full-text indexed."""
    if not prefix:
        return chunk_text
    head = f"{title} ({source})" if source else title
    if heading:
        head += f" | {heading}"
    return f"{head}\n{chunk_text}"
