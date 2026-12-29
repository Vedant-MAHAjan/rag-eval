Sample: 301 answerable + 100 null MultiHop-RAG queries (seeded, stratified by type). % with 95% bootstrap CI. Δ = paired difference in answerable correctness vs `multihop-fixed.bm25.k8.qwen2.5-14b`, exact McNemar.

| config | correct (answerable) | abstain on null | false abstain | cited passage has evidence | evidence facts cited | evidence facts in context | p50 s | p95 s | prompt tok | Δ correct |
|---|---|---|---|---|---|---|---|---|---|---|
| `majority` | 46.5 [40.9, 52.2] | — | — | — | — | — | 0.0 | 0.0 | 0 | -27.6 (120↔37, p=<0.001) |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 74.1 [69.1, 78.7] | 84.0 [76.0, 91.0] | 10.0 [6.6, 13.3] | 42.5 [38.6, 46.6] | 39.7 [36.0, 43.4] | 54.0 [50.3, 57.7] | 15.6 | 17.9 | 2590 | — |
| `multihop-fixed.bm25.k4.qwen2.5-14b` | 62.5 [57.1, 67.8] | 93.0 [88.0, 98.0] | 22.9 [18.3, 27.6] | 41.8 [37.7, 45.9] | 35.9 [32.4, 39.3] | 41.4 [37.8, 45.1] | 8.6 | 16.1 | 1413 | -11.6 (45↔10, p=<0.001) |
| `multihop-fixed.bm25.k16.qwen2.5-14b` | 79.7 [75.1, 84.1] | 78.0 [69.0, 86.0] | 4.7 [2.3, 7.0] | 40.5 [36.9, 44.1] | 42.9 [39.2, 46.5] | 66.3 [62.8, 69.8] | 29.1 | 33.7 | 4952 | +5.6 (11↔28, p=0.009) |
| `multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b` | 79.4 [74.8, 83.7] | 84.0 [76.0, 91.0] | 6.3 [3.7, 9.3] | 47.2 [43.3, 51.1] | 47.1 [43.3, 50.9] | 59.9 [56.2, 63.6] | 19.0 | 30.1 | 2592 | +5.3 (15↔31, p=0.026) |
| `multihop-structure.bm25.k12.qwen2.5-14b` | 74.8 [69.8, 79.4] | 87.0 [80.0, 93.0] | 7.0 [4.3, 10.0] | 43.6 [39.9, 47.4] | 45.4 [41.7, 49.2] | 61.1 [57.5, 64.6] | 18.8 | 23.2 | 2914 | +0.7 (18↔20, p=0.871) |

Correct by query type (null = abstained):

| config | comparison_query | inference_query | temporal_query | null_query |
|---|---|---|---|---|
| `majority` | 59.6 | 34.9 | 43.6 | 0.0 |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 64.9 | 91.7 | 62.8 | 84.0 |
| `multihop-fixed.bm25.k4.qwen2.5-14b` | 57.0 | 77.1 | 50.0 | 93.0 |
| `multihop-fixed.bm25.k16.qwen2.5-14b` | 72.8 | 95.4 | 67.9 | 78.0 |
| `multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b` | 71.1 | 92.7 | 73.1 | 84.0 |
| `multihop-structure.bm25.k12.qwen2.5-14b` | 68.4 | 88.1 | 65.4 | 87.0 |
