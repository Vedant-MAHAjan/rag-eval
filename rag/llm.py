"""Ollama chat with the call cache in front; streaming and non-streaming."""
from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator

import httpx

from . import config
from .cache import Cache, CacheMiss, key

DEFAULT_OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192}


class LLM:
    def __init__(self, model: str = config.GEN_MODEL,
                 cache: Cache | None = None, offline: bool = config.OFFLINE,
                 timeout: float = 300.0, options: dict | None = None):
        self.model = model
        self.cache = cache or Cache()
        self.offline = offline
        self.timeout = timeout
        self.options = {**DEFAULT_OPTIONS, **(options or {})}

    def _payload(self, messages, fmt=None):
        p = {"model": self.model, "messages": messages,
             "options": self.options}
        if fmt:
            p["format"] = fmt
        return p

    def available(self) -> bool:
        """Is the model loaded or loadable? Uncached."""
        try:
            r = httpx.post(f"{config.OLLAMA_URL}/api/show",
                           json={"model": self.model}, timeout=5)
            return r.status_code == 200
        except httpx.HTTPError:
            return False

    def chat(self, messages: list[dict], fmt=None) -> dict:
        """Returns {text, prompt_tokens, output_tokens, seconds, cached}."""
        payload = self._payload(messages, fmt)
        k = key("chat", self.model, payload)
        hit = self.cache.get(k)
        if hit is not None:
            return {**Cache.unpack_json(hit), "cached": True}
        if self.offline:
            raise CacheMiss("chat call not cached")
        t0 = time.perf_counter()
        r = httpx.post(f"{config.OLLAMA_URL}/api/chat",
                       json={**payload, "stream": False},
                       timeout=self.timeout)
        r.raise_for_status()
        d = r.json()
        out = {"text": d["message"]["content"],
               "prompt_tokens": d.get("prompt_eval_count"),
               "output_tokens": d.get("eval_count"),
               "seconds": round(time.perf_counter() - t0, 3)}
        self.cache.put_many({k: Cache.pack_json(out)})
        return {**out, "cached": False}

    async def astream(self, messages: list[dict]) -> AsyncIterator[str]:
        """Token stream. A cached call replays its stored text in one piece."""
        payload = self._payload(messages)
        k = key("chat", self.model, payload)
        hit = self.cache.get(k)
        if hit is not None:
            yield Cache.unpack_json(hit)["text"]
            return
        if self.offline:
            raise CacheMiss("chat call not cached")
        t0 = time.perf_counter()
        parts: list[str] = []
        final: dict = {}
        async with httpx.AsyncClient(timeout=self.timeout) as client, \
                client.stream("POST", f"{config.OLLAMA_URL}/api/chat",
                              json={**payload, "stream": True}) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if not line:
                    continue
                d = json.loads(line)
                tok = d.get("message", {}).get("content", "")
                if tok:
                    parts.append(tok)
                    yield tok
                if d.get("done"):
                    final = d
        out = {"text": "".join(parts),
               "prompt_tokens": final.get("prompt_eval_count"),
               "output_tokens": final.get("eval_count"),
               "seconds": round(time.perf_counter() - t0, 3)}
        self.cache.put_many({k: Cache.pack_json(out)})
