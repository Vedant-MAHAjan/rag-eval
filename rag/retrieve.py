"""Lexical, vector and hybrid retrieval over one chunk collection."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from psycopg import sql
from rank_bm25 import BM25Okapi

from . import db

_TOK = re.compile(r"\w+")
STOP = frozenset(["a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "did", "do", "does", "for", "from", "had", "has", "have", "he", "her", "his", "how", "i", "if", "in", "into", "is", "it", "its", "of", "on", "or", "she", "so", "than", "that", "the", "their", "them", "then", "there", "these", "they", "this", "to", "was", "were", "what", "when", "where", "which", "who", "whom", "why", "will", "with", "would", "you", "your", "about", "after", "before", "during", "between", "both", "either", "other"])


def tokenize(text: str) -> list[str]:
    return [t for t in _TOK.findall(text.lower()) if t not in STOP]


@dataclass
class Passage:
    chunk_id: int
    doc: str  # document ext_id
    title: str
    source: str | None
    published_at: str | None
    ctx_start: int
    ctx_end: int
    n_tokens: int
    text: str  # the passage the generator sees
    score: float = 0.0


class Collection:
    """In-memory view of one collection: passage metadata plus a BM25 index."""

    def __init__(self, name: str, conn=None):
        self.name = name
        own = conn is None
        conn = conn or db.connect()
        rows = conn.execute(
            """SELECT k.id, d.ext_id, d.title, d.source,
                      to_char(d.published_at, 'YYYY-MM-DD'),
                      k.ctx_start, k.ctx_end, k.n_tokens,
                      substr(d.body, k.ctx_start + 1, k.ctx_end - k.ctx_start),
                      k.index_text
               FROM chunks k JOIN documents d ON d.id = k.doc_id
               WHERE k.collection = %s ORDER BY k.id""", (name,)).fetchall()
        if own:
            conn.close()
        if not rows:
            raise ValueError(f"empty collection {name}")
        self.ids = np.array([r[0] for r in rows])
        self.meta = {r[0]: r[:9] for r in rows}
        self.sources = np.array([r[3] or "" for r in rows])
        self.dates = [r[4] for r in rows]
        self._bm25 = BM25Okapi([tokenize(r[9]) for r in rows])

    def passage(self, chunk_id: int, score: float = 0.0) -> Passage:
        return Passage(*self.meta[chunk_id], score=score)

    def mask(self, sources=None, dates=None, days: int = 2) -> np.ndarray:
        """Rows allowed by an outlet filter and/or a +-days date window."""
        from .query_meta import near
        m = np.ones(len(self.ids), dtype=bool)
        if sources:
            m &= np.isin(self.sources, list(sources))
        if dates:
            m &= np.array([near(d, dates, days) for d in self.dates])
        return m

    def bm25(self, query: str, k: int = 50,
             mask: np.ndarray | None = None) -> list[Passage]:
        scores = self._bm25.get_scores(tokenize(query))
        if mask is not None:
            scores = np.where(mask, scores, -np.inf)
        top = np.argsort(-scores, kind="stable")[:k]
        return [self.passage(int(self.ids[i]), float(scores[i]))
                for i in top if np.isfinite(scores[i])]


def pg_fts(conn, collection: str, query: str, k: int = 50) -> list[tuple]:
    """Postgres full-text (ts_rank_cd over OR-ed terms). Not true BM25."""
    terms = [t for t in tokenize(query) if len(t) > 1]
    if not terms:
        return []
    q = " | ".join(terms)
    return conn.execute(
        """SELECT id, ts_rank_cd(tsv, to_tsquery('english', %s), 1) AS s
           FROM chunks WHERE collection = %s
             AND tsv @@ to_tsquery('english', %s)
           ORDER BY s DESC, id LIMIT %s""", (q, collection, q, k)).fetchall()


def vector(conn, collection: str, qvec, k: int = 50,
           ef_search: int = 400, sources=None) -> list[tuple]:
    """pgvector HNSW search; the collection is a literal so the partial
    index's predicate matches."""
    conn.execute(f"SET hnsw.ef_search = {int(ef_search)}")
    if sources:
        # Iterative scan keeps going until k rows pass the outlet filter.
        conn.execute("SET hnsw.iterative_scan = relaxed_order")
        stmt = sql.SQL(
            """WITH c AS MATERIALIZED (
                 SELECT k.id, k.embedding <=> %s AS d FROM chunks k
                 JOIN documents doc ON doc.id = k.doc_id
                 WHERE k.collection = {} AND doc.source = ANY(%s)
                 ORDER BY k.embedding <=> %s LIMIT %s)
               SELECT id, 1 - d FROM c ORDER BY d, id"""
        ).format(sql.Literal(collection))
        rows = conn.execute(stmt, (qvec, list(sources), qvec, k)).fetchall()
        conn.execute("SET hnsw.iterative_scan = off")
        return rows
    stmt = sql.SQL(
        """SELECT id, 1 - (embedding <=> %s) AS s FROM chunks
           WHERE collection = {} ORDER BY embedding <=> %s LIMIT %s"""
    ).format(sql.Literal(collection))
    return conn.execute(stmt, (qvec, qvec, k)).fetchall()


def rrf(ranked_lists: list[list[int]], k: int = 60,
        weights: list[float] | None = None) -> list[tuple[int, float]]:
    """Reciprocal rank fusion: score(d) = sum w / (k + rank)."""
    weights = weights or [1.0] * len(ranked_lists)
    scores: dict[int, float] = {}
    for w, lst in zip(weights, ranked_lists):
        for rank, cid in enumerate(lst, start=1):
            scores[cid] = scores.get(cid, 0.0) + w / (k + rank)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))
