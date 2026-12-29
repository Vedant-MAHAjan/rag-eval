"""Fixed stratified sample of MultiHop-RAG queries for generation evals."""
from __future__ import annotations

import random
from collections import defaultdict

from rag.datasets import multihop_queries


def stratified(n_answerable: int = 300, n_null: int = 100, seed: int = 0):
    qs = multihop_queries()
    by_type = defaultdict(list)
    for q in qs:
        by_type[q.qtype].append(q)
    rng = random.Random(seed)
    answerable = [t for t in by_type if t != "null_query"]
    total = sum(len(by_type[t]) for t in answerable)
    out = []
    for t in sorted(answerable):
        n = round(n_answerable * len(by_type[t]) / total)
        out += rng.sample(by_type[t], n)
    out += rng.sample(by_type["null_query"], n_null)
    return sorted(out, key=lambda q: q.qid)


def dev_slice(per_type: int = 10, seed: int = 1):
    """Prompt-tuning queries, disjoint from the eval sample."""
    taken = {q.qid for q in stratified()}
    by_type = defaultdict(list)
    for q in multihop_queries():
        if q.qid not in taken:
            by_type[q.qtype].append(q)
    rng = random.Random(seed)
    out = []
    for t in sorted(by_type):
        out += rng.sample(by_type[t], per_type)
    return sorted(out, key=lambda q: q.qid)
