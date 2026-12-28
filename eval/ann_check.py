"""How much does HNSW lose vs exact search? Top-10 overlap on a sample.

    python -m eval.ann_check --collection multihop/fixed --n 300
"""
import argparse

import numpy as np

from eval.retrieval import load_queries
from rag import db
from rag.embed import Embedder
from rag.retrieve import vector


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", default="multihop/fixed")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--ef", type=int, nargs="+", default=[40, 100, 200])
    a = ap.parse_args()
    conn = db.connect(autocommit=True)
    rows = conn.execute("SELECT id, embedding FROM chunks "
                        "WHERE collection = %s ORDER BY id",
                        (a.collection,)).fetchall()
    ids = np.array([r[0] for r in rows])
    mat = np.stack([r[1].to_numpy().astype(np.float32) for r in rows])
    mat /= np.linalg.norm(mat, axis=1, keepdims=True)
    qs = load_queries(a.collection.split("/")[0])
    rng = np.random.default_rng(0)
    sample = [qs[i] for i in rng.choice(len(qs), a.n, replace=False)]
    emb = Embedder()
    for ef in a.ef:
        overlap = []
        for q in sample:
            v = emb.embed_query(q.text)
            exact = set(ids[np.argsort(-(mat @ v))[:10]])
            ann = {r[0] for r in vector(conn, a.collection, v, 10, ef)}
            overlap.append(len(exact & ann) / 10)
        print(f"{a.collection} ef_search={ef}: top-10 overlap "
              f"{np.mean(overlap):.4f} (min {np.min(overlap):.1f})")


if __name__ == "__main__":
    main()
