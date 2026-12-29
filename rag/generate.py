"""Grounded answer generation with numbered citations and abstention."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .retrieve import Passage

ABSTAIN = "Insufficient information."

SYSTEM = f"""You answer questions using ONLY the numbered news passages \
provided. Each passage shows its outlet and publication date.

Reply in exactly this format:
Answer: <the shortest complete answer: a name, a few words, or Yes/No>
Explanation: <1-3 sentences. After every claim put the number of the \
passage that supports it, like [2] or [1][3].>

Rules:
- Use only facts stated in the passages. Do not use outside knowledge.
- If the passages do not contain enough to answer, reply exactly:
Answer: {ABSTAIN}
Explanation: <one sentence on what is missing>
- Yes/No questions get "Yes" or "No" as the answer.
- Cite only passages that actually state the claim."""


def format_passages(passages: list[Passage]) -> str:
    blocks = []
    for i, p in enumerate(passages, 1):
        meta = ", ".join(x for x in (p.source, p.published_at) if x)
        blocks.append(f"[{i}] {p.title} ({meta})\n{p.text.strip()}")
    return "\n\n".join(blocks)


def messages(question: str, passages: list[Passage]) -> list[dict]:
    user = (f"Passages:\n\n{format_passages(passages)}\n\n"
            f"Question: {question}")
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": user}]


def closed_book_messages(question: str) -> list[dict]:
    sys = ("Answer the question from your own knowledge. Reply exactly as\n"
           "Answer: <shortest complete answer, or Yes/No>\n"
           f"If you do not know, reply: Answer: {ABSTAIN}")
    return [{"role": "system", "content": sys},
            {"role": "user", "content": f"Question: {question}"}]


_ANSWER = re.compile(r"^\s*\**answer\**\s*:\s*(.*)$", re.IGNORECASE | re.MULTILINE)
_EXPL = re.compile(r"^\s*\**explanation\**\s*:\s*(.*)", re.IGNORECASE | re.MULTILINE | re.DOTALL)
_CITE = re.compile(r"\[(\d+)\]")
_CITE_RUN = re.compile(r"\s*(\[\d+\])+")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'])")


@dataclass
class Claim:
    text: str
    cites: list[int]  # 1-based passage numbers


@dataclass
class Parsed:
    answer: str
    explanation: str
    abstained: bool
    claims: list[Claim] = field(default_factory=list)
    cited: list[int] = field(default_factory=list)  # unique, in order
    bad_cites: int = 0  # numbers outside 1..k


def is_abstention(answer: str) -> bool:
    a = answer.lower()
    return ("insufficient information" in a or "not enough information" in a
            or a.strip(" .") in ("unknown", "n/a", "cannot be determined"))


def parse(text: str, k: int) -> Parsed:
    m = _ANSWER.search(text)
    answer = (m.group(1) if m else text.strip().splitlines()[0]
              if text.strip() else "").strip()
    e = _EXPL.search(text)
    expl = e.group(1).strip() if e else ""
    claims, cited, bad = [], [], 0
    for sent in _SENT.split(expl) if expl else []:
        nums = [int(n) for n in _CITE.findall(sent)]
        good = [n for n in nums if 1 <= n <= k]
        bad += len(nums) - len(good)
        claims.append(Claim(_CITE_RUN.sub("", sent).strip(), good))
        cited += [n for n in good if n not in cited]
    return Parsed(answer, expl, is_abstention(answer), claims, cited, bad)
