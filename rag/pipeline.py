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
    meta: str | None = None  # "outlet" | "outlet+date" (Phase 7)
    split: str | None = None  # "outlet" | "llm" (Phase 7)

    @property
    def name(self) -> str:
        s = f"{self.collection.replace('/', '-')}.{self.method}"
        if self.rerank:
            s += f"+rr-{self.rerank}"
            if self.rerank_depth != 50:
                s += f"@{self.rerank_depth}"
        if self.lex_weight != 1.0:
            s += f"+w{self.lex_weight:g}"
        if self.meta:
            s += f"+meta-{self.meta}"
        if self.split:
            s += f"+split-{self.split}"
        if self.per_doc_cap:
            s += f"+cap{self.per_doc_cap}"
        return s


class Retriever:
    def __init__(self, cfg: RetrievalConfig, embedder: Embedder | None = None,
                 reranker: Reranker | None = None, conn=None,
                 collection: Collection | None = None):
        self.cfg = cfg
        self._conn = conn
        self.coll = collection or Collection(cfg.collection, self.conn)
        needs_vec = cfg.method in ("vector", "hybrid")
        self.embedder = embedder or (Embedder(model_for(cfg.collection))
                                     if needs_vec else None)
        self.reranker = reranker or (Reranker(cfg.rerank)
                                     if cfg.rerank else None)
        self.parser = None
        if cfg.meta or cfg.split:
            from .query_meta import MetaParser
            self.parser = MetaParser(sorted(set(self.coll.sources) - {""}))
        self.splitter = None
        if cfg.split == "llm":
            from .split import Splitter
            self.splitter = Splitter()

    @property
    def conn(self):
        # Lazy: the BM25 path never touches the database.
        if self._conn is None:
            self._conn = db.connect(autocommit=True)
        return self._conn

    def candidates(self, query: str, method: str | None = None,
                   sources=None, dates=None) -> list[Passage]:
        method = method or self.cfg.method
        c = self.cfg
        if method == "pgfts":
            return [self.coll.passage(i, s)
                    for i, s in pg_fts(self.conn, c.collection, query,
                                       c.depth)]
        mask = self.coll.mask(sources) if sources else None
        lex: list[Passage] = []
        if method in ("bm25", "hybrid"):
            lex = self.coll.bm25(query, c.depth, mask)
            if dates and c.meta == "outlet+date":
                near = self.coll.bm25(query, c.depth,
                                      self.coll.mask(sources, dates))
                fused = rrf([[p.chunk_id for p in lex],
                             [p.chunk_id for p in near]], c.rrf_k)
                lex = [self.coll.passage(i, s) for i, s in fused][:c.depth]
            if mask is not None and len(lex) < c.depth:
                # Too few rows from the named outlets: top up unfiltered.
                seen = {p.chunk_id for p in lex}
                lex += [p for p in self.coll.bm25(query, c.depth)
                        if p.chunk_id not in seen][:c.depth - len(lex)]
        if method == "bm25":
            return lex
        q = self.embedder.embed_query(query)
        vec = vector(self.conn, c.collection, q, c.depth, sources=sources)
        if method == "vector":
            return [self.coll.passage(i, s) for i, s in vec]
        if method == "hybrid":
            fused = rrf([[p.chunk_id for p in lex], [r[0] for r in vec]],
                        c.rrf_k, [c.lex_weight, 1.0])
            return [self.coll.passage(i, s) for i, s in fused]
        raise ValueError(method)

    def _rerank(self, query: str, cands: list[Passage],
                depth: int) -> list[Passage]:
        head = cands[:depth]
        scores = self.reranker.scores(query, [_rr_text(p) for p in head])
        for p, s in zip(head, scores):
            p.score = s
        return sorted(head, key=lambda p: (-p.score, p.chunk_id))

    def _subqueries(self, query: str) -> list[tuple[str, set | None]]:
        """(search text, outlet filter) per split; one entry when unsplit."""
        meta = self.parser.parse(query) if self.parser else None
        if self.cfg.split == "outlet" and meta and len(meta.groups) > 1:
            return [(query, g) for g in meta.groups]
        if self.cfg.split == "llm":
            subs = self.splitter.split(query)
            if len(subs) > 1:
                out = []
                for sq in subs:
                    m = self.parser.parse(sq)
                    out.append((sq, set(m.outlets) or None))
                return out
        if self.cfg.meta and meta and meta.outlets:
            return [(query, set(meta.outlets))]
        return [(query, None)]

    def search(self, query: str, k: int = 10,
               method: str | None = None) -> list[Passage]:
        if not (self.cfg.meta or self.cfg.split):
            cands = self.candidates(query, method)
            if self.reranker:
                cands = self._rerank(query, cands, self.cfg.rerank_depth)
        else:
            dates = (self.parser.parse(query).dates
                     if self.cfg.meta == "outlet+date" else None)
            subs = self._subqueries(query)
            # Same rerank budget in total, shared across the sub-queries.
            budget = max(1, self.cfg.rerank_depth // len(subs))
            lists = []
            for text, srcs in subs:
                c = self.candidates(text, method, srcs, dates)
                if self.reranker:
                    c = self._rerank(text, c, budget)
                lists.append(c)
            cands = round_robin(lists)
        if self.cfg.per_doc_cap:
            cands = cap_per_doc(cands, self.cfg.per_doc_cap)
        return cands[:k]


def round_robin(lists: list[list[Passage]]) -> list[Passage]:
    """Interleave ranked lists, first occurrence of each chunk wins."""
    if len(lists) == 1:
        return lists[0]
    out, seen = [], set()
    for i in range(max(map(len, lists), default=0)):
        for lst in lists:
            if i < len(lst) and lst[i].chunk_id not in seen:
                seen.add(lst[i].chunk_id)
                out.append(lst[i])
    return out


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
