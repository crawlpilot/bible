"""Drill 4 — Banking system (timestamped operations, growing requirements).

Level 1: create_account, deposit, transfer. Return balances or None on failure.
Level 2: top_spenders(n): accounts ranked by total outgoing, ties by id
Level 3: schedule_payment(at, delay) with cancel; due payments run before any
         operation at a later-or-equal timestamp, in (due_time, creation order)
Level 4: merge_accounts(a, b) and get_balance(acct, at_time) history queries

Design notes
- Every public call takes `ts` and first runs `_process_due(ts)`. Time only
  moves forward. Asserting that catches test-harness bugs early.
- Scheduled payments live in a heap keyed (due, seq) so ordering is stable.
- Balance history is an append-only list of (ts, balance) per account, and
  `get_balance(at)` is a bisect. That makes Level 4 O(log n), not a replay.
- Merge: b's balance, outgoing total and pending payments move to a; b's
  history is kept so historical queries on b still work up to the merge.
"""
from __future__ import annotations

import heapq
from bisect import bisect_right
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class _Account:
    balance: int = 0
    outgoing: int = 0
    history: list[tuple[int, int]] = field(default_factory=list)
    merged_into: Optional[str] = None
    merged_at: Optional[int] = None


@dataclass(order=True)
class _Payment:
    due: int
    seq: int
    pid: str = field(compare=False)
    account: str = field(compare=False)
    amount: int = field(compare=False)


class Bank:
    def __init__(self) -> None:
        self._accounts: dict[str, _Account] = {}
        self._now = -1
        self._heap: list[_Payment] = []
        self._payments: dict[str, _Payment] = {}
        self._seq = 0

    # ---------- infrastructure ----------
    def _tick(self, ts: int) -> None:
        if ts < self._now:
            raise ValueError("timestamps must be non-decreasing")
        self._now = ts
        while self._heap and self._heap[0].due <= ts:
            p = heapq.heappop(self._heap)
            if self._payments.pop(p.pid, None) is None:
                continue  # cancelled
            acct = self._live(p.account)
            if acct and acct.balance >= p.amount:
                self._apply(acct, -p.amount, p.due, outgoing=True)

    def _live(self, aid: str) -> Optional[_Account]:
        a = self._accounts.get(aid)
        return a if a and a.merged_into is None else None

    def _apply(self, a: _Account, delta: int, ts: int, outgoing: bool = False) -> None:
        a.balance += delta
        if outgoing:
            a.outgoing += -delta
        a.history.append((ts, a.balance))

    # ---------- level 1 ----------
    def create_account(self, ts: int, aid: str) -> bool:
        self._tick(ts)
        if aid in self._accounts:
            return False
        self._accounts[aid] = _Account(history=[(ts, 0)])
        return True

    def deposit(self, ts: int, aid: str, amount: int) -> Optional[int]:
        self._tick(ts)
        a = self._live(aid)
        if a is None or amount <= 0:
            return None
        self._apply(a, amount, ts)
        return a.balance

    def transfer(self, ts: int, src: str, dst: str, amount: int) -> Optional[int]:
        self._tick(ts)
        s, d = self._live(src), self._live(dst)
        if s is None or d is None or src == dst or amount <= 0 or s.balance < amount:
            return None
        self._apply(s, -amount, ts, outgoing=True)
        self._apply(d, amount, ts)
        return s.balance

    # ---------- level 2 ----------
    def top_spenders(self, ts: int, n: int) -> list[tuple[str, int]]:
        self._tick(ts)
        live = [(aid, a.outgoing) for aid, a in self._accounts.items() if a.merged_into is None]
        return sorted(live, key=lambda x: (-x[1], x[0]))[:n]

    # ---------- level 3 ----------
    def schedule_payment(self, ts: int, aid: str, amount: int, delay: int) -> Optional[str]:
        self._tick(ts)
        if self._live(aid) is None or amount <= 0 or delay < 0:
            return None
        self._seq += 1
        p = _Payment(ts + delay, self._seq, f"payment{self._seq}", aid, amount)
        heapq.heappush(self._heap, p)
        self._payments[p.pid] = p
        return p.pid

    def cancel_payment(self, ts: int, aid: str, pid: str) -> bool:
        self._tick(ts)
        p = self._payments.get(pid)
        if p is None or p.account != aid:
            return False
        del self._payments[pid]  # lazy deletion from heap
        return True

    # ---------- level 4 ----------
    def merge_accounts(self, ts: int, keep: str, drop: str) -> bool:
        self._tick(ts)
        a, b = self._live(keep), self._live(drop)
        if a is None or b is None or keep == drop:
            return False
        self._apply(a, b.balance, ts)
        a.outgoing += b.outgoing
        for p in self._payments.values():
            if p.account == drop:
                p.account = keep
        b.merged_into, b.merged_at = keep, ts
        return True

    def get_balance(self, ts: int, aid: str, at: int) -> Optional[int]:
        self._tick(ts)
        a = self._accounts.get(aid)
        if a is None or at < a.history[0][0]:
            return None
        if a.merged_at is not None and at >= a.merged_at:
            return None
        i = bisect_right(a.history, (at, float("inf"))) - 1
        return a.history[i][1]
