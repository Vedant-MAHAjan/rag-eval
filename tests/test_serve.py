"""API tests with fake retrieval and model backends (no DB, no Ollama)."""
import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from rag.retrieve import Passage
from serve import app as app_module
from serve import settings as S
from serve.ratelimit import RateLimiter
from serve.service import Service


class FakeCollection:
    def __init__(self):
        self.ps = {i: Passage(i, f"doc{i}", f"Title {i}", "The Verge",
                              "2023-10-01", 0, 10, 50, f"text {i}")
                   for i in range(1, 30)}

    def bm25(self, q, k=50):
        return [self.ps[i] for i in sorted(self.ps)[:k]]

    def passage(self, i, score=0.0):
        return self.ps[i]


class DownEmbedder:
    def embed_query(self, q):
        raise ConnectionError("ollama down")

    def available(self):
        return False


class FakeLLM:
    def __init__(self, text="Answer: Yes\nExplanation: It did [1][2].",
                 delay=0.0, fail=False):
        self.text, self.delay, self.fail = text, delay, fail

    async def astream(self, msgs):
        if self.fail:
            raise ConnectionError("down")
        for i in range(0, len(self.text), 5):
            await asyncio.sleep(self.delay)
            yield self.text[i:i + 5]

    def available(self):
        return not self.fail


def _client(llm, monkeypatch, rate=(100, 100)):
    monkeypatch.setattr(S, "METHOD", "hybrid")
    svc = Service(embedder=DownEmbedder(), llm=llm,
                  collection=FakeCollection())
    svc.reranker = None
    app_module.STATE.clear()
    app_module.STATE["service"] = svc
    app_module.STATE["limiter"] = RateLimiter(*rate)
    return TestClient(app_module.app)


def _events(resp):
    out = []
    for block in resp.text.replace("\r\n", "\n").split("\n\n"):
        ev = data = None
        for line in block.splitlines():
            if line.startswith("event:"):
                ev = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:].strip())
        if ev:
            out.append((ev, data))
    return out


def test_stream_falls_back_to_bm25_and_maps_citations(monkeypatch):
    c = _client(FakeLLM(), monkeypatch)
    r = c.post("/api/ask", json={"question": "Did it happen?", "k": 4})
    assert r.status_code == 200
    ev = _events(r)
    names = [e for e, _ in ev]
    assert names[0] == "retrieval" and names[-1] == "done"
    assert "token" in names
    retrieval = ev[0][1]
    assert retrieval["method"] == "bm25"
    assert "Embedding service unavailable" in retrieval["notes"][0]
    done = ev[-1][1]
    assert done["answer"] == "Yes" and not done["abstained"]
    assert done["cited"] == [1, 2]  # chunk ids of passages [1] and [2]


def test_abstention_state(monkeypatch):
    c = _client(FakeLLM("Answer: Insufficient information.\n"
                        "Explanation: Nothing about it."), monkeypatch)
    done = _events(c.post("/api/ask", json={"question": "Unknown thing?"}))
    assert done[-1][1]["abstained"] is True


def test_generator_down_still_returns_passages(monkeypatch):
    c = _client(FakeLLM(fail=True), monkeypatch)
    ev = _events(c.post("/api/ask", json={"question": "Anything?"}))
    assert ev[0][0] == "retrieval" and len(ev[0][1]["passages"]) == S.TOP_K
    assert ev[-1] == ("error", {"code": "generator_unavailable",
                                "message": ev[-1][1]["message"]})


def test_first_token_timeout(monkeypatch):
    monkeypatch.setattr(S, "FIRST_TOKEN_TIMEOUT_S", 0.05)
    c = _client(FakeLLM(delay=0.5), monkeypatch)
    ev = _events(c.post("/api/ask", json={"question": "Slow one?"}))
    assert ev[-1][0] == "error" and ev[-1][1]["code"] == "timeout"


def test_rate_limit(monkeypatch):
    c = _client(FakeLLM(), monkeypatch, rate=(1, 2))
    codes = [c.post("/api/ask", json={"question": "Again?"}).status_code
             for _ in range(3)]
    assert codes == [200, 200, 429]


@pytest.mark.parametrize("q", ["", "hi", "x" * 1001])
def test_question_validation(monkeypatch, q):
    c = _client(FakeLLM(), monkeypatch)
    assert c.post("/api/ask", json={"question": q}).status_code == 422


def test_token_bucket_refills():
    t = [0.0]
    rl = RateLimiter(60, 1, clock=lambda: t[0])
    assert rl.allow("a")[0] and not rl.allow("a")[0]
    t[0] = 1.0
    assert rl.allow("a")[0]
    assert rl.allow("b")[0]  # separate key


class SlowReranker:
    def __init__(self, delay):
        self.delay = delay

    def scores(self, q, texts):
        import time
        time.sleep(self.delay)
        return [float(-i) for i in range(len(texts))]


def _svc(monkeypatch, reranker):
    monkeypatch.setattr(S, "METHOD", "bm25")
    svc = Service(embedder=DownEmbedder(), llm=FakeLLM(),
                  collection=FakeCollection())
    svc.reranker = reranker
    return svc


def test_rerank_timeout_falls_back(monkeypatch):
    monkeypatch.setattr(S, "RERANK_TIMEOUT_S", 0.05)
    svc = _svc(monkeypatch, SlowReranker(0.3))
    _, info = asyncio.run(svc.retrieve("q?"))
    assert info["method"] == "bm25"
    assert "Reranker unavailable" in info["notes"][0]


def test_busy_reranker_is_skipped_not_queued(monkeypatch):
    svc = _svc(monkeypatch, SlowReranker(0.0))
    svc._rr_busy.acquire()
    _, info = asyncio.run(svc.retrieve("q?"))
    assert "Reranker busy" in info["notes"][0]
    svc._rr_busy.release()
    _, info = asyncio.run(svc.retrieve("q?"))
    assert info["method"] == "bm25+rerank" and info["notes"] == []
