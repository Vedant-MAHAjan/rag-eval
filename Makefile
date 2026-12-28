# make setup   - venv, database up, datasets downloaded and checked
# make ingest  - chunk + embed MultiHop-RAG with all three strategies (needs Ollama)
# make test    - unit tests (no database or model needed)
PY := .venv/bin/python
STRATEGIES := fixed sentence structure

.PHONY: setup db fetch ingest test lint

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
