"""Drill 1 — In-memory key-value store.

Level 1: set / get / delete / count(value)
Level 2: TTL per key, driven by an injected clock (never time.time() directly)
Level 3: nested transactions: begin / commit / rollback
Level 4: scan(prefix) returning keys in sorted order

Design notes
- Transactions are a stack of write-sets. A write inside a transaction goes to
  the top layer only; reads walk the stack top-down, then the base store.
  Commit folds the top layer into the one below (or the base). Rollback drops it.
- A deletion inside a transaction is a tombstone (_DELETED) so it can shadow a
  base value without destroying it before commit.
- count(value) is kept O(1) on the base store via a reverse index. Inside a
  transaction we compute it from the merged view (O(n)); say this trade-off
  out loud in the interview.
"""
from __future__ import annotations

from bisect import bisect_left, insort
from collections import Counter
from typing import Callable, Optional

_DELETED = object()


class TransactionError(RuntimeError):
    pass


class KVStore:
    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or (lambda: 0.0)
        self._data: dict[str, str] = {}
        self._expiry: dict[str, float] = {}
        self._value_counts: Counter[str] = Counter()
        self._sorted_keys: list[str] = []
        # each layer maps key -> (value | _DELETED, expiry | None)
        self._txns: list[dict[str, tuple[object, Optional[float]]]] = []

    # ---------- base-store primitives ----------
    def _base_put(self, key: str, value: str, expiry: Optional[float]) -> None:
        if key in self._data:
            self._value_counts[self._data[key]] -= 1
        else:
            insort(self._sorted_keys, key)
        self._data[key] = value
        self._value_counts[value] += 1
        if expiry is None:
            self._expiry.pop(key, None)
        else:
            self._expiry[key] = expiry

    def _base_delete(self, key: str) -> None:
        if key not in self._data:
            return
        self._value_counts[self._data.pop(key)] -= 1
        self._expiry.pop(key, None)
        i = bisect_left(self._sorted_keys, key)
        del self._sorted_keys[i]

    def _purge_if_expired(self, key: str) -> None:
        exp = self._expiry.get(key)
        if exp is not None and exp <= self._clock():
            self._base_delete(key)

    # ---------- reads ----------
    def _lookup(self, key: str) -> Optional[str]:
        now = self._clock()
        for layer in reversed(self._txns):
            if key in layer:
                value, exp = layer[key]
                if value is _DELETED or (exp is not None and exp <= now):
                    return None
                return value  # type: ignore[return-value]
        self._purge_if_expired(key)
        return self._data.get(key)

    def get(self, key: str) -> Optional[str]:
        return self._lookup(key)

    def count(self, value: str) -> int:
        if not self._txns:
            for k in [k for k in self._expiry]:
                self._purge_if_expired(k)
            return self._value_counts[value]
        return sum(1 for k in self._visible_keys() if self._lookup(k) == value)

    def _visible_keys(self) -> set[str]:
        keys = set(self._data)
        for layer in self._txns:
            keys |= layer.keys()
        return {k for k in keys if self._lookup(k) is not None}

    def scan(self, prefix: str) -> list[str]:
        if self._txns:
            return sorted(k for k in self._visible_keys() if k.startswith(prefix))
        out = []
        i = bisect_left(self._sorted_keys, prefix)
        while i < len(self._sorted_keys) and self._sorted_keys[i].startswith(prefix):
            out.append(self._sorted_keys[i])
            i += 1
        return [k for k in out if self._lookup(k) is not None]

    # ---------- writes ----------
    def set(self, key: str, value: str, ttl: Optional[float] = None) -> None:
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        expiry = None if ttl is None else self._clock() + ttl
        if self._txns:
            self._txns[-1][key] = (value, expiry)
        else:
            self._base_put(key, value, expiry)

    def delete(self, key: str) -> bool:
        existed = self._lookup(key) is not None
        if self._txns:
            self._txns[-1][key] = (_DELETED, None)
        else:
            self._base_delete(key)
        return existed

    # ---------- transactions ----------
    def begin(self) -> None:
        self._txns.append({})

    def rollback(self) -> None:
        if not self._txns:
            raise TransactionError("no transaction")
        self._txns.pop()

    def commit(self) -> None:
        if not self._txns:
            raise TransactionError("no transaction")
        top = self._txns.pop()
        if self._txns:
            self._txns[-1].update(top)
            return
        for key, (value, exp) in top.items():
            if value is _DELETED:
                self._base_delete(key)
            else:
                self._base_put(key, value, exp)  # type: ignore[arg-type]
