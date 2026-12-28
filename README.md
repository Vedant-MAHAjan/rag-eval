# rag-app (working name)

Retrieval-augmented QA over a news corpus, with citations, a measured
retrieval eval, and a streaming UI. Local models via Ollama, $0.

Work in progress: retrieval is measured; generation and the app come next.

## Retrieval results (Phase 2)

MultiHop-RAG, all 2,255 answerable queries, fixed 200-word chunks, top 10.
*Recall@10* is the share of a query's evidence facts that appear in the
top 10 passages; *all@10* is the share of queries with **every** fact found
(what a multi-hop answer needs). 95% bootstrap CIs; Δ is a paired bootstrap
vs BM25. Full tables: [reports/phase2](reports/phase2/).

| Retriever | recall@10 | all@10 | MRR@10 | p50 latency | Δ recall@10 vs BM25 |
|---|---|---|---|---|---|
| BM25 (rank_bm25) | **0.584** [0.570, 0.597] | 0.301 | 0.605 | 23 ms | — |
| Postgres full-text (ts_rank_cd) | 0.437 [0.423, 0.450] | 0.161 | 0.445 | 139 ms | −14.7 (p < 0.001) |
| Vector (nomic-embed-text, pgvector HNSW) | 0.427 [0.413, 0.440] | 0.156 | 0.398 | 31 ms | −15.7 (p < 0.001) |
| Hybrid, RRF (BM25 + vector) | 0.554 [0.540, 0.567] | 0.271 | 0.550 | 30 ms | −3.0 (p < 0.001) |
| Hybrid + MiniLM-L6 reranker | 0.455 [0.444, 0.467] | 0.130 | 0.561 | 156 ms | −12.8 (p < 0.001) |
| Hybrid + bge-reranker-v2-m3 † | **0.656** [0.630, 0.682] | **0.402** | **0.665** | 2.8 s | **+8.3** (p < 0.001) |

† Seeded random 600-query subset (the cross-encoder runs at ~15 pairs/s on
the laptop GPU); BM25 on the same 600 scores 0.573, and Δ is paired on them.

What this shows:
- **On this corpus, plain BM25 beats vector search by 16 points, and adding
  vectors through RRF makes it worse.** The questions name outlets, people
  and products ("as reported by The Verge and TechCrunch"), which favours
  exact term matching. This is a property of the dataset, not a broken
  vector path: on SciFact the same pipeline puts vector above BM25.
- **A reranker can hurt.** The small MiniLM cross-encoder (trained on
  MS MARCO web queries) cuts all@10 from 27% to 13%. bge-reranker-v2-m3
  lifts it to 40%, at about 100× the latency of BM25.
- Postgres' built-in `ts_rank_cd` has no IDF and trails real BM25 by 15
  points, so the lexical retriever is `rank_bm25` in memory.

**Generalisation check, SciFact (BEIR), 300 queries, nDCG@10:**
BM25 0.655 (the BEIR paper reports 0.665), vector 0.696 (+4.1, p = 0.024),
hybrid 0.719 (+6.4, p < 0.001), hybrid + bge reranker 0.729 (+7.5,
p < 0.001). Here the textbook ordering holds.

**Index check.** HNSW with pgvector's default build (ef_construction 64)
returned 97.2% of the exact top 10 on the 52k-row sentence collection, with
some queries missing all ten. Building with ef_construction 200 and
searching with ef_search 400 brings that to 100% on a 200-query sample, so
the chunking comparison isn't confounded by ANN loss.

## Run it

```bash
make setup    # venv, Postgres + pgvector, datasets (checksummed)
make ingest   # chunk and embed with all three strategies (needs Ollama)
make retrieval          # Phase 2 runs (Ollama; the bge reranker takes ~1 h)
make retrieval-report   # re-score stored runs into reports/phase2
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
