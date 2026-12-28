"""Retrieval metrics scored at the level of evidence facts.

Passages are (doc, ctx_start, ctx_end, n_tokens). A query's evidence is a
list of (doc, span) facts; span None means document-level relevance
(SciFact). Facts are de-duplicated per query.
"""
from __future__ import annotations

import math

from .labels import covers


def _hit(p, fact) -> bool:
    doc, span = fact
    if p[0] != doc:
        return False
    return span is None or covers((p[1], p[2]), span)


def unique_facts(evidence) -> list[tuple]:
    out = []
    for f in evidence:
        if f not in out:
            out.append(f)
    return out


def covered(passages, facts) -> list[set[int]]:
    """For each passage, the indices of facts it covers."""
    return [{j for j, f in enumerate(facts) if _hit(p, f)} for p in passages]


def score_query(passages, evidence, ks=(1, 5, 10, 20),
                budgets=(1024, 2048)) -> dict:
    facts = unique_facts(evidence)
    n = len(facts)
    cov = covered(passages, facts)
    out: dict[str, float] = {}
    for k in ks:
        got = set().union(*cov[:k]) if cov[:k] else set()
        out[f"recall@{k}"] = len(got) / n
        out[f"all@{k}"] = float(len(got) == n)
    first = next((i for i, c in enumerate(cov[:10]) if c), None)
    out["mrr@10"] = 0.0 if first is None else 1.0 / (first + 1)
    # nDCG@10 with gain 1 only for a passage covering a not-yet-covered fact.
    seen: set[int] = set()
    dcg = 0.0
    for i, c in enumerate(cov[:10]):
        if c - seen:
            dcg += 1.0 / math.log2(i + 2)
        seen |= c
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(n, 10)))
    out["ndcg@10"] = dcg / idcg
    for b in budgets:
        used, got = 0, set()
        for p, c in zip(passages, cov):
            if used + p[3] > b:
                break
            used += p[3]
            got |= c
        out[f"recall@{b}tok"] = len(got) / n
    docs = {d for d, _ in facts}
    top_docs = {p[0] for p in passages[:10]}
    out["doc_recall@10"] = len(docs & top_docs) / len(docs)
    return out


def doc_ndcg(passages, relevant: set[str], k: int = 10) -> dict:
    """Document-level metrics (BEIR style): chunk ranks roll up to the
    first occurrence of each document."""
    ranked, seen = [], set()
    for p in passages:
        if p[0] not in seen:
            seen.add(p[0])
            ranked.append(p[0])
    dcg = sum(1.0 / math.log2(i + 2)
              for i, d in enumerate(ranked[:k]) if d in relevant)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    first = next((i for i, d in enumerate(ranked[:k]) if d in relevant),
                 None)
    return {"ndcg@10": dcg / idcg,
            "recall@10": len(relevant & set(ranked[:k])) / len(relevant),
            "mrr@10": 0.0 if first is None else 1.0 / (first + 1)}
