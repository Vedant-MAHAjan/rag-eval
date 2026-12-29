"""Retrieval pipeline: method x optional reranker x per-document cap."""
from __future__ import annotations

from dataclasses import dataclass

from . import db
from .embed import Embedder, model_for
from .rerank import Reranker
from .retrieve import Collection, Passage, pg_fts, rrf, vector

METHODS = ("bm25", "pgfts", "vector", "hybrid")


@dataclass
class RetrievalConfig:
    collection: str = "multihop/fixed"
    method: str = "hybrid"
    depth: int = 50  # candidates per retriever before fusion / rerank
    rerank: str | None = None
    rerank_depth: int = 50
    per_doc_cap: int | None = None
    rrf_k: int = 60
    lex_weight: float = 1.0  # RRF weight of BM25 vs 1.0 for vector

    @property
    def name(self) -> str:
        s = f"{self.collection.replace('/', '-')}.{self.method}"
        if self.rerank:
            s += f"+rr-{self.rerank}"
            if self.rerank_depth != 50:
                s += f"@{self.rerank_depth}"
        if self.lex_weight != 1.0:
            s += f"+w{self.lex_weight:g}"
        if self.per_doc_cap:
            s += f"+cap{self.per_doc_cap}"
        return s


class Retriever:
    def __init__(self, cfg: RetrievalConfig, embedder: Embedder | None = None,
                 reranker: Reranker | None = None, conn=None,
                 collection: Collection | None = None):
        self.cfg = cfg
        self.conn = conn or db.connect(autocommit=True)
        self.coll = collection or Collection(cfg.collection, self.conn)
        needs_vec = cfg.method in ("vector", "hybrid")
        self.embedder = embedder or (Embedder(model_for(cfg.collection))
                                     if needs_vec else None)
        self.reranker = reranker or (Reranker(cfg.rerank)
                                     if cfg.rerank else None)

    def _vector_ids(self, query: str) -> list[int]:
        q = self.embedder.embed_query(query)
        return [r[0] for r in vector(self.conn, self.cfg.collection, q,
                                     self.cfg.depth)]

    def candidates(self, query: str, method: str | None = None
                   ) -> list[Passage]:
        method = method or self.cfg.method
        c = self.cfg
        if method == "bm25":
            return self.coll.bm25(query, c.depth)
        if method == "pgfts":
            return [self.coll.passage(i, s)
                    for i, s in pg_fts(self.conn, c.collection, query,
                                       c.depth)]
        if method == "vector":
            q = self.embedder.embed_query(query)
            return [self.coll.passage(i, s)
                    for i, s in vector(self.conn, c.collection, q, c.depth)]
        if method == "hybrid":
            lex = [p.chunk_id for p in self.coll.bm25(query, c.depth)]
            fused = rrf([lex, self._vector_ids(query)], c.rrf_k,
                        [c.lex_weight, 1.0])
            return [self.coll.passage(i, s) for i, s in fused]
        raise ValueError(method)

    def search(self, query: str, k: int = 10,
               method: str | None = None) -> list[Passage]:
        cands = self.candidates(query, method)
        if self.reranker:
            head = cands[:self.cfg.rerank_depth]
            scores = self.reranker.scores(query, [_rr_text(p) for p in head])
            for p, s in zip(head, scores):
                p.score = s
            cands = sorted(head, key=lambda p: (-p.score, p.chunk_id))
        if self.cfg.per_doc_cap:
            cands = cap_per_doc(cands, self.cfg.per_doc_cap)
        return cands[:k]


def _rr_text(p: Passage) -> str:
    return f"{p.title} ({p.source})\n{p.text}" if p.source else p.text


def cap_per_doc(passages: list[Passage], cap: int) -> list[Passage]:
    """Keep rank order but at most `cap` passages per document; overflow
    goes to the back so recall@large-k is unchanged."""
    seen: dict[str, int] = {}
    head, tail = [], []
    for p in passages:
        n = seen.get(p.doc, 0)
        (head if n < cap else tail).append(p)
        seen[p.doc] = n + 1
    return head + tail
