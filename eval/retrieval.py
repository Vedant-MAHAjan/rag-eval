"""Retrieval eval: run configs, store ranked lists, score with CIs.

    python -m eval.retrieval run --collection multihop/fixed --method hybrid
    python -m eval.retrieval report --ref multihop-fixed.bm25 [names...]
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import os
import time
from collections import defaultdict

from rag import metrics, stats
from rag.datasets import CORPORA
from rag.pipeline import METHODS, RetrievalConfig, Retriever

RUN_DIR = os.environ.get("RAG_RETRIEVAL_RUNS", "runs/retrieval")
DEPTH = 50


def load_queries(corpus: str):
    load_docs, load_q = CORPORA[corpus]
    qs = load_q(load_docs()) if corpus == "multihop" else load_q()
    return [q for q in qs if q.evidence]


def subsample(qs, n: int, seed: int = 0):
    """Seeded random subset, kept in qid order (for slow configs)."""
    import random
    pick = set(random.Random(seed).sample(range(len(qs)), n))
    return [q for i, q in enumerate(qs) if i in pick]


def run(cfg: RetrievalConfig, limit: int | None = None,
        sample: int | None = None) -> str:
    corpus = cfg.collection.split("/")[0]
    qs = load_queries(corpus)
    qs = subsample(qs, sample) if sample else qs[:limit]
    r = Retriever(cfg)
    os.makedirs(RUN_DIR, exist_ok=True)
    name = cfg.name + (f".s{sample}" if sample else "")
    path = os.path.join(RUN_DIR, f"{name}.jsonl.gz")
    with gzip.open(path, "wt") as f:
        for i, q in enumerate(qs):
            t0 = time.perf_counter()
            hits = r.search(q.text, k=DEPTH)
            ms = (time.perf_counter() - t0) * 1000
            f.write(json.dumps({
                "qid": q.qid, "qtype": q.qtype, "ms": round(ms, 2),
                "hits": [[p.chunk_id, p.doc, p.ctx_start, p.ctx_end,
                          p.n_tokens] for p in hits]}) + "\n")
            if i % 100 == 0:
                print(f"\r{name}: {i}/{len(qs)}", end="", flush=True)
    print(f"\r{name}: {len(qs)}/{len(qs)} -> {path}")
    return path


def load_run(name: str) -> dict:
    with gzip.open(os.path.join(RUN_DIR, f"{name}.jsonl.gz"), "rt") as f:
        return {r["qid"]: r for r in map(json.loads, f)}


def score_run(name: str, queries) -> dict[str, dict]:
    rows = load_run(name)
    out = {}
    for q in queries:
        if q.qid not in rows:
            continue
        hits = [(h[1], h[2], h[3], h[4]) for h in rows[q.qid]["hits"]]
        if q.qtype == "scifact":
            s = metrics.doc_ndcg(hits, {e.ext_id for e in q.evidence})
        else:
            s = metrics.score_query(hits, [(e.ext_id, e.span)
                                           for e in q.evidence])
        s["ms"] = rows[q.qid]["ms"]
        out[q.qid] = s
    return out


HEADLINE = ("recall@10", "all@10", "mrr@10", "ndcg@10", "recall@2048tok")
SCIFACT = ("ndcg@10", "recall@10", "mrr@10")


def report(names: list[str], ref: str, out_md: str | None = None) -> str:
    corpus = "scifact" if names[0].startswith("scifact") else "multihop"
    qs = load_queries(corpus)
    cols = SCIFACT if corpus == "scifact" else HEADLINE
    scored = {n: score_run(n, qs) for n in names}
    qids = sorted(set.intersection(*(set(s) for s in scored.values())))
    mc_note = ", McNemar on `all@10`" if "all@10" in cols else ""
    note = (f"Queries: {len(qids)} ({corpus}). Mean with 95% bootstrap CI; "
            f"delta vs `{ref}` is a paired bootstrap on the first metric "
            f"column{mc_note}.")
    lines = [note, ""]
    head = "| config | " + " | ".join(cols) + " | ms p50 | Δ vs ref |"
    lines += [head, "|" + "---|" * (len(cols) + 3)]
    summary = {}
    for n in names:
        s = scored[n]
        cells, summary[n] = [], {}
        for c in cols:
            m, lo, hi = stats.bootstrap_ci([s[q][c] for q in qids])
            summary[n][c] = (m, lo, hi)
            cells.append(f"{m:.3f} [{lo:.3f}, {hi:.3f}]")
        ms = sorted(s[q]["ms"] for q in qids)[len(qids) // 2]
        delta = "—"
        if n != ref:
            pb = stats.paired_bootstrap([scored[ref][q][cols[0]] for q in qids],
                                        [s[q][cols[0]] for q in qids])
            delta = f"{pb['diff']:+.3f} [{pb['lo']:+.3f}, {pb['hi']:+.3f}]" \
                    f" p={_p(pb['p'])}"
            if "all@10" in cols:
                mc = stats.mcnemar([scored[ref][q]["all@10"] for q in qids],
                                   [s[q]["all@10"] for q in qids])
                delta += f"; all@10 {mc['only_a']}↔{mc['only_b']}" \
                         f" p={_p(mc['p'])}"
            summary[n]["delta"] = pb
        lines.append(f"| `{n}` | " + " | ".join(cells) +
                     f" | {ms:.0f} | {delta} |")
    if corpus == "multihop":
        lines += ["", "recall@10 by query type:", ""]
        types = sorted({q.qtype for q in qs})
        lines += ["| config | " + " | ".join(types) + " |",
                  "|" + "---|" * (len(types) + 1)]
        by_type = defaultdict(list)
        common = set(qids)
        for q in qs:
            if q.qid in common:
                by_type[q.qtype].append(q.qid)
        for n in names:
            cells = []
            for t in types:
                v = [scored[n][q]["recall@10"] for q in by_type[t]]
                cells.append(f"{sum(v) / len(v):.3f}")
            lines.append(f"| `{n}` | " + " | ".join(cells) + " |")
    text = "\n".join(lines) + "\n"
    if out_md:
        os.makedirs(os.path.dirname(out_md), exist_ok=True)
        with open(out_md, "w") as f:
            f.write(text)
        with open(out_md.replace(".md", ".json"), "w") as f:
            json.dump(summary, f, indent=1)
    return text


def _p(p: float) -> str:
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--collection", default="multihop/fixed")
    r.add_argument("--method", default="hybrid", choices=METHODS)
    r.add_argument("--rerank")
    r.add_argument("--cap", type=int)
    r.add_argument("--lex-weight", type=float, default=1.0)
    r.add_argument("--rerank-depth", type=int, default=50)
    r.add_argument("--meta", choices=["outlet", "outlet+date"])
    r.add_argument("--split", choices=["outlet", "llm"])
    r.add_argument("--limit", type=int)
    r.add_argument("--sample", type=int,
                   help="seeded random subset of this many queries")
    p = sub.add_parser("report")
    p.add_argument("names", nargs="*")
    p.add_argument("--ref", required=True)
    p.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "run":
        run(RetrievalConfig(a.collection, a.method, rerank=a.rerank,
                            per_doc_cap=a.cap, lex_weight=a.lex_weight,
                            rerank_depth=a.rerank_depth, meta=a.meta,
                            split=a.split),
            a.limit, a.sample)
    else:
        names = a.names or sorted(
            os.path.basename(p)[:-9]
            for p in glob.glob(os.path.join(RUN_DIR, "*.jsonl.gz")))
        if a.ref not in names:
            names.insert(0, a.ref)
        print(report(names, a.ref, a.out))


if __name__ == "__main__":
    main()
