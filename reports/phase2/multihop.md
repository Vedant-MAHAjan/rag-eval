Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25` | 0.584 [0.570, 0.597] | 0.301 [0.282, 0.321] | 0.605 [0.589, 0.622] | 0.485 [0.472, 0.497] | 0.540 [0.527, 0.554] | 23 | — |
| `multihop-fixed.pgfts` | 0.437 [0.423, 0.450] | 0.161 [0.146, 0.176] | 0.445 [0.429, 0.462] | 0.344 [0.333, 0.356] | 0.392 [0.379, 0.405] | 139 | -0.147 [-0.159, -0.135] p=<0.001; all@10 373↔57 p=<0.001 |
| `multihop-fixed.vector` | 0.427 [0.413, 0.440] | 0.156 [0.141, 0.171] | 0.398 [0.382, 0.413] | 0.321 [0.309, 0.332] | 0.389 [0.375, 0.402] | 31 | -0.157 [-0.170, -0.144] p=<0.001; all@10 403↔76 p=<0.001 |
| `multihop-fixed.hybrid` | 0.554 [0.540, 0.567] | 0.271 [0.252, 0.290] | 0.550 [0.533, 0.566] | 0.441 [0.429, 0.453] | 0.504 [0.490, 0.518] | 30 | -0.030 [-0.040, -0.021] p=<0.001; all@10 190↔122 p=<0.001 |
| `multihop-fixed.hybrid+rr-minilm` | 0.455 [0.444, 0.467] | 0.130 [0.116, 0.144] | 0.561 [0.545, 0.578] | 0.393 [0.383, 0.404] | 0.416 [0.405, 0.428] | 156 | -0.128 [-0.141, -0.116] p=<0.001; all@10 463↔77 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25` | 0.693 | 0.500 | 0.541 |
| `multihop-fixed.pgfts` | 0.525 | 0.345 | 0.437 |
| `multihop-fixed.vector` | 0.510 | 0.311 | 0.467 |
| `multihop-fixed.hybrid` | 0.668 | 0.440 | 0.545 |
| `multihop-fixed.hybrid+rr-minilm` | 0.540 | 0.362 | 0.461 |
