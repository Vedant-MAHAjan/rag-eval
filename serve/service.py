"""Retrieval + generation for the API, with timeouts and fallbacks.

Default retrieval is BM25 with the outlet/date filter and one search per
named outlet (no embedder, no reranker). With RAG_METHOD=hybrid:

Degradation ladder:
  embedder down or slow  -> that BM25 pipeline (lexical index is in memory)
  reranker slow / broken -> un-reranked candidates
  generator down         -> passages only, with an explicit error event
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from dataclasses import asdict

from rag import db, generate
from rag.embed import Embedder
from rag.llm import LLM
from rag.pipeline import RetrievalConfig, Retriever
from rag.rerank import Reranker
from rag.retrieve import Collection, Passage, rrf, vector

from . import settings as S

log = logging.getLogger("rag.serve")


class Service:
    def __init__(self, embedder: Embedder | None = None,
                 llm: LLM | None = None, reranker: Reranker | None = None,
                 collection: Collection | None = None):
        self.coll = collection or Collection(S.COLLECTION)
        self.embedder = embedder or Embedder(timeout=5.0, offline=False)
        # The evaluated keyword pipeline, used directly or as the fallback.
        meta = None if S.META == "none" else S.META
        split = None if S.SPLIT == "none" else S.SPLIT
        if split not in (None, "outlet"):
            raise ValueError("the app supports RAG_SPLIT=outlet or none")
        self.keyword = Retriever(
            RetrievalConfig(S.COLLECTION, "bm25", meta=meta, split=split),
            collection=self.coll)
        self.keyword_label = "bm25" + (f"+{meta}" if meta else "") + (
            "+split" if split else "")
        self.llm = llm or LLM(offline=False, timeout=S.TOTAL_TIMEOUT_S)
        self.reranker = reranker
        if self.reranker is None and S.RERANK != "none":
            self.reranker = Reranker(S.RERANK, offline=False)
        # One rerank at a time: a timed-out rerank keeps running in its
        # thread, so queueing more would pile up CPU work.
        self._rr_busy = threading.Lock()

    def _rerank(self, question: str, texts: list[str]) -> list[float]:
        try:
            return self.reranker.scores(question, texts)
        finally:
            self._rr_busy.release()

    def warm(self):
        if not self._rr_busy.acquire(blocking=False):
            return
        try:
            self._rerank("warm up", ["warm up"])
        except Exception as e:  # noqa: BLE001
            log.warning("reranker warm-up failed: %r", e)

    # --- retrieval ---------------------------------------------------
    def _vector_ids(self, question: str, depth: int) -> list[int]:
        q = self.embedder.embed_query(question)
        with db.connect(autocommit=True) as conn:
            return [r[0] for r in vector(conn, S.COLLECTION, q, depth)]

    async def retrieve(self, question: str, k: int | None = None,
                       method: str | None = None):
        k = k or S.TOP_K
        method = method or S.METHOD
        t0 = time.perf_counter()
        notes: list[str] = []
        depth = max(50, S.RERANK_DEPTH)
        used = self.keyword_label
        if method == "bm25":
            cands: list[Passage] = await asyncio.to_thread(
                self.keyword.search, question, depth)
        else:
            lexical = self.coll.bm25(question, depth)
        if method in ("vector", "hybrid"):
            try:
                ids = await asyncio.wait_for(
                    asyncio.to_thread(self._vector_ids, question, depth),
                    S.RETRIEVAL_TIMEOUT_S)
                if method == "vector":
                    cands = [self.coll.passage(i) for i in ids]
                else:
                    fused = rrf([[p.chunk_id for p in lexical], ids])
                    cands = [self.coll.passage(i, s) for i, s in fused]
                used = method
            except Exception as e:  # noqa: BLE001
                log.warning("vector search failed: %r", e)
                cands = await asyncio.to_thread(
                    self.keyword.search, question, depth)
                notes.append("Embedding service unavailable: answered with "
                             "keyword search only.")
        if self.reranker is not None and not self._rr_busy.acquire(
                blocking=False):
            notes.append("Reranker busy: results are not reranked.")
        elif self.reranker is not None:
            head = cands[:S.RERANK_DEPTH]
            try:
                texts = [f"{p.title} ({p.source})\n{p.text}" for p in head]
                scores = await asyncio.wait_for(
                    asyncio.to_thread(self._rerank, question, texts),
                    S.RERANK_TIMEOUT_S)
                for p, s in zip(head, scores):
                    p.score = float(s)
                cands = sorted(head, key=lambda p: (-p.score, p.chunk_id))
                used += "+rerank"
            except Exception as e:  # noqa: BLE001
                log.warning("rerank failed: %r", e)
                notes.append("Reranker unavailable: results are not "
                             "reranked.")
        info = {"method": used, "notes": notes,
                "ms": round((time.perf_counter() - t0) * 1000, 1)}
        return cands[:k], info

    # --- generation --------------------------------------------------
    async def answer_events(self, question: str, k: int | None = None):
        """Yields (event, data) pairs for the SSE stream."""
        t0 = time.perf_counter()
        passages, info = await self.retrieve(question, k)
        yield "retrieval", {**info, "passages": [_public(p, i + 1)
                                                 for i, p in
                                                 enumerate(passages)]}
        msgs = generate.messages(question, passages)
        parts: list[str] = []
        stream = self.llm.astream(msgs).__aiter__()
        first = True
        try:
            while True:
                limit = S.FIRST_TOKEN_TIMEOUT_S if first else \
                    max(1.0, S.TOTAL_TIMEOUT_S - (time.perf_counter() - t0))
                try:
                    tok = await asyncio.wait_for(stream.__anext__(), limit)
                except StopAsyncIteration:
                    break
                first = False
                parts.append(tok)
                yield "token", {"text": tok}
        except TimeoutError:
            yield "error", {"code": "timeout",
                            "message": "The answer took too long. The "
                                       "passages above are what I found."}
            return
        except Exception as e:  # noqa: BLE001
            log.warning("generation failed: %r", e)
            yield "error", {"code": "generator_unavailable",
                            "message": "The language model is unavailable. "
                                       "The passages above are what I "
                                       "found."}
            return
        p = generate.parse("".join(parts), len(passages))
        yield "done", {
            "answer": p.answer, "explanation": p.explanation,
            "abstained": p.abstained,
            "claims": [{"text": c.text,
                        "citations": [passages[n - 1].chunk_id
                                      for n in c.cites]}
                       for c in p.claims],
            "cited": [passages[n - 1].chunk_id for n in p.cited],
            "seconds": round(time.perf_counter() - t0, 2)}

    # --- passages ----------------------------------------------------
    def passage_detail(self, chunk_id: int, margin: int = 600) -> dict | None:
        with db.connect() as conn:
            row = conn.execute(
                """SELECT k.id, d.title, d.source, d.url,
                          to_char(d.published_at, 'YYYY-MM-DD'), d.body,
                          k.ctx_start, k.ctx_end
                   FROM chunks k JOIN documents d ON d.id = k.doc_id
                   WHERE k.id = %s AND k.collection = %s""",
                (chunk_id, S.COLLECTION)).fetchone()
        if row is None:
            return None
        cid, title, source, url, date, body, s, e = row
        lo, hi = max(0, s - margin), min(len(body), e + margin)
        return {"chunk_id": cid, "title": title, "source": source,
                "url": url, "published_at": date,
                "before": body[lo:s], "passage": body[s:e],
                "after": body[e:hi], "truncated_before": lo > 0,
                "truncated_after": hi < len(body)}

    async def health(self) -> dict:
        out = {"db": False, "embedder": None, "generator": False,
               "reranker": self.reranker is not None}
        try:
            with db.connect() as conn:
                conn.execute("SELECT 1")
            out["db"] = True
        except Exception as e:  # noqa: BLE001
            log.warning("db health check failed: %r", e)
        try:
            if S.METHOD != "bm25":  # None = not used by this config
                out["embedder"] = await asyncio.wait_for(
                    asyncio.to_thread(self.embedder.available), 5)
        except Exception as e:  # noqa: BLE001
            log.warning("embedder health check failed: %r", e)
        out["generator"] = await asyncio.to_thread(self.llm.available)
        return out


def _public(p: Passage, n: int) -> dict:
    d = asdict(p)
    d["n"] = n
    return d
