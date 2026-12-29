Sample: 301 answerable + 100 null MultiHop-RAG queries (seeded, stratified by type). % with 95% bootstrap CI. Δ = paired difference in answerable correctness vs `multihop-fixed.bm25.k8.qwen2.5-14b`, exact McNemar.

| config | correct (answerable) | abstain on null | false abstain | cited passage has evidence | evidence facts cited | evidence facts in context | p50 s | p95 s | prompt tok | Δ correct |
|---|---|---|---|---|---|---|---|---|---|---|
| `majority` | 46.5 [40.9, 52.2] | — | — | — | — | — | 0.0 | 0.0 | 0 | -27.6 (120↔37, p=<0.001) |
| `closedbook.qwen2.5-14b` | 18.9 [14.6, 23.3] | 67.0 [58.0, 76.0] | 75.7 [70.8, 80.4] | — | — | — | 0.7 | 0.8 | 113 | -55.1 (171↔5, p=<0.001) |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 74.1 [69.1, 78.7] | 84.0 [76.0, 91.0] | 10.0 [6.6, 13.3] | 42.5 [38.6, 46.6] | 39.7 [36.0, 43.4] | 54.0 [50.3, 57.7] | 15.6 | 17.9 | 2590 | — |

Correct by query type (null = abstained):

| config | comparison_query | inference_query | temporal_query | null_query |
|---|---|---|---|---|
| `majority` | 59.6 | 34.9 | 43.6 | 0.0 |
| `closedbook.qwen2.5-14b` | 3.5 | 43.1 | 7.7 | 67.0 |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 64.9 | 91.7 | 62.8 | 84.0 |
