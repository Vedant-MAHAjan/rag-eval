Queries: 600 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.hybrid+rr-bge.s600` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge.s600` | 0.656 [0.630, 0.682] | 0.402 [0.363, 0.442] | 0.665 [0.634, 0.696] | 0.554 [0.530, 0.579] | 0.612 [0.585, 0.639] | 2759 | — |
| `multihop-fixed.bm25` | 0.573 [0.547, 0.600] | 0.298 [0.262, 0.335] | 0.609 [0.577, 0.641] | 0.483 [0.459, 0.507] | 0.528 [0.501, 0.555] | 23 | -0.083 [-0.103, -0.062] p=<0.001; all@10 79↔17 p=<0.001 |
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.654 [0.628, 0.679] | 0.373 [0.335, 0.412] | 0.641 [0.610, 0.671] | 0.545 [0.521, 0.569] | 0.614 [0.587, 0.640] | 35 | -0.002 [-0.023, +0.019] p=0.840; all@10 59↔42 p=0.111 |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet` | 0.671 [0.646, 0.696] | 0.388 [0.350, 0.428] | 0.647 [0.617, 0.677] | 0.555 [0.531, 0.578] | 0.629 [0.604, 0.655] | 39 | +0.015 [-0.007, +0.038] p=0.173; all@10 58↔50 p=0.501 |
| `multihop-fixed.bm25+meta-outlet+split-llm.s600` | 0.685 [0.660, 0.710] | 0.412 [0.373, 0.452] | 0.631 [0.601, 0.661] | 0.566 [0.542, 0.591] | 0.655 [0.629, 0.681] | 2494 | +0.029 [+0.005, +0.053] p=0.017; all@10 50↔56 p=0.627 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet.s600` | 0.686 [0.660, 0.712] | 0.433 [0.393, 0.473] | 0.680 [0.650, 0.710] | 0.575 [0.552, 0.599] | 0.639 [0.613, 0.666] | 520 | +0.030 [+0.020, +0.041] p=<0.001; all@10 1↔20 p=<0.001 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-outlet.s600` | 0.707 [0.682, 0.731] | 0.445 [0.405, 0.487] | 0.678 [0.649, 0.707] | 0.597 [0.573, 0.621] | 0.667 [0.641, 0.692] | 761 | +0.051 [+0.035, +0.067] p=<0.001; all@10 17↔43 p=0.001 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+date+split-outlet.s600` | 0.709 [0.684, 0.734] | 0.448 [0.408, 0.488] | 0.678 [0.649, 0.707] | 0.598 [0.574, 0.623] | 0.668 [0.642, 0.694] | 69 | +0.053 [+0.037, +0.069] p=<0.001; all@10 17↔45 p=<0.001 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.s600` | 0.717 [0.693, 0.741] | 0.455 [0.415, 0.495] | 0.679 [0.651, 0.707] | 0.606 [0.582, 0.629] | 0.687 [0.662, 0.711] | 2488 | +0.061 [+0.039, +0.084] p=<0.001; all@10 39↔71 p=0.003 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge.s600` | 0.794 | 0.572 | 0.546 |
| `multihop-fixed.bm25` | 0.685 | 0.487 | 0.510 |
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.777 | 0.542 | 0.606 |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet` | 0.777 | 0.542 | 0.675 |
| `multihop-fixed.bm25+meta-outlet+split-llm.s600` | 0.816 | 0.565 | 0.635 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet.s600` | 0.828 | 0.592 | 0.584 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-outlet.s600` | 0.831 | 0.628 | 0.612 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+date+split-outlet.s600` | 0.831 | 0.628 | 0.621 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.s600` | 0.851 | 0.602 | 0.657 |
