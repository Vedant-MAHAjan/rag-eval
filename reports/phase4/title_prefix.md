Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25` | 0.584 [0.570, 0.597] | 0.301 [0.282, 0.321] | 0.605 [0.589, 0.622] | 0.485 [0.472, 0.497] | 0.540 [0.527, 0.554] | 23 | — |
| `multihop-fixed+noprefix.bm25` | 0.538 [0.524, 0.552] | 0.260 [0.242, 0.278] | 0.558 [0.541, 0.575] | 0.446 [0.433, 0.459] | 0.501 [0.487, 0.515] | 20 | -0.046 [-0.055, -0.038] p=<0.001; all@10 153↔60 p=<0.001 |
| `multihop-fixed.vector` | 0.427 [0.413, 0.440] | 0.156 [0.141, 0.171] | 0.398 [0.382, 0.413] | 0.321 [0.309, 0.332] | 0.389 [0.375, 0.402] | 31 | -0.157 [-0.170, -0.144] p=<0.001; all@10 403↔76 p=<0.001 |
| `multihop-fixed+noprefix.vector` | 0.466 [0.453, 0.480] | 0.189 [0.173, 0.206] | 0.476 [0.459, 0.492] | 0.369 [0.358, 0.381] | 0.424 [0.410, 0.437] | 3 | -0.118 [-0.131, -0.104] p=<0.001; all@10 377↔125 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25` | 0.693 | 0.500 | 0.541 |
| `multihop-fixed+noprefix.bm25` | 0.638 | 0.484 | 0.465 |
| `multihop-fixed.vector` | 0.510 | 0.311 | 0.467 |
| `multihop-fixed+noprefix.vector` | 0.558 | 0.347 | 0.498 |
