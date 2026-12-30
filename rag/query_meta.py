"""Outlets and dates named in a question, parsed without an LLM.

Outlets are matched against the corpus's own source names. A source like
"FOX News - Lifestyle" is also reachable by its short name "FOX News",
which maps to every FOX News section.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"]
_DATE = re.compile(rf"\b({'|'.join(_MONTHS)})\s+(\d{{1,2}}),\s+(\d{{4}})\b")


def aliases(sources: list[str]) -> dict[str, set[str]]:
    """Lower-cased alias -> canonical source names."""
    out: dict[str, set[str]] = {}
    for s in sources:
        names = {s, re.split(r"\s+[|:]\s+|\s+-\s+|:\s", s)[0]}
        for n in names:
            n = n.strip().lower()
            if len(n) >= 3:
                out.setdefault(n, set()).add(s)
    return out


@dataclass
class QueryMeta:
    outlets: list[str] = field(default_factory=list)  # canonical sources
    groups: list[set[str]] = field(default_factory=list)  # one per mention
    dates: list[dt.date] = field(default_factory=list)


class MetaParser:
    def __init__(self, sources: list[str]):
        self.alias = aliases(sources)
        # Longest first so "The Independent" wins over "The".
        pats = sorted(self.alias, key=len, reverse=True)
        self._re = re.compile(
            r"(?<![\w])(" + "|".join(map(re.escape, pats)) + r")(?![\w])",
            re.IGNORECASE)

    def parse(self, question: str) -> QueryMeta:
        groups: list[set[str]] = []
        for m in self._re.finditer(question):
            g = self.alias[m.group(1).lower()]
            if g not in groups:
                groups.append(g)
        outlets = sorted(set().union(*groups)) if groups else []
        dates = []
        for mon, day, year in _DATE.findall(question):
            try:
                dates.append(dt.date(int(year), _MONTHS.index(mon) + 1,
                                     int(day)))
            except ValueError:
                continue
        return QueryMeta(outlets, groups, dates)


def near(published: str | None, dates: list[dt.date], days: int = 2) -> bool:
    if not published or not dates:
        return False
    d = dt.date.fromisoformat(published[:10])
    return any(abs((d - x).days) <= days for x in dates)
