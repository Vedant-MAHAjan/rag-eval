import psycopg
from pgvector.psycopg import register_vector

from . import config


def connect(url: str = config.DATABASE_URL, autocommit: bool = False):
    conn = psycopg.connect(url, autocommit=autocommit)
    register_vector(conn)
    return conn


def index_name(collection: str) -> str:
    safe = "".join(c if c.isalnum() else "_" for c in collection)
    return f"chunks_hnsw_{safe}"
