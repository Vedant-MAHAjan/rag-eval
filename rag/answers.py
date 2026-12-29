"""Answer scoring against MultiHop-RAG gold answers."""
from __future__ import annotations

import re
import string

_ARTICLES = re.compile(r"\b(a|an|the)\b")


def normalize(s: str) -> str:
    s = s.lower().replace("\u2019", "'")
    s = "".join(ch for ch in s if ch not in string.punctuation)
    s = _ARTICLES.sub(" ", s)
    return " ".join(s.split())


def is_yes_no(gold: str) -> bool:
    return normalize(gold) in ("yes", "no")


def correct(pred: str, gold: str) -> bool:
    """Yes/no: first word must match. Otherwise the normalised gold answer
    must appear in the normalised prediction (MultiHop-RAG's own rule)."""
    p, g = normalize(pred), normalize(gold)
    if not p:
        return False
    if is_yes_no(gold):
        return p.split()[0] == g
    return g in p


def exact(pred: str, gold: str) -> bool:
    return normalize(pred) == normalize(gold)
