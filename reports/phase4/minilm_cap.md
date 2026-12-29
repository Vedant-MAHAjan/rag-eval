Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.hybrid+rr-minilm` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.hybrid+rr-minilm` | 0.455 [0.444, 0.467] | 0.130 [0.116, 0.144] | 0.561 [0.545, 0.578] | 0.393 [0.383, 0.404] | 0.416 [0.405, 0.428] | 156 | — |
| `multihop-fixed.hybrid+rr-minilm+cap2` | 0.446 [0.433, 0.460] | 0.166 [0.150, 0.181] | 0.548 [0.531, 0.565] | 0.391 [0.379, 0.403] | 0.418 [0.405, 0.431] | 42 | -0.009 [-0.019, +0.000] p=0.057; all@10 77↔158 p=<0.001 |
| `multihop-fixed.hybrid` | 0.554 [0.540, 0.567] | 0.271 [0.252, 0.290] | 0.550 [0.533, 0.566] | 0.441 [0.429, 0.453] | 0.504 [0.490, 0.518] | 30 | +0.098 [+0.086, +0.110] p=<0.001; all@10 84↔402 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.hybrid+rr-minilm` | 0.540 | 0.362 | 0.461 |
| `multihop-fixed.hybrid+rr-minilm+cap2` | 0.542 | 0.358 | 0.428 |
| `multihop-fixed.hybrid` | 0.668 | 0.440 | 0.545 |
