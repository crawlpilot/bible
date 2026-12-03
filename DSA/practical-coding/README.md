# Practical Coding Drills

Six multi-level problems in the style of "build a working component, then extend it as requirements arrive." Candidate reports describe this style for Anthropic's coding rounds. FAANG loops increasingly use it too (Stripe and Uber especially). It tests different muscles from LeetCode: clean decomposition, choosing data structures that survive the next requirement, testing as you go, and talking through trade-offs.

**Language:** Python, unlike the rest of `DSA/`, which uses Java. Python is the fastest language to write under time pressure and the most common choice for these rounds.

**Run the reference tests:**
```bash
cd DSA/practical-coding
python -m pytest -q
```

---

## How to drill

1. **Don't open `solutions/` first.** Read the levels below, start a 90-minute timer, and write your own version in a scratch file.
2. Reveal **one level at a time**. Interviewers hand out the next level only when the current one works.
3. Write a test for each level before moving on. Being seen to test unprompted is part of the signal.
4. After the timer: diff your design against the reference and read its *Design notes* docstring. Note which level forced you to refactor. That's the lesson.
5. Log it in the tracker below. Repeat a drill after 2 weeks if you didn't finish level 3 in 60 minutes.

**Time targets (principal bar):** Level 1 ≤ 15 min · Level 2 ≤ 30 · Level 3 ≤ 55 · Level 4 ≤ 80.

---

## The drills

### 1. In-memory key-value store · [`kv_store.py`](solutions/kv_store.py)
1. `set`, `get`, `delete`, `count(value)`: count must be O(1).
2. Optional TTL per key, using an injectable clock.
3. Nested transactions: `begin`, `commit`, `rollback`. A delete inside a transaction must not destroy the committed value.
4. `scan(prefix)` returning sorted keys, correct inside a transaction.

*Watch for:* the tombstone, the transaction stack, keeping count's reverse index consistent.

### 2. LRU cache → production cache · [`lru_cache.py`](solutions/lru_cache.py)
1. `get` / `put` with O(1) LRU eviction by entry count.
2. Per-entry TTL.
3. Capacity in bytes; entries have sizes; evict until it fits; reject oversize entries.
4. Thread safety and hit/miss/eviction stats.

*Watch for:* evicting expired entries before live ones; why a reader-writer lock doesn't help an LRU.

### 3. Rate limiter · [`rate_limiter.py`](solutions/rate_limiter.py)
1. Fixed window per key.
2. Sliding window log (exact at window boundaries).
3. Token bucket (bursts + steady refill).
4. Composite: request passes only if all tiers allow; a rejected request must not consume quota from tiers that passed.

*Watch for:* injecting time, the refund path, per-key memory (O(limit) vs O(1)).

### 4. Banking system · [`bank.py`](solutions/bank.py)
1. Accounts, deposit, transfer, all with timestamps; invalid ops return `None`.
2. `top_spenders(n)` with deterministic tie-breaking.
3. Scheduled payments with cancel; due payments run before any op at a later timestamp, ordered by (due time, creation order).
4. Merge accounts; `get_balance(account, at_time)` history query.

*Watch for:* lazy deletion from a heap, append-only history + bisect, what "merge" means for pending payments.

### 5. Concurrent web crawler · [`crawler.py`](solutions/crawler.py)
1. BFS from a start URL, same host only, no duplicates, normalize fragments and trailing slashes.
2. Concurrency with asyncio, bounded workers.
3. Depth and page limits; failed fetches recorded, not fatal.
4. Per-host politeness limit.

*Watch for:* marking `seen` before enqueue, clean termination with `queue.join()`, the injected fetcher.

### 6. Dependency-aware task scheduler · [`task_scheduler.py`](solutions/task_scheduler.py)
1. Topological order; on a cycle, report which tasks are in it.
2. Run with N parallel workers.
3. Retries with max attempts; a failed task's downstream tasks are skipped, not run.
4. Priorities among ready tasks.

*Watch for:* deterministic ordering, failure propagation over the reverse graph, `asyncio.wait(FIRST_COMPLETED)`.

---

## Next drills to add
- File system with quotas and permissions (tree + path parsing)
- Log aggregator: streaming top-K errors per sliding window
- Token-budgeted LLM request batcher (bucket by prompt length, flush on size or deadline)
- Consistent-hash ring with virtual nodes and rebalancing report

---

## Tracker

| Drill | Date | Levels done | Time | What forced a refactor |
|---|---|---|---|---|
| 1 KV store | | | | |
| 2 LRU cache | | | | |
| 3 Rate limiter | | | | |
| 4 Bank | | | | |
| 5 Crawler | | | | |
| 6 Scheduler | | | | |
