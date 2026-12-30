"""Rerun the numbers offline from the committed runs and model-call cache.

    python -m eval.reproduce score    # re-score committed runs -> reports/
    python -m eval.reproduce replay   # re-run retrieval + generation, no model

`replay` needs Postgres up and the datasets fetched. Every model call (the
embeddings of the fixed chunks and the queries, rerank scores, LLM answers)
is served from data/model_cache.sqlite; a missing entry is an error, so an
unnoticed prompt or retrieval change fails loudly.

The BM25 path must reproduce exactly. HNSW graphs are built with random
levels, so vector results can differ in a few queries on a fresh index;
those show up as counted mismatches, not silently.
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys

RESULTS = "results"
REPLAY = "runs/replay"
GEN_RUNS = [  # (name, args for eval.generation run)
    ("closedbook.qwen2.5-14b", ["--closed-book"]),
    ("multihop-fixed.bm25.k4.qwen2.5-14b", ["--method", "bm25", "--k", "4"]),
    ("multihop-fixed.bm25.k8.qwen2.5-14b", ["--method", "bm25", "--k", "8"]),
    ("multihop-fixed.bm25.k16.qwen2.5-14b",
     ["--method", "bm25", "--k", "16"]),
    ("multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b",
     ["--method", "hybrid", "--rerank", "bge", "--k", "8"]),
    ("multihop-fixed.bm25+meta-outlet+date+split-outlet.k8.qwen2.5-14b",
     ["--method", "bm25", "--meta", "outlet+date", "--split", "outlet",
      "--k", "8"]),
    ("multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.k8.qwen2.5-14b",
     ["--method", "hybrid", "--rerank", "bge", "--meta", "outlet",
      "--split", "llm", "--k", "8"]),
]
EXACT = {"closedbook.qwen2.5-14b", "multihop-fixed.bm25.k4.qwen2.5-14b",
         "multihop-fixed.bm25.k8.qwen2.5-14b",
         "multihop-fixed.bm25.k16.qwen2.5-14b",
         "multihop-fixed.bm25+meta-outlet+date+split-outlet.k8.qwen2.5-14b"}
PY = sys.executable


def _env(**kw):
    return {**os.environ, **kw}


def _read(path):
    with gzip.open(path, "rt") as f:
        return {r["qid"]: r for r in map(json.loads, f)}


def score() -> int:
    env = _env(RAG_RETRIEVAL_RUNS=f"{RESULTS}/retrieval",
               RAG_GENERATION_RUNS=f"{RESULTS}/generation")
    for target in ("retrieval-report", "generation-report",
                   "ablations-report", "phase7-report"):
        subprocess.run(["make", "-s", target], env=env, check=True,
                       stdout=subprocess.DEVNULL)
    diff = subprocess.run(["git", "diff", "--stat", "--", "reports"],
                          check=False, capture_output=True,
                          text=True).stdout
    if diff.strip():
        print("reports differ from the committed ones:\n" + diff)
        return 1
    print("score: every report in reports/ rebuilt identically")
    return 0


def _ensure_db():
    from rag import db
    with db.connect() as conn:
        have = conn.execute(
            "SELECT to_regclass('chunks') IS NOT NULL").fetchone()[0]
        if not have:
            with open("docker/initdb/001_schema.sql") as f:
                conn.execute(f.read())
        n = conn.execute("SELECT count(*) FROM chunks WHERE collection = "
                         "'multihop/fixed'").fetchone()[0]
    if not n:
        from rag.ingest import ingest
        ingest("multihop", "fixed")


def replay(limit: int | None = None) -> int:
    """limit: replay only the first N queries per run (the CI smoke gate)."""
    env = _env(OFFLINE="1", RAG_RETRIEVAL_RUNS=f"{REPLAY}/retrieval",
               RAG_GENERATION_RUNS=f"{REPLAY}/generation")
    os.environ.update(OFFLINE="1")
    _ensure_db()
    bad = 0
    lim = ["--limit", str(limit)] if limit else []
    subprocess.run([PY, "-m", "eval.retrieval", "run", "--method", "bm25",
                    *lim], env=env, check=True, stdout=subprocess.DEVNULL)
    old = _read(f"{RESULTS}/retrieval/multihop-fixed.bm25.jsonl.gz")
    new = _read(f"{REPLAY}/retrieval/multihop-fixed.bm25.jsonl.gz")
    same = sum(
        [h[1:4] for h in new[q]["hits"][:len(old[q]["hits"])]]
        == [h[1:4] for h in old[q]["hits"]] for q in new)
    print(f"retrieval bm25: {same}/{len(new)} ranked lists identical")
    bad += same != len(new)
    for name, args in GEN_RUNS:
        r = subprocess.run([PY, "-m", "eval.generation", "run", *args, *lim],
                           check=False, env=env, capture_output=True,
                           text=True)
        if r.returncode:
            print(f"{name}: FAILED\n{r.stderr[-600:]}")
            bad += 1
            continue
        old = _read(f"{RESULTS}/generation/{name}.jsonl.gz")
        new = _read(f"{REPLAY}/generation/{name}.jsonl.gz")
        same = sum(new[q]["text"] == old[q]["text"] for q in new)
        tag = "exact" if name in EXACT else "HNSW, tolerance"
        print(f"{name}: {same}/{len(new)} answers identical ({tag})")
        if name in EXACT:
            bad += same != len(new)
    return 1 if bad else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "score"
    if cmd == "replay":
        sys.exit(replay(int(sys.argv[2]) if len(sys.argv) > 2 else None))
    sys.exit(score())
