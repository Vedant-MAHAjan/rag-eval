"""Generation eval on the fixed stratified sample.

    python -m eval.generation run --method bm25 --k 8
    python -m eval.generation run --closed-book
    python -m eval.generation report NAME [NAME...] --ref NAME
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import time

import numpy as np

from eval.sample import dev_slice, stratified
from rag import answers, generate, stats
from rag.cache import CacheMiss
from rag.labels import covers
from rag.llm import LLM
from rag.pipeline import RetrievalConfig, Retriever

RUN_DIR = os.environ.get("RAG_GENERATION_RUNS", "runs/generation")


def run_name(cfg: RetrievalConfig | None, k: int, model: str) -> str:
    m = model.replace(":", "-")
    if cfg is None:
        return f"closedbook.{m}"
    return f"{cfg.name}.k{k}.{m}"


def run(cfg: RetrievalConfig | None, k: int, llm: LLM,
        limit: int | None = None, dev: bool = False,
        tag: str = "") -> str:
    qs = (dev_slice() if dev else stratified())[:limit]
    retriever = Retriever(cfg) if cfg else None
    os.makedirs(RUN_DIR, exist_ok=True)
    name = run_name(cfg, k, llm.model) + tag + (".dev" if dev else "")
    path = os.path.join(RUN_DIR, f"{name}.jsonl.gz")
    with gzip.open(path, "wt") as f:
        for i, q in enumerate(qs):
            t0 = time.perf_counter()
            try:
                ps = retriever.search(q.text, k=k) if retriever else []
                r_ms = (time.perf_counter() - t0) * 1000
                msgs = (generate.messages(q.text, ps) if retriever
                        else generate.closed_book_messages(q.text))
                out = llm.chat(msgs)
            except CacheMiss:
                # Offline replay only: a changed input has no cached call.
                f.write(json.dumps({"qid": q.qid, "cache_miss": True,
                                    "text": None}) + "\n")
                continue
            f.write(json.dumps({
                "qid": q.qid, "qtype": q.qtype, "gold": q.answer,
                "retrieval_ms": round(r_ms, 2), **out,
                "passages": [[p.chunk_id, p.doc, p.ctx_start, p.ctx_end,
                              p.n_tokens] for p in ps]}) + "\n")
            print(f"\r{os.path.basename(path)}: {i + 1}/{len(qs)}",
                  end="", flush=True)
    print()
    return path


def load(name: str) -> list[dict]:
    with gzip.open(os.path.join(RUN_DIR, f"{name}.jsonl.gz"), "rt") as f:
        return [json.loads(line) for line in f]


def score_row(row: dict, evidence) -> dict:
    k = len(row["passages"])
    p = generate.parse(row["text"], k)
    null = row["qtype"] == "null_query"
    s = {"qid": row["qid"], "qtype": row["qtype"], "null": null,
         "abstained": p.abstained, "answer": p.answer,
         "prompt_tokens": row["prompt_tokens"] or 0,
         "output_tokens": row["output_tokens"] or 0,
         "seconds": row["seconds"] + row["retrieval_ms"] / 1000,
         "bad_cites": p.bad_cites, "n_cited": len(p.cited)}
    if null:
        s["correct"] = float(p.abstained)
        return s
    s["correct"] = float(not p.abstained
                         and answers.correct(p.answer, row["gold"]))
    psg = row["passages"]
    if not psg:  # closed-book: no citations to score
        return s
    facts = list(dict.fromkeys((e.ext_id, e.span) for e in evidence))

    def cov(j):
        d, a, b = psg[j][1], psg[j][2], psg[j][3]
        return {i for i, (fd, sp) in enumerate(facts)
                if fd == d and covers((a, b), sp)}
    in_ctx = set().union(*(cov(j) for j in range(k))) if k else set()
    cited = set().union(*(cov(n - 1) for n in p.cited)) if p.cited else set()
    s["ctx_fact_recall"] = len(in_ctx) / len(facts)
    s["cite_fact_recall"] = len(cited) / len(facts)
    s["cite_evidence_precision"] = (
        sum(bool(cov(n - 1)) for n in p.cited) / len(p.cited)
        if p.cited else None)
    return s


def score(name: str) -> list[dict]:
    ev = {q.qid: q.evidence for q in stratified() + dev_slice()}
    return [score_row(r, ev[r["qid"]]) for r in load(name)]


def summarize(rows: list[dict]) -> dict:
    ans = [r for r in rows if not r["null"]]
    nul = [r for r in rows if r["null"]]

    def ci(v):
        m, lo, hi = stats.bootstrap_ci(v)
        return {"mean": m, "lo": lo, "hi": hi, "n": len(v)}
    secs = np.array([r["seconds"] for r in rows])
    out = {
        "correct_answerable": ci([r["correct"] for r in ans]),
        "abstain_on_null": ci([r["abstained"] for r in nul]) if nul else None,
        "false_abstain": ci([r["abstained"] for r in ans]),
        "p50_s": float(np.percentile(secs, 50)),
        "p95_s": float(np.percentile(secs, 95)),
        "prompt_tokens_mean": float(np.mean([r["prompt_tokens"]
                                             for r in rows])),
        "output_tokens_mean": float(np.mean([r["output_tokens"]
                                             for r in rows])),
    }
    if any("cite_fact_recall" in r for r in ans):
        prec = [r["cite_evidence_precision"] for r in ans
                if r["cite_evidence_precision"] is not None]
        out["cite_evidence_precision"] = ci(prec) if prec else None
        out["cite_fact_recall"] = ci([r["cite_fact_recall"] for r in ans])
        out["ctx_fact_recall"] = ci([r["ctx_fact_recall"] for r in ans])
        out["no_citation_rate"] = float(np.mean(
            [r["n_cited"] == 0 and not r["abstained"] for r in ans]))
    by_type = {}
    for t in sorted({r["qtype"] for r in rows}):
        v = [r["correct"] for r in rows if r["qtype"] == t]
        by_type[t] = sum(v) / len(v)
    out["by_type"] = by_type
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--collection", default="multihop/fixed")
    r.add_argument("--method", default="bm25")
    r.add_argument("--rerank")
    r.add_argument("--cap", type=int)
    r.add_argument("--meta", choices=["outlet", "outlet+date"])
    r.add_argument("--split", choices=["outlet", "llm"])
    r.add_argument("--k", type=int, default=8)
    r.add_argument("--model", default=None)
    r.add_argument("--closed-book", action="store_true")
    r.add_argument("--limit", type=int)
    r.add_argument("--dev", action="store_true")
    r.add_argument("--tag", default="")
    p = sub.add_parser("report")
    p.add_argument("names", nargs="+")
    a = ap.parse_args()
    if a.cmd == "run":
        llm = LLM(a.model) if a.model else LLM()
        cfg = None if a.closed_book else RetrievalConfig(
            a.collection, a.method, rerank=a.rerank, per_doc_cap=a.cap,
            meta=a.meta, split=a.split)
        run(cfg, a.k, llm, a.limit, a.dev, a.tag)
    else:
        for n in a.names:
            print(n, json.dumps(summarize(score(n)), indent=1))


if __name__ == "__main__":
    main()
