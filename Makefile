# make setup   - venv, database up, datasets downloaded and checked
# make ingest  - chunk + embed MultiHop-RAG with all three strategies (needs Ollama)
# make retrieval        - Phase 2 retrieval runs (needs Ollama; bge rerank is slow)
# make retrieval-report - score stored runs into reports/phase2/ (no model)
# make generation        - Phase 3 runs on the 401-query sample (Ollama, ~2 h)
# make generation-report - score stored runs into reports/phase3/ (no model)
# make ablations         - Phase 4 runs (Ollama; several hours)
# make ablations-report  - score stored Phase 4 runs into reports/phase4/
# make serve      - API on :8010 with the evaluated best config (needs Ollama)
# make web-dev    - Vite dev server on :5173, proxying /api to :8010
# make reproduce  - rebuild every report and replay the runs offline (no model)
# make smoke      - CI gate: re-score + replay the first 60 queries offline
# make test    - unit tests (no database or model needed)
PY := .venv/bin/python
STRATEGIES := fixed sentence structure

.PHONY: setup db fetch ingest test lint retrieval retrieval-report generation generation-report ablations ablations-report serve web-dev reproduce smoke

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
	.venv/bin/ruff check --line-length 79 rag tests data eval serve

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

ablations: .venv
	$(PY) -m rag.ingest --corpus multihop --strategy fixed --no-prefix
	$(PY) -m rag.ingest --corpus multihop --strategy fixed --variant +embgemma
	for c in sentence structure fixed+noprefix; do for m in bm25 vector; do \
		$(RUN) --collection multihop/$$c --method $$m || exit 1; done; done
	$(RUN) --collection multihop/fixed+embgemma --method vector
	$(RUN) --collection multihop/fixed+embgemma --method hybrid
	$(RUN) --method bm25 --cap 2
	$(RUN) --method hybrid --cap 2
	$(RUN) --method hybrid --lex-weight 2
	$(RUN) --method hybrid --rerank bge --sample 600 --cap 2
	$(RUN) --method hybrid --rerank minilm --cap 2
	$(RUN) --method hybrid --rerank bge --rerank-depth 20 --sample 600
	$(GEN) --method bm25 --k 4
	$(GEN) --method bm25 --k 16
	$(GEN) --method hybrid --rerank bge --k 8
	$(GEN) --collection multihop/structure --method bm25 --k 12

ablations-report: .venv
	$(REPORT) --ref $(MH).bm25 $(MH).bm25 multihop-structure.bm25 multihop-sentence.bm25 \
		$(MH).vector multihop-structure.vector multihop-sentence.vector \
		--out reports/phase4/chunking.md
	$(REPORT) --ref $(MH).bm25 $(MH).bm25 multihop-fixed+noprefix.bm25 \
		$(MH).vector multihop-fixed+noprefix.vector --out reports/phase4/title_prefix.md
	$(REPORT) --ref $(MH).vector $(MH).vector multihop-fixed+embgemma.vector \
		$(MH).hybrid multihop-fixed+embgemma.hybrid $(MH).bm25 --out reports/phase4/embedder.md
	$(REPORT) --ref $(MH).bm25 $(MH).bm25 $(MH).bm25+cap2 $(MH).hybrid $(MH).hybrid+cap2 \
		$(MH).hybrid+w2 --out reports/phase4/fusion_cap.md
	$(REPORT) --ref $(MH).hybrid+rr-minilm $(MH).hybrid+rr-minilm $(MH).hybrid+rr-minilm+cap2 \
		$(MH).hybrid --out reports/phase4/minilm_cap.md
	$(REPORT) --ref $(MH).hybrid+rr-bge.s600 $(MH).hybrid+rr-bge.s600 \
		$(MH).hybrid+rr-bge+cap2.s600 $(MH).hybrid+rr-bge@20.s600 $(MH).bm25 \
		--out reports/phase4/rerank_cap_s600.md
	$(PY) -m eval.gen_report --ref $(RAG) $(RAG) multihop-fixed.bm25.k4.qwen2.5-14b \
		multihop-fixed.bm25.k16.qwen2.5-14b multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b \
		multihop-structure.bm25.k12.qwen2.5-14b \
		--out reports/phase4/generation.md

serve: .venv
	.venv/bin/uvicorn serve.app:app --port 8010

web-dev:
	cd web && npm install && npm run dev

COMMITTED_CACHE := runs/cache-committed/calls.sqlite
OFFLINE_ENV := RAG_CACHE_DIR=runs/cache-committed

$(COMMITTED_CACHE): data/model_cache.sqlite.gz
	mkdir -p runs/cache-committed && gunzip -c $< > $@

reproduce: setup $(COMMITTED_CACHE)
	$(PY) -m eval.reproduce score
	$(OFFLINE_ENV) $(PY) -m eval.reproduce replay

smoke: setup $(COMMITTED_CACHE)
	$(PY) -m eval.reproduce score
	$(OFFLINE_ENV) $(PY) -m eval.reproduce replay 60
