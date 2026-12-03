"""Drill 3 — Rate limiter, from one algorithm to a pluggable multi-tier limiter.

Level 1: fixed window per key
Level 2: sliding window log per key (exact)
Level 3: token bucket per key (bursts + steady rate)
Level 4: compose limiters: a request passes only if every tier allows it,
         and a rejected request must not consume quota in tiers that passed.

Design notes
- Strategy pattern: every algorithm implements `try_acquire(key, now)` plus
  `refund(key, now)`, so Level 4 is a composition, not a rewrite.
- Time is passed in. Tests are deterministic and the same code runs under a
  distributed clock later.
- Memory: sliding log is O(limit) per key; token bucket is O(1) per key. That is
  the answer to "which would you deploy at 10M keys?".
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict, deque
from dataclasses import dataclass


class RateLimiter(ABC):
    @abstractmethod
    def try_acquire(self, key: str, now: float) -> bool: ...

    @abstractmethod
    def refund(self, key: str, now: float) -> None:
        """Undo the most recent successful acquire for key."""


class FixedWindowLimiter(RateLimiter):
    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self._counts: dict[str, tuple[int, int]] = {}  # key -> (window_id, count)

    def try_acquire(self, key: str, now: float) -> bool:
        wid = int(now // self.window)
        cur_wid, count = self._counts.get(key, (wid, 0))
        if cur_wid != wid:
            count = 0
        if count >= self.limit:
            self._counts[key] = (wid, count)
            return False
        self._counts[key] = (wid, count + 1)
        return True

    def refund(self, key: str, now: float) -> None:
        wid = int(now // self.window)
        cur_wid, count = self._counts.get(key, (wid, 0))
        if cur_wid == wid and count > 0:
            self._counts[key] = (wid, count - 1)


class SlidingWindowLogLimiter(RateLimiter):
    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self._log: dict[str, deque[float]] = defaultdict(deque)

    def try_acquire(self, key: str, now: float) -> bool:
        log = self._log[key]
        while log and log[0] <= now - self.window:
            log.popleft()
        if len(log) >= self.limit:
            return False
        log.append(now)
        return True

    def refund(self, key: str, now: float) -> None:
        if self._log[key]:
            self._log[key].pop()


@dataclass
class _Bucket:
    tokens: float
    updated: float


class TokenBucketLimiter(RateLimiter):
    def __init__(self, capacity: float, refill_per_sec: float) -> None:
        self.capacity, self.rate = capacity, refill_per_sec
        self._buckets: dict[str, _Bucket] = {}

    def _refill(self, key: str, now: float) -> _Bucket:
        b = self._buckets.get(key)
        if b is None:
            b = self._buckets[key] = _Bucket(self.capacity, now)
        elapsed = max(0.0, now - b.updated)
        b.tokens = min(self.capacity, b.tokens + elapsed * self.rate)
        b.updated = now
        return b

    def try_acquire(self, key: str, now: float) -> bool:
        b = self._refill(key, now)
        if b.tokens >= 1:
            b.tokens -= 1
            return True
        return False

    def refund(self, key: str, now: float) -> None:
        b = self._refill(key, now)
        b.tokens = min(self.capacity, b.tokens + 1)


class CompositeLimiter(RateLimiter):
    """All tiers must allow. On rejection, refund the tiers that already said yes."""

    def __init__(self, *tiers: RateLimiter) -> None:
        self.tiers = tiers

    def try_acquire(self, key: str, now: float) -> bool:
        passed: list[RateLimiter] = []
        for tier in self.tiers:
            if not tier.try_acquire(key, now):
                for p in passed:
                    p.refund(key, now)
                return False
            passed.append(tier)
        return True

    def refund(self, key: str, now: float) -> None:
        for tier in self.tiers:
            tier.refund(key, now)
