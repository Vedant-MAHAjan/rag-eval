"""Copy the cache rows named in a key log into a small committed cache.

    RAG_CACHE_RECORD=runs/keys.log make reproduce-gen   # records keys
    python -m eval.export_cache runs/keys.log data/model_cache.sqlite
"""
import os
import sqlite3
import sys

from rag import config


def main(log: str, out: str) -> None:
    with open(log) as f:
        keys = sorted({line.strip() for line in f if line.strip()})
    src = sqlite3.connect(os.path.join(config.CACHE_DIR, "calls.sqlite"))
    if os.path.exists(out):
        os.remove(out)
    dst = sqlite3.connect(out)
    dst.execute("CREATE TABLE kv (k TEXT PRIMARY KEY, v BLOB NOT NULL)")
    n = 0
    for i in range(0, len(keys), 500):
        part = keys[i:i + 500]
        q = ",".join("?" * len(part))
        rows = src.execute(f"SELECT k, v FROM kv WHERE k IN ({q})",
                           part).fetchall()
        dst.executemany("INSERT INTO kv VALUES (?, ?)", rows)
        n += len(rows)
    dst.commit()
    dst.execute("VACUUM")
    print(f"{n} of {len(keys)} keys -> {out} "
          f"({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main(*sys.argv[1:3])
