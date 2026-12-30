Queries: 600 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25+meta-outlet+split-outlet` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.654 [0.628, 0.679] | 0.373 [0.335, 0.412] | 0.641 [0.610, 0.671] | 0.545 [0.521, 0.569] | 0.614 [0.587, 0.640] | 35 | — |
| `multihop-fixed.bm25+meta-outlet+split-llm.s600` | 0.685 [0.660, 0.710] | 0.412 [0.373, 0.452] | 0.631 [0.601, 0.661] | 0.566 [0.542, 0.591] | 0.655 [0.629, 0.681] | 2494 | +0.031 [+0.010, +0.052] p=0.004; all@10 32↔55 p=0.018 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.777 | 0.542 | 0.606 |
| `multihop-fixed.bm25+meta-outlet+split-llm.s600` | 0.816 | 0.565 | 0.635 |
