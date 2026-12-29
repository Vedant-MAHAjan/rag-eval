"""Trim retrieval run files for committing: keep the top hits until both
20 passages and 2,048 context tokens are covered (all reported metrics).

    python -m eval.trim_runs runs/retrieval results/retrieval
"""
import glob
import gzip
import json
import os
import sys

MIN_HITS, MIN_TOKENS = 20, 2048


def trim(hits):
    out, used = [], 0
    for h in hits:
        if len(out) >= MIN_HITS and used > MIN_TOKENS:
            break
        out.append(h)
        used += h[4]
    return out


def main(src: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(src, "*.jsonl.gz"))):
        out = os.path.join(dst, os.path.basename(path))
        with gzip.open(path, "rt") as f, \
                gzip.open(out, "wt", compresslevel=9) as g:
            for line in f:
                r = json.loads(line)
                r["hits"] = trim(r["hits"])
                g.write(json.dumps(r, separators=(",", ":")) + "\n")
        print(f"{os.path.basename(path)}: {os.path.getsize(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
