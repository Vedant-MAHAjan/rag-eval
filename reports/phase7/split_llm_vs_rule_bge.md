Queries: 600 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.hybrid+rr-bge+meta-outlet+split-outlet.s600` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-outlet.s600` | 0.707 [0.682, 0.731] | 0.445 [0.405, 0.487] | 0.678 [0.649, 0.707] | 0.597 [0.573, 0.621] | 0.667 [0.641, 0.692] | 761 | — |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.s600` | 0.717 [0.693, 0.741] | 0.455 [0.415, 0.495] | 0.679 [0.651, 0.707] | 0.606 [0.582, 0.629] | 0.687 [0.662, 0.711] | 2488 | +0.010 [-0.012, +0.033] p=0.359; all@10 51↔57 p=0.631 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+date+split-outlet.s600` | 0.709 [0.684, 0.734] | 0.448 [0.408, 0.488] | 0.678 [0.649, 0.707] | 0.598 [0.574, 0.623] | 0.668 [0.642, 0.694] | 69 | +0.002 [+0.000, +0.005] p=0.119; all@10 0↔2 p=0.500 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-outlet.s600` | 0.831 | 0.628 | 0.612 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+split-llm.s600` | 0.851 | 0.602 | 0.657 |
| `multihop-fixed.hybrid+rr-bge+meta-outlet+date+split-outlet.s600` | 0.831 | 0.628 | 0.621 |
