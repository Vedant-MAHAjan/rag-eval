Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25` | 0.584 [0.570, 0.597] | 0.301 [0.282, 0.321] | 0.605 [0.589, 0.622] | 0.485 [0.472, 0.497] | 0.540 [0.527, 0.554] | 23 | — |
| `multihop-fixed.bm25+cap2` | 0.561 [0.547, 0.575] | 0.287 [0.269, 0.306] | 0.600 [0.583, 0.617] | 0.481 [0.468, 0.494] | 0.536 [0.522, 0.550] | 20 | -0.023 [-0.031, -0.014] p=<0.001; all@10 132↔101 p=0.049 |
| `multihop-fixed.hybrid` | 0.554 [0.540, 0.567] | 0.271 [0.252, 0.290] | 0.550 [0.533, 0.566] | 0.441 [0.429, 0.453] | 0.504 [0.490, 0.518] | 30 | -0.030 [-0.040, -0.021] p=<0.001; all@10 190↔122 p=<0.001 |
| `multihop-fixed.hybrid+cap2` | 0.533 [0.519, 0.548] | 0.267 [0.249, 0.286] | 0.545 [0.528, 0.562] | 0.440 [0.427, 0.453] | 0.503 [0.488, 0.517] | 29 | -0.051 [-0.062, -0.039] p=<0.001; all@10 225↔149 p=<0.001 |
| `multihop-fixed.hybrid+w2` | 0.571 [0.557, 0.585] | 0.286 [0.268, 0.305] | 0.574 [0.557, 0.590] | 0.462 [0.450, 0.474] | 0.525 [0.511, 0.538] | 31 | -0.013 [-0.021, -0.004] p=0.002; all@10 137↔103 p=0.033 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25` | 0.693 | 0.500 | 0.541 |
| `multihop-fixed.bm25+cap2` | 0.665 | 0.503 | 0.491 |
| `multihop-fixed.hybrid` | 0.668 | 0.440 | 0.545 |
| `multihop-fixed.hybrid+cap2` | 0.636 | 0.461 | 0.483 |
| `multihop-fixed.hybrid+w2` | 0.685 | 0.466 | 0.550 |
