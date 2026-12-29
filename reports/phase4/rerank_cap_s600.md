Queries: 600 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.hybrid+rr-bge.s600` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge.s600` | 0.656 [0.630, 0.682] | 0.402 [0.363, 0.442] | 0.665 [0.634, 0.696] | 0.554 [0.530, 0.579] | 0.612 [0.585, 0.639] | 2759 | — |
| `multihop-fixed.hybrid+rr-bge+cap2.s600` | 0.642 [0.615, 0.669] | 0.382 [0.343, 0.420] | 0.661 [0.630, 0.693] | 0.558 [0.532, 0.584] | 0.615 [0.588, 0.643] | 31 | -0.014 [-0.030, +0.002] p=0.086; all@10 31↔19 p=0.119 |
| `multihop-fixed.hybrid+rr-bge@20.s600` | 0.608 [0.581, 0.634] | 0.342 [0.305, 0.380] | 0.650 [0.618, 0.682] | 0.526 [0.501, 0.551] | 0.574 [0.547, 0.602] | 33 | -0.048 [-0.064, -0.033] p=<0.001; all@10 48↔12 p=<0.001 |
| `multihop-fixed.bm25` | 0.573 [0.547, 0.600] | 0.298 [0.262, 0.335] | 0.609 [0.577, 0.641] | 0.483 [0.459, 0.507] | 0.528 [0.501, 0.555] | 23 | -0.083 [-0.103, -0.062] p=<0.001; all@10 79↔17 p=<0.001 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge.s600` | 0.794 | 0.572 | 0.546 |
| `multihop-fixed.hybrid+rr-bge+cap2.s600` | 0.777 | 0.599 | 0.484 |
| `multihop-fixed.hybrid+rr-bge@20.s600` | 0.738 | 0.524 | 0.511 |
| `multihop-fixed.bm25` | 0.685 | 0.487 | 0.510 |
