Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.vector` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.vector` | 0.427 [0.413, 0.440] | 0.156 [0.141, 0.171] | 0.398 [0.382, 0.413] | 0.321 [0.309, 0.332] | 0.389 [0.375, 0.402] | 31 | — |
| `multihop-fixed+embgemma.vector` | 0.501 [0.487, 0.514] | 0.215 [0.198, 0.232] | 0.483 [0.467, 0.499] | 0.386 [0.375, 0.397] | 0.455 [0.442, 0.468] | 91 | +0.074 [+0.062, +0.086] p=<0.001; all@10 92↔225 p=<0.001 |
| `multihop-fixed.hybrid` | 0.554 [0.540, 0.567] | 0.271 [0.252, 0.290] | 0.550 [0.533, 0.566] | 0.441 [0.429, 0.453] | 0.504 [0.490, 0.518] | 30 | +0.127 [+0.116, +0.137] p=<0.001; all@10 25↔284 p=<0.001 |
| `multihop-fixed+embgemma.hybrid` | 0.584 [0.571, 0.598] | 0.302 [0.283, 0.321] | 0.574 [0.558, 0.591] | 0.467 [0.456, 0.479] | 0.543 [0.529, 0.556] | 29 | +0.158 [+0.145, +0.170] p=<0.001; all@10 48↔377 p=<0.001 |
| `multihop-fixed.bm25` | 0.584 [0.570, 0.597] | 0.301 [0.282, 0.321] | 0.605 [0.589, 0.622] | 0.485 [0.472, 0.497] | 0.540 [0.527, 0.554] | 23 | +0.157 [+0.144, +0.170] p=<0.001; all@10 76↔403 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.vector` | 0.510 | 0.311 | 0.467 |
| `multihop-fixed+embgemma.vector` | 0.597 | 0.425 | 0.465 |
| `multihop-fixed.hybrid` | 0.668 | 0.440 | 0.545 |
| `multihop-fixed+embgemma.hybrid` | 0.697 | 0.503 | 0.533 |
| `multihop-fixed.bm25` | 0.693 | 0.500 | 0.541 |
