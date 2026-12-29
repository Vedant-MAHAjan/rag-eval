# make setup   - venv, database up, datasets downloaded and checked
# make ingest  - chunk + embed MultiHop-RAG with all three strategies (needs Ollama)
# make retrieval        - Phase 2 retrieval runs (needs Ollama; bge rerank is slow)
# make retrieval-report - score stored runs into reports/phase2/ (no model)
# make generation        - Phase 3 runs on the 401-query sample (Ollama, ~2 h)
# make generation-report - score stored runs into reports/phase3/ (no model)
# make test    - unit tests (no database or model needed)
PY := .venv/bin/python
STRATEGIES := fixed sentence structure

.PHONY: setup db fetch ingest test lint retrieval retrieval-report generation generation-report

.venv:
	python3.11 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

db:
	docker compose up -d --wait db

fetch: .venv
	$(PY) -I data/fetch.py

setup: .venv db fetch

ingest: setup
	for s in $(STRATEGIES); do $(PY) -m rag.ingest --corpus multihop --strategy $$s || exit 1; done
	$(PY) -m rag.ingest --corpus scifact --strategy fixed

test: .venv
	$(PY) -m pytest -q tests

lint: .venv
	.venv/bin/ruff check --line-length 79 rag tests data eval

RUN := $(PY) -m eval.retrieval run
REPORT := $(PY) -m eval.retrieval report
MH := multihop-fixed

retrieval: .venv
	for m in bm25 pgfts vector hybrid; do $(RUN) --method $$m || exit 1; done
	$(RUN) --method hybrid --rerank minilm
	$(RUN) --method hybrid --rerank bge --sample 600
	for m in bm25 vector hybrid; do $(RUN) --collection scifact/fixed --method $$m || exit 1; done
	$(RUN) --collection scifact/fixed --method hybrid --rerank minilm
	$(RUN) --collection scifact/fixed --method hybrid --rerank bge

retrieval-report: .venv
	$(REPORT) --ref $(MH).bm25 $(MH).bm25 $(MH).pgfts $(MH).vector $(MH).hybrid \
		$(MH).hybrid+rr-minilm --out reports/phase2/multihop.md
	$(REPORT) --ref $(MH).bm25 $(MH).bm25 $(MH).hybrid $(MH).hybrid+rr-minilm \
		$(MH).hybrid+rr-bge.s600 --out reports/phase2/multihop_rerank_s600.md
	$(REPORT) --ref scifact-fixed.bm25 scifact-fixed.bm25 scifact-fixed.vector \
		scifact-fixed.hybrid scifact-fixed.hybrid+rr-minilm scifact-fixed.hybrid+rr-bge \
		--out reports/phase2/scifact.md

GEN := $(PY) -m eval.generation run
RAG := multihop-fixed.bm25.k8.qwen2.5-14b

generation: .venv
	$(GEN) --closed-book
	$(GEN) --method bm25 --k 8

generation-report: .venv
	$(PY) -m eval.gen_report --ref $(RAG) closedbook.qwen2.5-14b $(RAG) \
		--out reports/phase3/generation.md
