"""One-shot: fetch MultiHop-RAG and ingest the app's collection if empty."""
import sys

from data.fetch import main as fetch
from rag import db
from rag.ingest import ingest
from serve import settings as S


def main() -> int:
    with db.connect() as conn:
        n = conn.execute("SELECT count(*) FROM chunks WHERE collection = %s",
                         (S.COLLECTION,)).fetchone()[0]
    if n:
        print(f"{S.COLLECTION}: {n} chunks already loaded")
    else:
        if fetch():
            return 1
        corpus, strategy = S.COLLECTION.split("/")
        ingest(corpus, strategy.split("+")[0],
               prefix="+noprefix" not in strategy)
    if S.RERANK != "none":
        # Download the cross-encoder once into the shared cache volume.
        from rag.rerank import Reranker
        Reranker(S.RERANK, offline=False)._load()
        print(f"reranker {S.RERANK} ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
