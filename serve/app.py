"""FastAPI backend: SSE answers with citations, passage lookup, health.

    uvicorn serve.app:app --port 8010
"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from . import settings as S
from .ratelimit import RateLimiter
from .service import Service

logging.basicConfig(level=logging.INFO)
STATE: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    STATE.setdefault("service", Service())
    STATE.setdefault("limiter", RateLimiter(S.RATE_PER_MIN, S.RATE_BURST))
    # Load the cross-encoder in the background so the first answer isn't
    # stuck behind it; until it's ready the rerank timeout covers it.
    svc = STATE["service"]
    if svc.reranker is not None:
        asyncio.get_running_loop().run_in_executor(None, svc.warm)
    yield


app = FastAPI(title="rag-eval", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=S.CORS_ORIGINS,
                   allow_methods=["GET", "POST"], allow_headers=["*"])


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=S.MAX_QUESTION_CHARS)
    k: int = Field(default=S.TOP_K, ge=1, le=20)


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@app.post("/api/ask")
async def ask(body: Ask, request: Request):
    ok, wait = STATE["limiter"].allow(_client(request))
    if not ok:
        return JSONResponse(
            {"error": "rate_limited", "retry_after_s": round(wait, 1)},
            status_code=429, headers={"Retry-After": str(int(wait) + 1)})
    svc: Service = STATE["service"]

    async def events():
        async for name, data in svc.answer_events(body.question.strip(),
                                                  body.k):
            if await request.is_disconnected():
                break
            yield {"event": name, "data": json.dumps(data)}

    return EventSourceResponse(events(), ping=15)


@app.get("/api/passages/{chunk_id}")
def passage(chunk_id: int):
    d = STATE["service"].passage_detail(chunk_id)
    if d is None:
        raise HTTPException(404, "passage not found")
    return d


@app.get("/api/health")
async def health():
    h = await STATE["service"].health()
    status = 200 if h["db"] else 503
    return JSONResponse({**h, "collection": S.COLLECTION,
                         "method": S.METHOD, "rerank": S.RERANK},
                        status_code=status)
