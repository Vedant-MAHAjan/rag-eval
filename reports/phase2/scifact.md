Queries: 300 (scifact). Mean with 95% bootstrap CI; delta vs `scifact-fixed.bm25` is a paired bootstrap on the first metric column.

| config | ndcg@10 | recall@10 | mrr@10 | ms p50 | Δ vs ref |
|---|---|---|---|---|---|
| `scifact-fixed.bm25` | 0.655 [0.608, 0.700] | 0.782 [0.735, 0.826] | 0.623 [0.574, 0.671] | 7 | — |
| `scifact-fixed.vector` | 0.696 [0.652, 0.737] | 0.837 [0.795, 0.876] | 0.659 [0.612, 0.705] | 33 | +0.041 [+0.005, +0.077] p=0.024 |
| `scifact-fixed.hybrid` | 0.719 [0.676, 0.759] | 0.860 [0.821, 0.897] | 0.684 [0.637, 0.729] | 13 | +0.064 [+0.041, +0.088] p=<0.001 |
| `scifact-fixed.hybrid+rr-minilm` | 0.699 [0.653, 0.741] | 0.823 [0.780, 0.864] | 0.668 [0.620, 0.714] | 128 | +0.044 [+0.013, +0.075] p=0.006 |
| `scifact-fixed.hybrid+rr-bge` | 0.729 [0.686, 0.771] | 0.847 [0.805, 0.886] | 0.700 [0.652, 0.746] | 2571 | +0.075 [+0.042, +0.108] p=<0.001 |
