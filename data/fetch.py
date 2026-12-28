"""Download MultiHop-RAG and BEIR SciFact into data/raw, checking SHA-256."""
import hashlib
import os
import sys
import urllib.request

HF = "https://huggingface.co/datasets"
FILES = {
    "multihop/MultiHopRAG.json": (
        f"{HF}/yixuantt/MultiHopRAG/resolve/main/MultiHopRAG.json",
        "03cfb4926461f868684903aadc8024447bdda5bb3f6804741424cce338515bff"),
    "multihop/corpus.json": (
        f"{HF}/yixuantt/MultiHopRAG/resolve/main/corpus.json",
        "20b61b5ab84de84a927420c5d265b7ec8d859ae49980699958a787ade9e4d28f"),
    "scifact/corpus.parquet": (
        (f"{HF}/BeIR/scifact/resolve/main/corpus/"
         "corpus-00000-of-00001.parquet"),
        "243324b35f03d82bd6d98a5f575966876e86cad7ce16e5333a35b1b793dc4f45"),
    "scifact/queries.parquet": (
        (f"{HF}/BeIR/scifact/resolve/main/queries/"
         "queries-00000-of-00001.parquet"),
        "1c37956c5dc8b810b60302323c24d1a9e79e26411ba8f5ad9d0888642e2a9034"),
    "scifact/test.tsv": (
        f"{HF}/BeIR/scifact-qrels/resolve/main/test.tsv",
        "0864bb985e0ca2367ba217977e72004d549054b2b06666ed9d4825ac7c21284c"),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(root="data/raw"):
    ok = True
    for rel, (url, digest) in FILES.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path) or sha256(path) != digest:
            print("fetch", rel)
            urllib.request.urlretrieve(url, path)
        if sha256(path) != digest:
            print("CHECKSUM MISMATCH", rel, file=sys.stderr)
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
