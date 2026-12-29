"""Load a corpus, chunk it with one strategy, embed, and write to Postgres.

    python -m rag.ingest --corpus multihop --strategy fixed
    python -m rag.ingest --corpus multihop --strategy fixed --no-prefix
"""
from __future__ import annotations

import argparse
import time

from . import chunking, db
from .datasets import CORPORA
from .embed import Embedder, model_for


def collection_name(corpus: str, strategy: str, prefix: bool,
                    variant: str = "") -> str:
    return (f"{corpus}/{strategy}" + ("" if prefix else "+noprefix")
            + variant)


def upsert_docs(conn, corpus: str, docs) -> dict[str, int]:
    with conn.cursor() as cur:
        for d in docs:
            cur.execute(
                """INSERT INTO documents (corpus, ext_id, title, source, url,
                       published_at, body)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (corpus, ext_id) DO UPDATE SET body = EXCLUDED.body
                   RETURNING id""",
                (corpus, d.ext_id, d.title, d.source, d.url, d.published_at,
                 d.body))
        cur.execute("SELECT ext_id, id FROM documents WHERE corpus = %s",
                    (corpus,))
        return dict(cur.fetchall())


def build_rows(docs, doc_ids, strategy: str, prefix: bool):
    rows = []
    for d in docs:
        for c in chunking.chunk(d.body, strategy):
            text = c.text(d.body)
            rows.append({
                "doc_id": doc_ids[d.ext_id], "ord": c.ord,
                "start": c.start, "end": c.end,
                "ctx_start": c.ctx_start, "ctx_end": c.ctx_end,
                "heading": c.heading, "text": text,
                "index_text": chunking.index_text(text, d.title, d.source,
                                                  c.heading, prefix),
                "n_tokens": chunking.approx_tokens(c.context(d.body)),
            })
    return rows


def ingest(corpus: str, strategy: str, prefix: bool = True,
           embedder: Embedder | None = None, batch: int = 256,
           variant: str = "") -> dict:
    load_docs, _ = CORPORA[corpus]
    docs = load_docs()
    coll = collection_name(corpus, strategy, prefix, variant)
    embedder = embedder or Embedder(model_for(coll))
    t0 = time.time()
    with db.connect() as conn:
        doc_ids = upsert_docs(conn, corpus, docs)
        rows = build_rows(docs, doc_ids, strategy, prefix)
        conn.execute("DELETE FROM chunks WHERE collection = %s", (coll,))
        t_embed = time.time()
        with conn.cursor() as cur:
            for i in range(0, len(rows), batch):
                part = rows[i:i + batch]
                vecs = embedder.embed([r["index_text"] for r in part])
                cur.executemany(
                    """INSERT INTO chunks (doc_id, collection, strategy, ord,
                           start_char, end_char, ctx_start, ctx_end, heading,
                           text, index_text, n_tokens, embedding)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    [(r["doc_id"], coll, strategy, r["ord"], r["start"],
                      r["end"], r["ctx_start"], r["ctx_end"], r["heading"],
                      r["text"], r["index_text"], r["n_tokens"], v)
                     for r, v in zip(part, vecs)])
                print(f"\r{coll}: {i + len(part)}/{len(rows)}", end="",
                      flush=True)
        t_embed = time.time() - t_embed
        idx = db.index_name(coll)
        conn.execute(f"DROP INDEX IF EXISTS {idx}")
        # Default ef_construction=64 lost up to 3% of exact top-10 at 52k rows.
        conn.execute("SET maintenance_work_mem = '512MB'")
        conn.execute("SET max_parallel_maintenance_workers = 0")
        conn.execute(
            f"CREATE INDEX {idx} ON chunks USING hnsw "
            f"(embedding vector_cosine_ops) "
            f"WITH (m = 16, ef_construction = 200) "
            f"WHERE collection = '{coll}'")
    stats = {"collection": coll, "docs": len(docs), "chunks": len(rows),
             "embed_s": round(t_embed, 1),
             "total_s": round(time.time() - t0, 1)}
    print("\n", stats)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="multihop", choices=CORPORA)
    ap.add_argument("--strategy", default="fixed",
                    choices=chunking.STRATEGIES)
    ap.add_argument("--no-prefix", action="store_true")
    ap.add_argument("--variant", default="", choices=["", "+embgemma"],
                    help="collection suffix selecting another embedder")
    a = ap.parse_args()
    ingest(a.corpus, a.strategy, prefix=not a.no_prefix, variant=a.variant)


if __name__ == "__main__":
    main()
