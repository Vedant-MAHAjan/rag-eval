"""Content-addressed cache for model calls (SQLite, one row per call)."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading

import numpy as np

from . import config


class CacheMiss(RuntimeError):
    pass


def key(kind: str, model: str, payload) -> str:
    blob = json.dumps([kind, model, payload], sort_keys=True,
                      ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


class Cache:
    def __init__(self, path: str | None = None):
        path = path or os.path.join(config.CACHE_DIR, "calls.sqlite")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self._db.execute("CREATE TABLE IF NOT EXISTS kv "
                         "(k TEXT PRIMARY KEY, v BLOB NOT NULL)")
        # RAG_CACHE_RECORD=path logs every key read, to export a subset.
        self._record = os.environ.get("RAG_CACHE_RECORD")

    def _log(self, keys):
        if self._record:
            with open(self._record, "a") as f:
                f.writelines(k + "\n" for k in keys)

    def get(self, k: str):
        self._log([k])
        with self._lock:
            row = self._db.execute("SELECT v FROM kv WHERE k=?",
                                   (k,)).fetchone()
        return row[0] if row else None

    def get_many(self, keys: list[str]) -> dict:
        self._log(keys)
        out = {}
        with self._lock:
            for i in range(0, len(keys), 500):
                part = keys[i:i + 500]
                q = ",".join("?" * len(part))
                for k, v in self._db.execute(
                        f"SELECT k, v FROM kv WHERE k IN ({q})", part):
                    out[k] = v
        return out

    def put_many(self, items: dict):
        with self._lock:
            self._db.executemany("INSERT OR REPLACE INTO kv VALUES (?, ?)",
                                 list(items.items()))
            self._db.commit()

    # float16 halves the store; cosine ranks are unaffected at 768-d.
    @staticmethod
    def pack_vec(v) -> bytes:
        return np.asarray(v, dtype=np.float16).tobytes()

    @staticmethod
    def unpack_vec(b: bytes) -> np.ndarray:
        return np.frombuffer(b, dtype=np.float16).astype(np.float32)

    @staticmethod
    def pack_json(obj) -> bytes:
        return json.dumps(obj, ensure_ascii=False).encode()

    @staticmethod
    def unpack_json(b: bytes):
        return json.loads(b)
