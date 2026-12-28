# rag-app (working name)

Retrieval-augmented QA over a news corpus, with citations, a measured
retrieval eval, and a streaming UI. Local models via Ollama, $0.

Work in progress. Results table lands with the retrieval eval (Phase 2).

## Run it

```bash
make setup    # venv, Postgres + pgvector, datasets (checksummed)
make ingest   # chunk and embed with all three strategies (needs Ollama)
make test
```

Needs Docker, Python 3.11, and Ollama with `nomic-embed-text`.

## Data

- [MultiHop-RAG](https://huggingface.co/datasets/yixuantt/MultiHopRAG)
  (ODC-BY): 2,556 queries over 609 news articles. Article text is not
  redistributed here; `make setup` downloads it.
- [BEIR SciFact](https://huggingface.co/datasets/BeIR/scifact)
  (CC-BY-SA-4.0) for a retrieval generalisation check.

## Chunking strategies

| Strategy | Unit indexed | Passage shown to the model | MultiHop-RAG chunks |
|---|---|---|---|
| `fixed` | 200 words, 40-word overlap | same | 6,790 |
| `sentence` | one sentence | the sentence +-2 neighbours | 52,570 |
| `structure` | whole paragraphs under one heading, <=200 words | same | 8,273 |

Every chunk keeps character offsets into its article, so relevance is
scored by overlap with the dataset's evidence spans: all 981 distinct
evidence facts land in some passage under every strategy.
