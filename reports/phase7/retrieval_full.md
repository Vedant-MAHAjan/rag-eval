Queries: 2255 (multihop). Mean with 95% bootstrap CI; delta vs `multihop-fixed.bm25` is a paired bootstrap on the first metric column, McNemar on `all@10`.

| config | recall@10 | all@10 | mrr@10 | ndcg@10 | recall@2048tok | ms p50 | Δ vs ref |
|---|---|---|---|---|---|---|---|
| `multihop-fixed.bm25` | 0.584 [0.570, 0.597] | 0.301 [0.282, 0.321] | 0.605 [0.589, 0.622] | 0.485 [0.472, 0.497] | 0.540 [0.527, 0.554] | 23 | — |
| `multihop-fixed.bm25+meta-outlet` | 0.622 [0.609, 0.635] | 0.331 [0.312, 0.351] | 0.636 [0.620, 0.652] | 0.516 [0.504, 0.528] | 0.580 [0.566, 0.592] | 22 | +0.038 [+0.033, +0.045] p=<0.001; all@10 7↔75 p=<0.001 |
| `multihop-fixed.bm25+meta-outlet+date` | 0.635 [0.623, 0.648] | 0.345 [0.325, 0.364] | 0.642 [0.626, 0.658] | 0.523 [0.512, 0.535] | 0.592 [0.579, 0.605] | 21 | +0.052 [+0.044, +0.059] p=<0.001; all@10 13↔111 p=<0.001 |
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.657 [0.644, 0.670] | 0.369 [0.349, 0.389] | 0.639 [0.624, 0.654] | 0.543 [0.531, 0.555] | 0.617 [0.604, 0.630] | 35 | +0.073 [+0.064, +0.082] p=<0.001; all@10 36↔189 p=<0.001 |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet` | 0.666 [0.653, 0.679] | 0.379 [0.360, 0.399] | 0.644 [0.629, 0.659] | 0.550 [0.538, 0.562] | 0.625 [0.612, 0.638] | 39 | +0.082 [+0.073, +0.092] p=<0.001; all@10 36↔212 p=<0.001 |
| `multihop-fixed.hybrid` | 0.554 [0.540, 0.567] | 0.271 [0.252, 0.290] | 0.550 [0.533, 0.566] | 0.441 [0.429, 0.453] | 0.504 [0.490, 0.518] | 30 | -0.030 [-0.040, -0.021] p=<0.001; all@10 190↔122 p=<0.001 |
| `multihop-fixed.hybrid+meta-outlet` | 0.597 [0.583, 0.611] | 0.313 [0.294, 0.333] | 0.582 [0.565, 0.598] | 0.476 [0.464, 0.488] | 0.546 [0.533, 0.560] | 31 | +0.013 [+0.002, +0.024] p=0.020; all@10 165↔192 p=0.169 |

recall@10 by query type:

| config | comparison_query | inference_query | temporal_query |
|---|---|---|---|
| `multihop-fixed.bm25` | 0.693 | 0.500 | 0.541 |
| `multihop-fixed.bm25+meta-outlet` | 0.731 | 0.522 | 0.604 |
| `multihop-fixed.bm25+meta-outlet+date` | 0.731 | 0.522 | 0.654 |
| `multihop-fixed.bm25+meta-outlet+split-outlet` | 0.778 | 0.550 | 0.629 |
| `multihop-fixed.bm25+meta-outlet+date+split-outlet` | 0.778 | 0.550 | 0.664 |
| `multihop-fixed.hybrid` | 0.668 | 0.440 | 0.545 |
| `multihop-fixed.hybrid+meta-outlet` | 0.708 | 0.475 | 0.605 |
