# PostgreSQL — Read/Write Path and Internals

**Scope:** The lifecycle of a query and a transaction: parsing, planning, execution, heap and index access, MVCC visibility, vacuum, WAL, commit, checkpoints, and locks.

---

## 1. Query Lifecycle

```text
Client sends SQL
  │
  ├─ Parse: syntax → raw parse tree
  ├─ Analyze/rewrite: resolve names, types, permissions; apply views/rules
  ├─ Plan: cost-based optimizer chooses access paths and join order
  ├─ Execute: pull tuples through the plan tree
  └─ Send: stream rows to the client (DataRow messages)
```

### Planner

The planner enumerates access paths and joins, estimates cost, and picks the cheapest:

| Decision | Options |
|---|---|
| Table access | Sequential scan, index scan, bitmap heap scan, index-only scan |
| Join | Nested loop, hash join, merge join |
| Aggregation | Hash aggregate, group aggregate, parallel partial aggregate |
| Sorting | In-memory quicksort, external merge, index order |
| Parallelism | Gather/Gather Merge with parallel workers |

**Cost model inputs:**

- `seq_page_cost` (1.0), `random_page_cost` (4.0 by default; 1.1 on NVMe).
- `cpu_tuple_cost`, `cpu_index_tuple_cost`, `cpu_operator_cost`.
- Table and column statistics from `ANALYZE` (histograms, distinct counts, correlation).
- `effective_cache_size` (planner's estimate of OS + shared cache).

**Bad plans usually mean bad statistics, not a bad optimizer.** Run `ANALYZE`, check `pg_stats`, and use `EXPLAIN (ANALYZE, BUFFERS)` to compare estimated vs actual rows. A 100× row estimate error is the root cause of most nested-loop disasters.

### Executor

The executor is a pull-based tree: the root node requests tuples from children.

```text
Limit
  └─ Sort
      └─ Hash Join
          ├─ Seq Scan (users)
          └─ Hash
              └─ Index Scan (orders)
```

Each node has `startup_cost` and `total_cost`. `EXPLAIN ANALYZE` shows actual time and rows per node; `BUFFERS` shows shared hits/reads and temp I/O.

---

## 2. Read Path

```text
SELECT * FROM users WHERE id = 42;
  │
  ├─ Index Scan on users_pkey
  │    ├─ B-tree descent: root → internal → leaf
  │    ├─ leaf tuple contains ctid (block, offset)
  │    └─ fetch heap tuple at ctid
  ├─ Visibility check: is xmin committed and visible? is xmax invisible?
  │    ├─ yes → return tuple
  │    └─ no  → skip (dead or future version)
  └─ Project columns, apply filters, return
```

### Access methods

| Method | When | Cost profile |
|---|---|---|
| **Seq Scan** | Large fraction of table, no useful index | Sequential I/O; efficient with prefetch |
| **Index Scan** | Selective predicate, ordered output | Random heap fetches; expensive on spinning disks |
| **Bitmap Heap Scan** | Moderate selectivity, many rows | Builds a bitmap, then fetches pages in order |
| **Index Only Scan** | All columns in index, page all-visible | No heap access; depends on visibility map |
| **TID Scan** | Explicit `ctid` list | Used by some joins/updates |

**Visibility map:** a per-table bitmap marking pages where all tuples are visible to all snapshots. Index-only scans check it; `VACUUM` sets it. A table with frequent writes has few all-visible pages, so index-only scans degrade to heap fetches.

**Buffer access:** each page lookup checks shared buffers first. A hit costs ~100 ns of CPU; a miss reads from the OS page cache (~10 µs) or disk (~100 µs–1 ms). The OS page cache is why `effective_cache_size` matters even though PostgreSQL does not own that memory.

---

## 3. Write Path

```text
UPDATE users SET name='B' WHERE id=42;
  │
  ├─ Find the current tuple (index/heap)
  ├─ Check row lock (xmax); wait or fail on conflict
  ├─ Create a new tuple version with xmin = current xid
  ├─ Mark the old tuple xmax = current xid
  ├─ Insert new index entries (unless HOT update)
  ├─ Append WAL records (heap + index + commit)
  ├─ Mark buffers dirty
  └─ On COMMIT: flush WAL, update commit log, release locks, reply
```

### HOT updates

If no indexed column changes and the new tuple fits on the same page:

- The old tuple's `ctid` points to the new version.
- Index entries are **not** updated.
- Vacuum can prune the old version without touching indexes.

This is why `UPDATE counters SET value = value + 1` is much cheaper than updating an indexed column.

### Heap-only tuple chain

```text
index → tuple v1 (xmin=90, xmax=100, ctid→v2)
                     ↓
                tuple v2 (xmin=100, xmax=0)
```

A reader follows the chain if needed; the index points to the root. Too many versions in a chain increase read cost; vacuum prunes them.

### Commit

A commit is not a data-page write. It is:

1. Flush the commit WAL record (if `synchronous_commit=on`).
2. Update the commit log (clog) to mark the transaction committed.
3. Release locks.
4. Wake waiters.

The data pages remain dirty in shared buffers and are written later by the background writer or checkpointer. This is why commit latency is dominated by WAL fsync, not by table size.

**Group commit:** PostgreSQL batches concurrent commits into one fsync. This is why throughput can be much higher than `1 / fsync_latency`; a single fsync can serve dozens of transactions.

---

## 4. Vacuum and Bloat

Every `UPDATE`/`DELETE` leaves a dead tuple. `VACUUM` reclaims space and updates the visibility map.

```text
Dead tuples → VACUUM → free space in pages (reusable by future tuples)
                     → visibility map bits set
                     → statistics updated (ANALYZE)
```

**What vacuum does NOT do:**

- It does not return space to the OS (except `VACUUM FULL`, which rewrites the table and takes an `ACCESS EXCLUSIVE` lock).
- It does not shrink the table file; it marks space reusable inside pages.
- It does not run inside a transaction block.

**Autovacuum triggers:**

```text
threshold = autovacuum_vacuum_threshold + autovacuum_vacuum_scale_factor × reltuples
default:   50 + 0.2 × reltuples
```

For a 100M-row table, autovacuum starts after 20M dead tuples — far too late for a hot table. Per-table settings are essential:

```sql
ALTER TABLE events SET (
  autovacuum_vacuum_scale_factor = 0.01,
  autovacuum_vacuum_threshold = 1000,
  autovacuum_analyze_scale_factor = 0.005
);
```

**Transaction ID wraparound:** transaction IDs are 32-bit. At ~2 billion, PostgreSQL must freeze old tuples or the database shuts down to protect data. Monitor:

```sql
SELECT datname, age(datfrozenxid) FROM pg_database ORDER BY 2 DESC;
```

Alert at 1.5B; act before 2B. `autovacuum_freeze_max_age` (default 200M) forces a freeze vacuum.

**Long-running transactions** hold back the xmin horizon, so vacuum cannot remove dead tuples newer than the oldest snapshot. A reporting query that runs for hours can cause a day of bloat. Set `idle_in_transaction_session_timeout` and `statement_timeout`; monitor `pg_stat_activity` for long `xact_start`.

**Bloat detection:**

```sql
SELECT relname, n_live_tup, n_dead_tup, last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC;
```

Use `pgstattuple` for exact free-space measurement. `pg_repack` rewrites a table online; `VACUUM FULL` is a last resort with downtime.

---

## 5. Checkpoints and Crash Recovery

```text
Checkpoint:
  1. Record checkpoint start in WAL
  2. Flush all dirty buffers up to a point
  3. Write checkpoint record with redo LSN
  4. fsync data files
  5. Recycle WAL segments before the redo LSN
```

**Why checkpoints matter:**

- They bound recovery time (replay starts at the last checkpoint).
- They create I/O bursts; spread them with `checkpoint_completion_target` (0.9).
- `max_wal_size` controls how often checkpoints happen; too small → frequent checkpoints and I/O spikes; too large → long recovery and disk usage.

**Crash recovery:**

1. Read the last checkpoint record.
2. Replay WAL from the redo LSN.
3. Redo committed and uncommitted changes (uncommitted are rolled back using the clog).
4. Open for connections.

**Torn pages:** a power loss can write half a page. Full-page writes ensure the first change after a checkpoint stores the whole page, so recovery can restore a consistent page. This is why `full_page_writes=on` is non-negotiable on bare metal.

---

## 6. Locks and Concurrency

PostgreSQL combines MVCC for reads with **row-level locks** for writes.

| Lock | Conflicts with | Use |
|---|---|---|
| `ACCESS SHARE` | `ACCESS EXCLUSIVE` | `SELECT` |
| `ROW SHARE` | `EXCLUSIVE`, `ACCESS EXCLUSIVE` | `SELECT FOR UPDATE` |
| `ROW EXCLUSIVE` | `SHARE`, `SHARE ROW EXCLUSIVE`, `EXCLUSIVE`, `ACCESS EXCLUSIVE` | `INSERT`/`UPDATE`/`DELETE` |
| `SHARE UPDATE EXCLUSIVE` | itself, `SHARE`, ... | `VACUUM`, `CREATE INDEX CONCURRENTLY` |
| `SHARE` | `ROW EXCLUSIVE`, ... | `CREATE INDEX` (non-concurrent) |
| `ACCESS EXCLUSIVE` | everything | `ALTER TABLE`, `DROP`, `VACUUM FULL`, `REFRESH MATERIALIZED VIEW` |

**Row locks** are stored in the tuple header (`xmax`) plus a lock table for waiters. A blocked `UPDATE` waits; the lock queue is fair, so a long queue can block later readers of the same row (though not the whole table).

**Deadlocks:** detected after `deadlock_timeout` (default 1 s); one transaction is aborted with `40P01`. Prevent by acquiring locks in a consistent order and keeping transactions short.

**`SELECT ... FOR UPDATE SKIP LOCKED`** is the standard Postgres job-queue pattern: workers claim rows without blocking each other. It is efficient but has no visibility timeout; add a `locked_at` column and a reaper for crashed workers.

**Advisory locks** are application-defined locks (`pg_advisory_lock`). They are session- or transaction-scoped and do not protect rows; use them for coarse coordination (e.g., one migration at a time).

---

## 7. Transactions and Isolation in Practice

```sql
BEGIN;
SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;
SELECT balance FROM accounts WHERE id = 1;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
COMMIT;
```

- **Read Committed** takes a new snapshot per statement. A concurrent update can make a `WHERE` re-evaluate on the new row version.
- **Repeatable Read** takes one snapshot per transaction. A concurrent update to the same row causes a serialization failure (`40001`) on write; retry.
- **Serializable** adds SSI dependency tracking; expect more aborts under contention. Always implement retry with exponential backoff and jitter.

**Two-phase commit (`PREPARE TRANSACTION`)** is available but rarely used; it leaves prepared transactions that hold locks and block vacuum. Prefer the **outbox pattern** with a single local transaction + logical replication/CDC.

**`LISTEN/NOTIFY`** is not durable and does not survive a reconnect; use it for cache invalidation hints, not as a job queue.

---

## 8. End-to-End Latency Budget

| Stage | Typical (NVMe, same AZ) |
|---|---:|
| Network RTT | 0.2–0.5 ms |
| Parse + plan (simple query) | 0.1–0.5 ms |
| Buffer hit + visibility check | 0.05–0.2 ms |
| Index descent (3–4 levels) | 0.05–0.1 ms |
| Heap fetch (cache miss) | 0.1–0.5 ms |
| WAL flush on commit (fsync) | 0.5–2 ms |
| **Point read p99** | **1–3 ms** |
| **Simple write p99** | **2–5 ms** |

The commit fsync dominates writes. Batching multiple rows per transaction amortizes it; `synchronous_commit=off` removes it at the cost of durability.

---

## 9. FAANG Interview Callout

**Likely questions and answer shapes:**

1. **"Why does UPDATE cause bloat?"** MVCC writes a new tuple and marks the old one dead; vacuum reclaims it; long transactions hold the xmin horizon and prevent cleanup.
2. **"How do you find a slow query?"** `pg_stat_statements` for top total time, `EXPLAIN (ANALYZE, BUFFERS)` for the plan, compare estimated vs actual rows, check indexes and statistics.
3. **"What causes replication lag?"** Long transactions, write bursts, network, replica CPU/IO, `max_wal_senders`, synchronous standby contention. Monitor LSN delta and `pg_stat_replication`.
4. **"How do you do a zero-downtime migration?"** Add nullable columns, backfill in batches, dual-write/read, create indexes `CONCURRENTLY`, switch reads, then drop old columns. Avoid `ACCESS EXCLUSIVE` locks on hot tables.
5. **"How do you queue jobs in Postgres?"** `SELECT ... FOR UPDATE SKIP LOCKED`, a `locked_at` visibility timeout, and a reaper. It works to moderate volume; use a real queue at high throughput.
