Queries: 600 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25` | 0.573 [0.547, 0.600] | 0.298 [0.262, 0.335] | 0.609 [0.577, 0.641] | 0.483 [0.459, 0.507] | 0.528 [0.501, 0.555] | 23 | — |
| `multihop-fixed.hybrid` | 0.543 [0.515, 0.570] | 0.270 [0.235, 0.307] | 0.541 [0.509, 0.573] | 0.433 [0.409, 0.457] | 0.487 [0.459, 0.514] | 30 | -0.031 [-0.050, -0.011] p=0.003; all@10 49↔32 p=0.075 |
| `multihop-fixed.hybrid+rr-minilm` | 0.464 [0.441, 0.487] | 0.143 [0.117, 0.172] | 0.592 [0.560, 0.625] | 0.409 [0.388, 0.430] | 0.420 [0.398, 0.442] | 156 | -0.109 [-0.134, -0.084] p=<0.001; all@10 114↔21 p=<0.001 |
| `multihop-fixed.hybrid+rr-bge.s600` | 0.656 [0.630, 0.682] | 0.402 [0.363, 0.442] | 0.665 [0.634, 0.696] | 0.554 [0.530, 0.579] | 0.612 [0.585, 0.639] | 2759 | +0.083 [+0.062, +0.103] p=<0.001; all@10 17↔79 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25` | 0.685 | 0.487 | 0.510 |
| `multihop-fixed.hybrid` | 0.672 | 0.423 | 0.497 |
| `multihop-fixed.hybrid+rr-minilm` | 0.566 | 0.352 | 0.452 |
| `multihop-fixed.hybrid+rr-bge.s600` | 0.794 | 0.572 | 0.546 |
