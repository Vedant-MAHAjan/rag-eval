import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://rag:rag@127.0.0.1:5434/rag")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768
GEN_MODEL = os.environ.get("GEN_MODEL", "qwen2.5:14b")
CACHE_DIR = os.environ.get("RAG_CACHE_DIR", "runs/cache")
# OFFLINE=1: model calls must hit the cache or fail; used by make reproduce.
OFFLINE = os.environ.get("OFFLINE") == "1"
RAW_DIR = os.environ.get("RAG_RAW_DIR", "data/raw")
