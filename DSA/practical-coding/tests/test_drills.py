"""Tests for all six drills. Run from DSA/practical-coding:  python -m pytest -q"""
import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))

from bank import Bank  # noqa: E402
from crawler import crawl  # noqa: E402
from kv_store import KVStore, TransactionError  # noqa: E402
from lru_cache import LRUCache  # noqa: E402
from rate_limiter import (  # noqa: E402
    CompositeLimiter,
    FixedWindowLimiter,
    SlidingWindowLogLimiter,
    TokenBucketLimiter,
)
from task_scheduler import CycleError, Task, run_all, topo_order  # noqa: E402


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


# ---------------- Drill 1: KV store ----------------
def test_kv_basic_and_count():
    kv = KVStore()
    kv.set("a", "x"); kv.set("b", "x"); kv.set("c", "y")
    assert kv.get("a") == "x" and kv.count("x") == 2
    kv.set("a", "y")
    assert kv.count("x") == 1 and kv.count("y") == 2
    assert kv.delete("a") is True and kv.delete("a") is False
    assert kv.get("a") is None


def test_kv_ttl():
    c = Clock(); kv = KVStore(c)
    kv.set("k", "v", ttl=10)
    c.t = 9.9; assert kv.get("k") == "v"
    c.t = 10; assert kv.get("k") is None and kv.count("v") == 0


def test_kv_nested_transactions():
    kv = KVStore()
    kv.set("a", "1")
    kv.begin(); kv.set("a", "2")
    kv.begin(); kv.delete("a"); assert kv.get("a") is None
    kv.rollback(); assert kv.get("a") == "2"
    kv.begin(); kv.set("b", "3"); kv.commit()   # into outer txn
    assert kv.count("3") == 1
    kv.commit()
    assert kv.get("a") == "2" and kv.get("b") == "3" and kv.count("2") == 1
    with pytest.raises(TransactionError):
        kv.commit()


def test_kv_scan_prefix_including_txn_view():
    kv = KVStore()
    for k in ["user:2", "user:1", "order:1", "user:10"]:
        kv.set(k, "v")
    assert kv.scan("user:") == ["user:1", "user:10", "user:2"]
    kv.begin(); kv.delete("user:1"); kv.set("user:3", "v")
    assert kv.scan("user:") == ["user:10", "user:2", "user:3"]
    kv.rollback()
    assert kv.scan("user:") == ["user:1", "user:10", "user:2"]


# ---------------- Drill 2: LRU cache ----------------
def test_lru_eviction_order_and_recency():
    cache = LRUCache(max_bytes=2)
    cache.put("a", 1); cache.put("b", 2)
    assert cache.get("a") == 1           # a is now most recent
    cache.put("c", 3)                    # evicts b
    assert cache.get("b") is None and cache.get("a") == 1 and cache.get("c") == 3
    assert cache.stats.evictions == 1


def test_lru_bytes_and_ttl():
    c = Clock(); cache = LRUCache(max_bytes=10, clock=c)
    cache.put("big", "x", size=6, ttl=5)
    cache.put("small", "y", size=3)
    c.t = 6
    cache.put("mid", "z", size=6)        # expired 'big' is dropped first, no LRU eviction
    assert cache.get("small") == "y" and cache.stats.evictions == 0
    assert cache.used_bytes == 9
    with pytest.raises(ValueError):
        cache.put("huge", 1, size=11)


def test_lru_thread_safety_smoke():
    import threading
    cache = LRUCache(max_bytes=50)
    def hammer(base):
        for i in range(2000):
            cache.put((base, i % 70), i)
            cache.get((base, (i * 7) % 70))
    ts = [threading.Thread(target=hammer, args=(b,)) for b in range(4)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert len(cache) <= 50 and cache.used_bytes == len(cache)


# ---------------- Drill 3: rate limiters ----------------
def test_fixed_window():
    rl = FixedWindowLimiter(limit=2, window=10)
    assert [rl.try_acquire("u", t) for t in (0, 1, 2)] == [True, True, False]
    assert rl.try_acquire("u", 10) is True


def test_sliding_log_is_exact_at_boundary():
    rl = SlidingWindowLogLimiter(limit=2, window=10)
    assert rl.try_acquire("u", 9) and rl.try_acquire("u", 9.5)
    assert rl.try_acquire("u", 10) is False   # fixed window would wrongly allow
    assert rl.try_acquire("u", 19.1) is True


def test_token_bucket_burst_then_refill():
    rl = TokenBucketLimiter(capacity=3, refill_per_sec=1)
    assert all(rl.try_acquire("u", 0) for _ in range(3))
    assert rl.try_acquire("u", 0) is False
    assert rl.try_acquire("u", 1) is True and rl.try_acquire("u", 1) is False


def test_composite_refunds_passed_tiers():
    per_sec = TokenBucketLimiter(capacity=5, refill_per_sec=0)
    per_min = FixedWindowLimiter(limit=1, window=60)
    rl = CompositeLimiter(per_sec, per_min)
    assert rl.try_acquire("u", 0) is True
    assert rl.try_acquire("u", 1) is False
    # the rejected call must not have spent a token from the first tier
    assert per_sec._buckets["u"].tokens == 4


# ---------------- Drill 4: bank ----------------
def test_bank_levels_1_and_2():
    b = Bank()
    assert b.create_account(1, "a") and b.create_account(2, "b") and b.create_account(3, "c")
    assert not b.create_account(4, "a")
    assert b.deposit(5, "a", 100) == 100
    assert b.transfer(6, "a", "b", 30) == 70
    assert b.transfer(7, "a", "b", 1000) is None
    b.deposit(8, "c", 50); b.transfer(9, "c", "a", 30)
    assert b.top_spenders(10, 2) == [("a", 30), ("c", 30)]


def test_bank_scheduled_payments_and_cancel():
    b = Bank()
    b.create_account(1, "a"); b.deposit(2, "a", 100)
    p1 = b.schedule_payment(3, "a", 40, delay=10)   # due 13
    p2 = b.schedule_payment(4, "a", 70, delay=9)    # due 13, created later
    assert b.cancel_payment(5, "a", p2) is True
    assert b.cancel_payment(6, "a", p2) is False
    assert b.deposit(13, "a", 0) is None            # invalid op still advances time
    assert b.top_spenders(13, 1) == [("a", 40)]
    assert p1 not in b._payments


def test_bank_merge_and_history():
    b = Bank()
    b.create_account(1, "a"); b.create_account(1, "b")
    b.deposit(2, "a", 10); b.deposit(3, "b", 20)
    b.schedule_payment(4, "b", 5, delay=10)
    assert b.merge_accounts(5, "a", "b")
    assert b.deposit(6, "a", 0) is None
    assert b.get_balance(7, "a", 6) == 30
    assert b.get_balance(7, "a", 2) == 10
    assert b.get_balance(7, "b", 4) == 20
    assert b.get_balance(7, "b", 5) is None          # b no longer exists from merge time
    b.deposit(14, "a", 1)                            # b's payment now runs on a at t=14
    assert b.get_balance(15, "a", 14) == 26


# ---------------- Drill 5: crawler ----------------
GRAPH = {
    "https://x.com": ["/a", "/b", "https://other.com/z", "/a#frag"],
    "https://x.com/a": ["/c", "/"],
    "https://x.com/b": ["/c", "/d"],
    "https://x.com/c": [],
    "https://x.com/d": ["/boom"],
}


def make_fetch(delay=0.01):
    async def fetch(url):
        await asyncio.sleep(delay)
        if url.endswith("/boom"):
            raise ConnectionError("503")
        return GRAPH.get(url, [])
    return fetch


def test_crawler_dedup_same_host_and_failures():
    r = asyncio.run(crawl("https://x.com/", make_fetch(), max_concurrency=4))
    assert sorted(r.visited) == sorted(
        ["https://x.com", "https://x.com/a", "https://x.com/b",
         "https://x.com/c", "https://x.com/d", "https://x.com/boom"])
    assert "https://x.com/boom" in r.failed


def test_crawler_depth_and_per_host_limit():
    r = asyncio.run(crawl("https://x.com", make_fetch(), max_depth=1,
                          max_concurrency=8, per_host_limit=2))
    assert set(r.visited) == {"https://x.com", "https://x.com/a", "https://x.com/b"}
    assert r.peak_concurrency <= 2


# ---------------- Drill 6: task scheduler ----------------
def noop():
    async def f():
        await asyncio.sleep(0)
    return f


def test_topo_order_priority_and_cycle():
    tasks = {
        "build": Task("build", noop()),
        "lint": Task("lint", noop(), priority=5),
        "test": Task("test", noop(), deps=["build"]),
        "deploy": Task("deploy", noop(), deps=["test", "lint"]),
    }
    assert topo_order(tasks) == ["lint", "build", "test", "deploy"]
    tasks["build"].deps = ["deploy"]
    with pytest.raises(CycleError) as e:
        topo_order(tasks)
    assert e.value.nodes == {"build", "test", "deploy"}


def test_run_all_retries_and_skips_downstream():
    calls = {"flaky": 0}

    async def flaky():
        calls["flaky"] += 1
        if calls["flaky"] < 3:
            raise RuntimeError("transient")

    async def broken():
        raise RuntimeError("permanent")

    tasks = [
        Task("a", noop()),
        Task("flaky", flaky, deps=["a"], max_attempts=3),
        Task("broken", broken, deps=["a"], max_attempts=2),
        Task("after_broken", noop(), deps=["broken"]),
        Task("final", noop(), deps=["flaky", "after_broken"]),
    ]
    r = asyncio.run(run_all(tasks, workers=2))
    assert r.succeeded == {"a", "flaky"}
    assert set(r.failed) == {"broken"} and r.attempts["broken"] == 2
    assert r.skipped == {"after_broken", "final"}
    assert r.attempts["flaky"] == 3


def test_run_all_respects_worker_limit():
    running = {"now": 0, "peak": 0}

    def tracked():
        async def f():
            running["now"] += 1
            running["peak"] = max(running["peak"], running["now"])
            await asyncio.sleep(0.01)
            running["now"] -= 1
        return f

    asyncio.run(run_all([Task(f"t{i}", tracked()) for i in range(8)], workers=3))
    assert running["peak"] == 3
