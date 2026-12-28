"""Loaders that turn the raw files into documents and labelled queries."""
from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass, field

from . import config
from .labels import find_span


@dataclass
class Doc:
    ext_id: str
    title: str
    body: str
    source: str | None = None
    url: str | None = None
    published_at: str | None = None


@dataclass
class Evidence:
    ext_id: str  # document ext_id
    span: tuple[int, int] | None  # fact span in that body; None = doc-level


@dataclass
class Query:
    qid: str
    text: str
    answer: str | None
    qtype: str
    evidence: list[Evidence] = field(default_factory=list)


def _raw(*parts):
    return os.path.join(config.RAW_DIR, *parts)


def multihop_docs() -> list[Doc]:
    with open(_raw("multihop", "corpus.json")) as f:
        rows = json.load(f)
    # Titles are unique in this corpus and are what the evidence refers to.
    return [Doc(ext_id=r["title"], title=r["title"], body=r["body"],
                source=r.get("source"), url=r.get("url"),
                published_at=r.get("published_at")) for r in rows]


def multihop_queries(docs: list[Doc] | None = None) -> list[Query]:
    docs = docs or multihop_docs()
    body = {d.ext_id: d.body for d in docs}
    with open(_raw("multihop", "MultiHopRAG.json")) as f:
        rows = json.load(f)
    out = []
    for i, r in enumerate(rows):
        ev = []
        for e in r["evidence_list"]:
            span = find_span(body[e["title"]], e["fact"])
            ev.append(Evidence(e["title"], span))
        out.append(Query(f"mh{i:04d}", r["query"], r["answer"],
                         r["question_type"], ev))
    return out


def scifact_docs() -> list[Doc]:
    import pyarrow.parquet as pq
    t = pq.read_table(_raw("scifact", "corpus.parquet")).to_pylist()
    return [Doc(ext_id=str(r["_id"]), title=r["title"] or "",
                body=r["text"]) for r in t]


def scifact_queries() -> list[Query]:
    import pyarrow.parquet as pq
    text = {str(r["_id"]): r["text"] for r in
            pq.read_table(_raw("scifact", "queries.parquet")).to_pylist()}
    rel: dict[str, list[str]] = {}
    with open(_raw("scifact", "test.tsv")) as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if int(row["score"]) > 0:
                rel.setdefault(row["query-id"], []).append(row["corpus-id"])
    return [Query(f"sf{q}", text[q], None, "scifact",
                  [Evidence(d, None) for d in ds]) for q, ds in rel.items()]


CORPORA = {
    "multihop": (multihop_docs, multihop_queries),
    "scifact": (scifact_docs, lambda docs=None: scifact_queries()),
}
