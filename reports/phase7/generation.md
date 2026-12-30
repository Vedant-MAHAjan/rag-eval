Sample: 301 answerable + 100 null MultiHop-RAG queries (seeded, stratified by type). % with 95% bootstrap CI. Δ = paired difference in answerable correctness vs `multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b`, exact McNemar.

| config | correct (answerable) | abstain on null | false abstain | cited passage has evidence | evidence facts cited | evidence facts in context | p50 s | p95 s | prompt tok | Δ correct |
|---|---|---|---|---|---|---|---|---|---|---|
| `majority` | 46.5 [40.9, 52.2] | — | — | — | — | — | 0.0 | 0.0 | 0 | -32.9 (124↔25, p=<0.001) |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 74.1 [69.1, 78.7] | 84.0 [76.0, 91.0] | 10.0 [6.6, 13.3] | 42.5 [38.6, 46.6] | 39.7 [36.0, 43.4] | 54.0 [50.3, 57.7] | 15.6 | 17.9 | 2590 | -5.3 (31↔15, p=0.026) |
| `multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b` | 79.4 [74.8, 83.7] | 84.0 [76.0, 91.0] | 6.3 [3.7, 9.3] | 47.2 [43.3, 51.1] | 47.1 [43.3, 50.9] | 59.9 [56.2, 63.6] | 19.0 | 30.1 | 2592 | — |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.k8.qwen2.5-14b` | 81.4 [76.7, 85.7] | 86.0 [79.0, 92.0] | 1.3 [0.3, 2.7] | 49.4 [46.0, 52.9] | 53.7 [50.1, 57.4] | 70.3 [66.8, 73.7] | 23.3 | 27.7 | 2576 | +2.0 (19↔25, p=0.451) |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet.k8.qwen2.5-14b` | 81.7 [77.4, 86.0] | 88.0 [81.0, 94.0] | 3.0 [1.3, 5.0] | 44.5 [40.9, 48.2] | 46.9 [43.2, 50.6] | 63.5 [59.9, 67.2] | 16.8 | 20.5 | 2582 | +2.3 (14↔21, p=0.311) |

Correct by query type (null = abstained):

| config | comparison_query | inference_query | temporal_query | null_query |
|---|---|---|---|---|
| `majority` | 59.6 | 34.9 | 43.6 | 0.0 |
| `multihop-fixed.bm25.k8.qwen2.5-14b` | 64.9 | 91.7 | 62.8 | 84.0 |
| `multihop-fixed.hybrid+rr-bge.k8.qwen2.5-14b` | 71.1 | 92.7 | 73.1 | 84.0 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.k8.qwen2.5-14b` | 77.2 | 94.5 | 69.2 | 86.0 |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet.k8.qwen2.5-14b` | 79.8 | 91.7 | 70.5 | 88.0 |
