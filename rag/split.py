"""LLM query splitting: one search query per article a question needs."""
from __future__ import annotations

import json

from .llm import LLM

PROMPT = """Split this question into the separate searches needed to answer \
it from a news archive: one short search query per article or fact it \
depends on (1 to 4). Keep outlet names, people, products and dates in the \
query they belong to. Do not answer the question.

Question: {q}

Reply as JSON: {{"queries": ["...", "..."]}}"""


class Splitter:
    def __init__(self, llm: LLM | None = None):
        self.llm = llm or LLM()

    def split(self, question: str) -> list[str]:
        out = self.llm.chat([{"role": "user",
                              "content": PROMPT.format(q=question)}],
                            fmt="json")
        try:
            qs = json.loads(out["text"]).get("queries", [])
        except (json.JSONDecodeError, AttributeError):
            qs = []
        qs = [q.strip() for q in qs if isinstance(q, str) and q.strip()][:4]
        return qs or [question]
