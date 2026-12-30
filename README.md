# rag-eval

**A question-answering app over 609 news articles that cites its sources,
says "not in the documents" when it should, and has every design choice
measured.**

Ask a question; it retrieves passages (BM25 + vectors in Postgres/pgvector,
reranked by a cross-encoder), streams an answer from a local 14B model,
and turns each citation into a chip that opens the source passage. The
harder part was the evaluation: what actually helps, by how much, and
what doesn't.

Independent personal project. Local models via Ollama (qwen2.5:14b,
nomic-embed-text), $0. Evaluated on the public
[MultiHop-RAG](https://huggingface.co/datasets/yixuantt/MultiHopRAG)
benchmark, not in production. Every number has a 95% CI and a paired
significance test, and `make reproduce` rebuilds all of them offline from
a committed model-call cache.

![Demo: a cited answer, the source passage behind a citation chip, then a question the articles can't answer](docs/demo.gif)

*Real screenshots of the Docker build (hybrid + bge reranker). The first
answer took 22 s; the last one shows 0.1 s because it was replayed from
the cache.*

## Results

401-query sample (301 answerable, 100 with no answer in the corpus).
"Correct" uses the dataset's own answer-matching rule. Δ is paired, exact
McNemar, against BM25 top 8.

| System | Correct (answerable) | Abstains when it should | Abstains when it shouldn't | p50 latency | Δ |
|---|---|---|---|---|---|
| Majority guess ("Yes", else "Sam Bankman-Fried") | 46.5% [40.9, 52.2] | — | — | — | −27.6 (p < 0.001) |
| Same model, no retrieval | 18.9% [14.6, 23.3] | 67% | 76% | 0.7 s | −55.1 (p < 0.001) |
| RAG: BM25, top 8 | 74.1% [69.1, 78.7] | 84% | 10% | 15.6 s | — |
| RAG: BM25, top 16 | 79.7% [75.1, 84.1] | 78% | 5% | 29.1 s | +5.6 (p = 0.009) |
| RAG: hybrid + bge reranker, top 8 | 79.4% [74.8, 83.7] | 84% | 6% | 19.0 s | +5.3 (p = 0.026) |
| RAG: hybrid + bge + outlet filter + LLM query split, top 8 | 81.4% [76.7, 85.7] | 86% | 1% | 23.3 s | +7.3 (p = 0.005) |
| **RAG: BM25 + outlet/date filter + split per outlet, top 8** | **81.7%** [77.4, 86.0] | **88%** | 3% | **16.8 s** | **+7.6** (p < 0.001) |

Retrieval, all 2,255 answerable queries (recall@10 = share of a question's
evidence facts in the top 10 passages):

| Retriever | recall@10 | Δ vs BM25 |
|---|---|---|
| **BM25** | 0.584 [0.570, 0.597] | — |
| Vector (nomic-embed-text) | 0.427 [0.413, 0.440] | −15.7 (p < 0.001) |
| Hybrid (reciprocal rank fusion) | 0.554 [0.540, 0.567] | −3.0 (p < 0.001) |
| Hybrid + bge-reranker-v2-m3 (600-query subset) | 0.656 [0.630, 0.682] | +8.3 (p < 0.001) |
| BM25 + outlet/date filter + split per outlet | 0.666 [0.653, 0.679] | +8.2 (p < 0.001) |
| Hybrid + bge + outlet filter + LLM query split (600-query subset) | **0.717** [0.693, 0.741] | **+14.4** (p < 0.001), vs BM25 on the same 600 |

What I found:
- **The baseline to beat is 46.5%, not 0.** Half the answers are yes/no.
  RAG beats guessing by 28 points; the model alone, by 55.
- **On news questions, BM25 beats vector search by 16 points** and RRF
  fusion makes it *worse*. On SciFact the textbook order holds, so this is
  the corpus, not a bug. The questions name outlets and people.
- **The right reranker is the biggest single win**, in retrieval (+8.3) and
  in answers (+5.3). A small MS MARCO reranker (MiniLM) instead *cuts*
  recall by 13 points.
- **More passages help mainly by stopping the model from giving up**
  (wrong abstentions 23% at top 4, 10% at top 8, 5% at top 16), but at
  top 16 it also answers more questions that have no answer.
- **Not every retrieval gain reaches the answer.** Structure-aware chunks
  put 7 points more evidence in context and changed nothing measurable.
- **Reading the outlet and date out of the question is worth as much as
  the cross-encoder, for free.** BM25 restricted to the outlets a question
  names, searched once per outlet, matches hybrid + bge in retrieval and in
  answers (81.7% vs 79.4%, p = 0.31) at ~35 ms instead of 2.8 s. Caveat:
  MultiHop-RAG's questions were generated from this metadata (97% of
  evidence comes from a named outlet), so real users would gain less.
- 5 of the predictions I wrote down before running the ablations were wrong; they
  are marked ✗ below.

Limitations: one corpus for answers (SciFact checks retrieval only), one
generator, a 401-query sample, answer scoring by string rule (strict; no
human labels, no LLM judge), and latency measured on a laptop that was
running other jobs.

## Metadata filtering and query splitting (Phase 7)

Two ideas from a review of common RAG "project" patterns that fit the gaps
measured above: time-based questions were the weakest type, and even with
the reranker 60% of questions miss some evidence in the top 10.

- **Outlet / date filter.** The question's outlets are matched against the
  corpus's 49 source names (no LLM); retrieval is restricted to those
  outlets, and articles within ±2 days of a named date get a second,
  RRF-fused list.
- **Split per outlet.** One retrieval per named outlet, merged round-robin.
- **LLM split.** qwen2.5:14b rewrites the question into 1–4 search queries
  (e.g. "Twitch revenue split TechCrunch" / "Beeper Mini plans
  TechCrunch"); one retrieval each, merged round-robin. With the reranker,
  the 50-candidate rerank budget is shared across the sub-queries.

**The caveat first.** MultiHop-RAG's questions were written from article
metadata: 97% of evidence articles come from an outlet the question names,
and 79% of dated evidence is within a day of a date it names. These gains
measure how much a system can exploit that, and real users name sources
far less often.

Retrieval (paired bootstrap; full tables in [reports/phase7](reports/phase7/)):

| Change | recall@10 | Δ | Predicted |
|---|---|---|---|
| BM25 → + outlet filter (2,255 queries) | 0.584 → 0.622 | +3.8 (p < 0.001) | ✗ said +10 |
| + date window | → 0.635 | +1.3 more; time-based questions +5.0 | right |
| + split per outlet (instead of date) | → 0.657 | +3.5 over the filter | right |
| all three | → 0.666 | +8.2 over BM25 | right |
| BM25 + filter + split per outlet vs hybrid + bge (600) | 0.654 vs 0.656 | −0.2 (p = 0.84): **a tie at ~35 ms vs 2.8 s** | — |
| LLM split vs split per outlet, BM25 (600) | 0.685 vs 0.654 | +3.1 (p = 0.004) | ✗ said ±2 |
| LLM split vs split per outlet, with bge (600) | 0.717 vs 0.707 | +1.0 (p = 0.36) | right |
| hybrid + bge → + filter + split per outlet (600) | 0.656 → 0.707 | +5.1 (p < 0.001) | ✗ said ~+8 |
| hybrid + bge → + filter + LLM split (600) | 0.656 → 0.717 | +6.1 (p < 0.001) | — |

Answers (401-query sample, paired McNemar):

| System | Correct | Δ vs hybrid + bge (79.4%) | Abstains when it should | Wrongly abstains | p50 |
|---|---|---|---|---|---|
| hybrid + bge + filter + LLM split | 81.4% | +2.0 (p = 0.45) | 86% | 1.3% | 23.3 s |
| BM25 + filter + date + split per outlet | 81.7% | +2.3 (p = 0.31) | 88% | 3.0% | 16.8 s |

- **Neither beats the reranker significantly on answers** (I predicted
  +3–4), and the two are level with each other (+0.3, p = 1.0). Against
  plain BM25 both are clear wins: +7.3 (p = 0.005) and +7.6 (p < 0.001).
- **The cheap pipeline is the practical winner:** same accuracy, the best
  abstention on unanswerable questions, no cross-encoder, no extra LLM call,
  and lower latency than either reranker config (16.8 s vs 19.0 and 23.3).
- **Gains came from comparison questions, not time-based ones** (✗ I
  predicted the opposite): comparison 71 → 77–80%, time-based 73 → 69–71%.
- **Abstention on unanswerable questions went up, not down** (✗): filtered
  passages from the right outlet that still lack the answer seem to make
  "insufficient information" easier to say.

## Answer results (Phase 3)

qwen2.5:14b (Q4, Ollama) answers from the top 8 BM25 passages, must cite
passage numbers, and must reply "Insufficient information." when the
passages don't answer the question. Seeded sample of 401 queries: 301
answerable (stratified by type) and 100 with no answer in the corpus.
95% bootstrap CIs; Δ is paired, exact McNemar. Full table:
[reports/phase3](reports/phase3/generation.md).

| System | Correct (answerable) | Abstains when it should | Abstains when it shouldn't | p50 latency | Δ vs RAG |
|---|---|---|---|---|---|
| Majority guess ("Yes", else "Sam Bankman-Fried") | 46.5% [40.9, 52.2] | — | — | — | −27.6 (p < 0.001) |
| Closed book (same model, no passages) | 18.9% [14.6, 23.3] | 67% | 76% | 0.7 s | −55.1 (p < 0.001) |
| **RAG: BM25 top 8** | **74.1%** [69.1, 78.7] | **84%** [76, 91] | 10% [7, 13] | 15.6 s | — |

By type: inference 91.7%, comparison 64.9%, temporal 62.8%.

What this shows:
- **The trivial baseline is the bar, not zero.** Half the answers are
  yes/no and two entities cover a fifth of the rest, so guessing scores
  46.5%. RAG beats it by 28 points.
- **Correctness barely depends on retrieval here.** With *all* evidence
  facts in the 8 passages the model is right 80% of the time (n = 80); with
  *none* of them, still 63% (n = 38, CI 47–79). Yes/no questions reward
  guessing, so retrieval gains (Phase 2) only partly show up as answer
  gains. I report both for that reason.
- **Citations are weak by the dataset's labels.** 42.5% of cited passages
  contain a gold evidence fact, and 39.7% of gold facts are cited, against
  54.0% present in the passages at all. A cited passage without a gold fact
  can still support the claim; this measures agreement with the labels,
  not faithfulness.
- **Latency is prompt prefill.** 2,590 prompt tokens per query on a 14B
  model put the median at 15.6 s; generation itself is ~60 tokens.

How it is scored, and its limits:
- Correctness uses MultiHop-RAG's own rule: yes/no must match; otherwise
  the gold answer must appear in the prediction. It is strict. Of the 10
  wrong non-yes/no answers, my own reading is that about half are
  acceptable ("Caesars" for "Caesars Sportsbook", "Yes" for "True", the
  names in the other order), so 74.1% is slightly low. These are not human
  labels.
- No LLM judge is used. Without human labels to check it against, its
  scores would be unvalidated, so they are left out rather than reported.
- The prompt was frozen after one check on 40 separate dev queries; it was
  never tuned on the eval sample.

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

## Ablations (Phase 4)

Retrieval, all 2,255 answerable queries, each change against its own
baseline (paired bootstrap; 95% CIs in [reports/phase4](reports/phase4/)).
I wrote down a prediction for each before running it; four were wrong.

| Change | Effect | Predicted |
|---|---|---|
| Structure-aware chunks vs fixed, at an equal 2,048-token budget | BM25 **+5.2** recall (p < 0.001); vector **+7.1** (p < 0.001) | right direction, I said +2 |
| Same, at an equal k = 10 passages | BM25 −1.2 (p = 0.002): smaller passages hold less | — |
| Sentence-window chunks vs fixed, at 2,048 tokens | +0.3 (p = 0.55): no difference | ✗ predicted worse |
| Drop the "title (outlet)" prefix from indexed text | BM25 **−4.6**, vector **+4.0** (both p < 0.001) | ✗ wrong sign for vector |
| embeddinggemma instead of nomic-embed-text | vector **+7.4** (p < 0.001), still 8 below BM25 | right |
| Hybrid with embeddinggemma vs BM25 alone | 0.584 vs 0.584: a tie | right |
| RRF weighted 2:1 towards BM25 vs BM25 alone | −1.3 (p = 0.002) | ~right |
| bge rerank depth 20 vs 50 candidates (600-query subset) | −4.8 (p < 0.001); still +3.5 over BM25 | — |
| At most 2 chunks per article in the top 10 | BM25 −2.3, hybrid −2.1, bge −1.4 (n.s.) | ✗ predicted +3 to +5 |

Negative results worth keeping:
- **Fusion never beat BM25 on this corpus**, whatever the embedder or
  weight. The best it did was tie.
- **The title prefix pulls in opposite directions.** It is the single
  biggest help to BM25 (the questions name outlets) and a measurable harm
  to vector search, so one index text is a compromise for hybrid.
- **Diversity caps don't help.** My guess for MiniLM's failure was that it
  piles one article into the top 10. Capping it at two per article raised
  all@10 from 13.0% to 16.6% (p < 0.001) but left recall@10 unchanged and
  still 10 points below hybrid without it, so that is a small part of the
  story.
- Chunk size matters more than chunk cleverness: compare at equal tokens,
  or bigger chunks win at fixed k for free.

Generation, same 401-query sample as Phase 3, each against BM25 top 8
(74.1%). Δ is paired, exact McNemar. Full table:
[reports/phase4/generation.md](reports/phase4/generation.md).

| Change | Correct (answerable) | Abstains when it should | Abstains when it shouldn't | p50 | Δ | Predicted |
|---|---|---|---|---|---|---|
| BM25 top 4 | 62.5% | 93% | 22.9% | 8.6 s | **−11.6** (p < 0.001) | ✗ said −2 |
| BM25 top 16 | 79.7% | 78% | 4.7% | 29.1 s | **+5.6** (p = 0.009) | ✗ said no change |
| **Hybrid + bge reranker, top 8** | **79.4%** | **84%** | 6.3% | 19.0 s | **+5.3** (p = 0.026) | — |
| Structure-aware chunks, top 12 (same ~2.9k tokens) | 74.8% | 87% | 7.0% | 18.8 s | +0.7 (p = 0.87) | right |

- **How many passages the model sees matters mostly through abstention.**
  With 4 passages it says "insufficient information" on 23% of answerable
  questions; with 16, on 5%. But 16 passages also make it answer more of the
  questions that have no answer (78% abstain vs 84%), at twice the latency.
- **The reranker is the best trade.** Same accuracy as 16 passages, no loss
  in abstention on unanswerable questions, +3.4 s instead of +13.5 s, and
  the most citations that land on gold evidence (47.2% vs 42.5%).
- **Not every retrieval gain reaches the answer.** Structure-aware chunks
  put more evidence in context (61% vs 54% of gold facts) and changed
  nothing measurable in answers.
- Latency was measured while other jobs shared the laptop (p95 is noisy).

## The app

FastAPI backend and a React (Vite) frontend. Answers stream token by token
over server-sent events; each `[n]` becomes a chip that opens the cited
passage, highlighted inside its article, with a link to the original. When
the model abstains the UI shows a distinct **Not in the documents** state
instead of an answer.

```bash
ollama pull nomic-embed-text && ollama pull qwen2.5:14b
docker compose up        # http://localhost:8080 (first start ingests the articles)
```

The default is the Phase 7 keyword pipeline: BM25 restricted to the outlets
the question names (plus a ±2-day date window), one search per outlet,
top 8. It scored 81.7%, level with the reranker pipeline, and needs no
embedder or cross-encoder at query time, so retrieval takes ~15 ms in
Docker. I checked that the app returns exactly the passages that were
evaluated (100 of 100 sample questions, identical top 8).

| Mode | Set | Retrieval | Measured |
|---|---|---|---|
| **Default** | — | BM25 + outlet/date filter + split per outlet | 81.7% correct, ~15 ms retrieval |
| Reranker | `RAG_METHOD=hybrid RAG_RERANK=bge RAG_META=none RAG_SPLIT=none` | hybrid + bge (50 candidates natively on the Apple GPU, ~2.8 s; 20 in Docker on CPU, ~8 s) | 79.4% at 50; the Docker depth-20 setup's answers were not measured |
| Plain BM25 | `RAG_META=none RAG_SPLIT=none` | BM25 only | 74.1% |

Ollama stays on the host for the GPU; the containers reach it at
`host.docker.internal`.

What happens when something fails (each path has a test in
[tests/test_serve.py](tests/test_serve.py), and was checked against the
running stack):

| Failure | Behaviour |
|---|---|
| Embedder down or slow (>3 s), in hybrid mode | the default keyword pipeline, with a notice in the UI (the default mode never calls the embedder) |
| Reranker slow (>15 s) or busy with another request | un-reranked results, with a notice; reranks never queue up |
| Generator down | the retrieved passages, plus an explicit error |
| No first token in 60 s, or 120 s total | timeout error; passages stay on screen |
| More than 10 questions/min per client (burst 5) | HTTP 429 with `Retry-After` |
| Question under 3 or over 1,000 characters | HTTP 422 |

`GET /api/health` reports the index, embedder, generator and reranker
separately (the embedder as `null` when the mode doesn't use it). The rate limiter is in-memory, so it is per process: fine for
one container, not for a fleet.

Measured latency on the laptop: time to first token is dominated by
prefill of ~2.6k prompt tokens on the 14B model (about 12 to 15 s); the
answer itself streams in 2 to 3 s.

## Reproduce

```bash
make reproduce   # no model needed: Docker + Python 3.11
```

It downloads the datasets (checksummed), then:
1. re-scores every committed run in [results/](results/) and checks that
   each report in [reports/](reports/) comes out byte-identical;
2. re-runs BM25 retrieval on all 2,255 queries and seven generation runs
   (closed book, BM25 top 4/8/16, hybrid + bge, and both Phase 7
   pipelines) with every model call served from
   [data/model_cache.sqlite.gz](data/model_cache.sqlite.gz) (18 MB). A cache miss is an error, so a changed prompt fails loudly.
   BM25 paths must match exactly; hybrid paths report how many
   answers match, because a fresh HNSW index is built with random levels.

CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs the unit
tests, lint, the frontend build and `make smoke` (the same check on the
first 60 queries) on every push.

## Run the evals

```bash
make setup    # venv, Postgres + pgvector, datasets (checksummed)
make ingest   # chunk and embed with all three strategies (needs Ollama)
make retrieval          # Phase 2 runs (Ollama; the bge reranker takes ~1 h)
make retrieval-report   # re-score stored runs into reports/phase2
make test
```

Needs Docker, Python 3.11, and Ollama with `nomic-embed-text` and
`qwen2.5:14b` (plus `embeddinggemma` for the embedder ablation).

## Licence

Code: [MIT](LICENSE). MultiHop-RAG is ODC-BY and SciFact CC-BY-SA-4.0;
neither is redistributed here (`make setup` downloads them).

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

