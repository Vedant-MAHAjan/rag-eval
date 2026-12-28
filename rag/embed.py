"""Ollama embeddings with the call cache in front."""
from __future__ import annotations

import httpx
import numpy as np

from . import config
from .cache import Cache, CacheMiss, key

# nomic-embed-text is trained with task prefixes; omitting them costs recall.
PREFIX = {"document": "search_document: ", "query": "search_query: "}


class Embedder:
    def __init__(self, model: str = config.EMBED_MODEL,
                 cache: Cache | None = None, timeout: float = 120.0,
                 offline: bool = config.OFFLINE):
        self.model = model
        self.cache = cache or Cache()
        self.offline = offline
        self._http = httpx.Client(base_url=config.OLLAMA_URL, timeout=timeout)

    def _prefixed(self, texts, kind):
        p = PREFIX[kind] if self.model.startswith("nomic") else ""
        return [p + t for t in texts]

    def embed(self, texts: list[str], kind: str = "document",
              batch: int = 64) -> np.ndarray:
        inputs = self._prefixed(texts, kind)
        keys = [key("embed", self.model, t) for t in inputs]
        hit = self.cache.get_many(keys)
        missing = [i for i, k in enumerate(keys) if k not in hit]
        if missing and self.offline:
            raise CacheMiss(f"{len(missing)} embeddings not cached")
        for i in range(0, len(missing), batch):
            idx = missing[i:i + batch]
            r = self._http.post("/api/embed", json={
                "model": self.model, "input": [inputs[j] for j in idx]})
            r.raise_for_status()
            vecs = r.json()["embeddings"]
            new = {keys[j]: Cache.pack_vec(v) for j, v in zip(idx, vecs)}
            self.cache.put_many(new)
            hit.update(new)
        out = np.stack([Cache.unpack_vec(hit[k]) for k in keys])
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-12)

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed([text], kind="query")[0]
