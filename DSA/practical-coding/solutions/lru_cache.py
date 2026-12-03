"""Drill 2 — LRU cache that grows into a production cache.

Level 1: get / put with capacity in entries, O(1) both
Level 2: per-entry TTL with an injected clock
Level 3: capacity in bytes (each entry has a size), evict until it fits
Level 4: thread safety + hit/miss/eviction stats

Design notes
- OrderedDict gives O(1) move_to_end / popitem(last=False). In an interview,
  offer to hand-roll the doubly linked list if asked. Same complexity.
- Expired entries are removed lazily on access and opportunistically during
  eviction. A background sweeper is the follow-up answer for memory pressure.
- One coarse lock. Say why: every get mutates recency order, so a
  reader-writer lock buys nothing. Sharding by key hash is the scale-out answer.
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from dataclasses import dataclass
from typing import Callable, Generic, Hashable, Optional, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")


@dataclass
class _Entry(Generic[V]):
    value: V
    size: int
    expires_at: Optional[float]


@dataclass
class CacheStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    expirations: int = 0


class LRUCache(Generic[K, V]):
    def __init__(
        self,
        max_bytes: int,
        clock: Callable[[], float] | None = None,
    ) -> None:
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        self._max = max_bytes
        self._used = 0
        self._clock = clock or (lambda: 0.0)
        self._items: OrderedDict[K, _Entry[V]] = OrderedDict()
        self._lock = threading.Lock()
        self.stats = CacheStats()

    def _expired(self, e: _Entry[V]) -> bool:
        return e.expires_at is not None and e.expires_at <= self._clock()

    def _remove(self, key: K) -> None:
        e = self._items.pop(key)
        self._used -= e.size

    def get(self, key: K) -> Optional[V]:
        with self._lock:
            e = self._items.get(key)
            if e is None:
                self.stats.misses += 1
                return None
            if self._expired(e):
                self._remove(key)
                self.stats.expirations += 1
                self.stats.misses += 1
                return None
            self._items.move_to_end(key)
            self.stats.hits += 1
            return e.value

    def put(self, key: K, value: V, size: int = 1, ttl: Optional[float] = None) -> None:
        if size <= 0:
            raise ValueError("size must be positive")
        if size > self._max:
            raise ValueError("entry larger than cache capacity")
        with self._lock:
            if key in self._items:
                self._remove(key)
            expires = None if ttl is None else self._clock() + ttl
            self._items[key] = _Entry(value, size, expires)
            self._used += size
            self._evict_until_fits()

    def _evict_until_fits(self) -> None:
        if self._used <= self._max:
            return
        # first drop anything already expired, cheapest correct win
        for k in [k for k, e in self._items.items() if self._expired(e)]:
            self._remove(k)
            self.stats.expirations += 1
        while self._used > self._max:
            k, e = self._items.popitem(last=False)
            self._used -= e.size
            self.stats.evictions += 1

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    @property
    def used_bytes(self) -> int:
        return self._used
