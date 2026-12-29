"""In-memory token bucket per client key (single-process deployments)."""
from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass
class _Bucket:
    tokens: float
    updated: float


class RateLimiter:
    def __init__(self, rate_per_min: float, burst: int,
                 clock=time.monotonic):
        self.rate = rate_per_min / 60.0
        self.burst = burst
        self.clock = clock
        self._b: dict[str, _Bucket] = {}

    def allow(self, key: str) -> tuple[bool, float]:
        """(allowed, seconds until the next token)."""
        now = self.clock()
        b = self._b.get(key)
        if b is None:
            b = self._b[key] = _Bucket(self.burst, now)
        b.tokens = min(self.burst, b.tokens + (now - b.updated) * self.rate)
        b.updated = now
        if b.tokens >= 1:
            b.tokens -= 1
            return True, 0.0
        return False, (1 - b.tokens) / self.rate
