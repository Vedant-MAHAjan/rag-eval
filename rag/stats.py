"""Confidence intervals and paired significance tests."""
from __future__ import annotations

import math

import numpy as np


def bootstrap_ci(x, n: int = 10_000, alpha: float = 0.05, seed: int = 0):
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), (n, len(x)))].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(x.mean()), float(lo), float(hi)


def paired_bootstrap(a, b, n: int = 10_000, seed: int = 0) -> dict:
    """Mean of b - a with a 95% CI and a two-sided p-value (bootstrap of
    the paired differences, centred under the null)."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), (n, len(d)))
    boot = d[idx].mean(axis=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    centred = boot - d.mean()
    p = float((np.abs(centred) >= abs(d.mean())).mean())
    return {"diff": float(d.mean()), "lo": float(lo), "hi": float(hi),
            "p": max(p, 1.0 / n)}


def mcnemar(a, b) -> dict:
    """Exact McNemar on paired binary outcomes (a, b in {0, 1})."""
    a = np.asarray(a, dtype=bool)
    b = np.asarray(b, dtype=bool)
    only_a = int((a & ~b).sum())
    only_b = int((~a & b).sum())
    n = only_a + only_b
    if n == 0:
        return {"only_a": 0, "only_b": 0, "p": 1.0}
    k = min(only_a, only_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return {"only_a": only_a, "only_b": only_b, "p": min(1.0, 2 * tail)}
