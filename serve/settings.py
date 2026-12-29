import os


def _env(name, default, cast=str):
    v = os.environ.get(name)
    return default if v in (None, "") else cast(v)


COLLECTION = _env("RAG_COLLECTION", "multihop/fixed")
# Defaults = best measured config (Phase 4): hybrid + bge rerank, top 8.
METHOD = _env("RAG_METHOD", "hybrid")
RERANK = _env("RAG_RERANK", "bge")
RERANK_DEPTH = _env("RAG_RERANK_DEPTH", 50, int)
TOP_K = _env("RAG_TOP_K", 8, int)
RETRIEVAL_TIMEOUT_S = _env("RAG_RETRIEVAL_TIMEOUT_S", 3.0, float)
RERANK_TIMEOUT_S = _env("RAG_RERANK_TIMEOUT_S", 15.0, float)
FIRST_TOKEN_TIMEOUT_S = _env("RAG_FIRST_TOKEN_TIMEOUT_S", 60.0, float)
TOTAL_TIMEOUT_S = _env("RAG_TOTAL_TIMEOUT_S", 120.0, float)
RATE_PER_MIN = _env("RAG_RATE_PER_MIN", 10, float)
RATE_BURST = _env("RAG_RATE_BURST", 5, int)
MAX_QUESTION_CHARS = 1000
CORS_ORIGINS = _env("RAG_CORS_ORIGINS", "http://localhost:5173").split(",")
