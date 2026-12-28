"""Cross-encoder reranking with cached scores."""
from __future__ import annotations

from . import config
from .cache import Cache, CacheMiss, key

MODELS = {
    "minilm": "cross-encoder/ms-marco-MiniLM-L-6-v2",
    "bge": "BAAI/bge-reranker-v2-m3",
}


class Reranker:
    def __init__(self, name: str = "minilm", cache: Cache | None = None,
                 offline: bool = config.OFFLINE, batch: int = 32):
        self.model_id = MODELS.get(name, name)
        self.cache = cache or Cache()
        self.offline = offline
        self.batch = batch
        self._model = None

    def _load(self):
        if self._model is None:
            import torch
            from sentence_transformers import CrossEncoder
            dev = "mps" if torch.backends.mps.is_available() else "cpu"
            self._model = CrossEncoder(self.model_id, device=dev,
                                       max_length=512)
        return self._model

    def scores(self, query: str, texts: list[str]) -> list[float]:
        keys = [key("rerank", self.model_id, [query, t]) for t in texts]
        hit = self.cache.get_many(keys)
        missing = [i for i, k in enumerate(keys) if k not in hit]
        if missing:
            if self.offline:
                raise CacheMiss(f"{len(missing)} rerank scores not cached")
            pairs = [(query, texts[i]) for i in missing]
            out = self._load().predict(pairs, batch_size=self.batch)
            new = {keys[i]: Cache.pack_json(float(s))
                   for i, s in zip(missing, out)}
            self.cache.put_many(new)
            hit.update(new)
        return [Cache.unpack_json(hit[k]) for k in keys]
