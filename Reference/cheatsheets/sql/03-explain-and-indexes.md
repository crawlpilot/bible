# SQL — EXPLAIN, Indexes, and Query Tuning

The planner is not magic and it is not your enemy. It chooses a plan from **statistics + cost constants + available indexes**. When a query is slow, the plan tells you which of those three is wrong.

---

## EXPLAIN Basics

```sql
-- Estimate only; does not execute
EXPLAIN SELECT * FROM orders WHERE user_id = 42;

-- Execute and measure (be careful with writes)
EXPLAIN ANALYZE SELECT * FROM orders WHERE user_id = 42;

-- The useful production form
EXPLAIN (ANALYZE, BUFFERS, VERBOSE, SETTINGS)
SELECT * FROM orders WHERE user_id = 42;

-- Machine-readable plan
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
SELECT * FROM orders WHERE user_id = 42;
```

| Option | What it adds |
|---|---|
| `ANALYZE` | Actually runs the query; actual time and rows |
| `BUFFERS` | Shared hit/read, temp read/written |
| `VERBOSE` | Output columns, schema qualification |
| `SETTINGS` | Non-default planner settings |
| `WAL` | WAL generated (writes) |
| `FORMAT JSON` | Structured plan for tools |

**`EXPLAIN ANALYZE` executes the statement.** Wrap writes in a transaction and roll back:

```sql
BEGIN;
EXPLAIN ANALYZE UPDATE orders SET status = 'paid' WHERE order_id = 1;
ROLLBACK;
```

---

## Reading a Plan

```text
Limit  (cost=0.43..8.45 rows=1 width=48) (actual time=0.031..0.035 rows=1 loops=1)
  ->  Index Scan using orders_user_created on orders
        (cost=0.43..8.45 rows=1 width=48) (actual time=0.029..0.032 rows=1 loops=1)
        Index Cond: (user_id = 42)
        Filter: (status = 'paid'::text)
        Rows Removed by Filter: 3
        Buffers: shared hit=5
Planning Time: 0.120 ms
Execution Time: 0.060 ms
```

| Field | Meaning |
|---|---|
| `cost=startup..total` | Arbitrary units; `seq_page_cost=1`, `random_page_cost=4` by default |
| `rows=` | Planner estimate per loop |
| `width=` | Average row width in bytes |
| `actual time=startup..total` | Milliseconds per loop |
| `rows=` (actual) | Actual rows per loop |
| `loops=` | How many times the node ran |
| `Buffers: shared hit/read` | Pages from cache vs disk (8 KB each) |
| `Rows Removed by Filter` | Rows read then discarded; a selectivity problem |

**Total time for a node = `actual time × loops`.** A nested loop with `loops=10,000` and `actual time=0.01` is 100 ms, not 0.01 ms.

**Estimated vs actual rows** is the first thing to check. A 100× misestimate usually means stale statistics, a correlated predicate, or a function the planner cannot estimate.

---

## Scan Types

| Node | How it works | Best for |
|---|---|---|
| **Seq Scan** | Reads every heap page | Small tables, low selectivity, no index |
| **Index Scan** | Walks index, fetches heap rows | Selective predicates, few rows |
| **Index Only Scan** | Reads index only; checks visibility map | Covering index, recently vacuumed |
| **Bitmap Index Scan** | Builds a bitmap of matching pages | Moderate selectivity, multiple indexes |
| **Bitmap Heap Scan** | Reads heap pages in physical order | Many rows, avoids random I/O |
| **Tid Scan** | Reads specific tuples | `WHERE ctid = ...` (rare) |

```sql
-- Index Only Scan needs all columns in the index and a good visibility map
CREATE INDEX orders_user_status_covering
    ON orders (user_id) INCLUDE (status, total_cents);

EXPLAIN (ANALYZE, BUFFERS)
SELECT user_id, status, total_cents FROM orders WHERE user_id = 42;
```

If `Index Only Scan` shows high `Heap Fetches`, vacuum is behind or the visibility map is stale.

### Bitmap scan trade-off

A bitmap scan is chosen when selectivity is moderate (roughly 1–10% of a large table). It reads index entries, sorts page IDs, then fetches heap pages in order. It loses tuple ordering, so an `ORDER BY` may require a separate sort.

---

## Join Types

| Node | Algorithm | Best for |
|---|---|---|
| **Nested Loop** | For each outer row, scan inner | Small outer side, indexed inner |
| **Hash Join** | Build hash table on one side, probe with the other | Large unsorted inputs, equality join |
| **Merge Join** | Sort both sides, merge | Large inputs already sorted or indexed |

```text
Hash Join  (cost=... rows=...)
  Hash Cond: (o.user_id = u.user_id)
  ->  Seq Scan on orders o
  ->  Hash  (cost=... rows=...)
        Buckets: 65536  Batches: 1  Memory Usage: 4096kB
        ->  Seq Scan on users u
```

**`Batches > 1` means the hash table spilled to disk.** Increase `work_mem` or reduce the build side. `Memory Usage` near `work_mem` is a warning sign.

**Nested Loop with a high loop count** is the classic N+1 plan. It is fine for 10 outer rows and terrible for 100,000.

---

## Sort, Aggregate, and Parallel Nodes

```text
Sort  (cost=... rows=...)
  Sort Key: created_at DESC
  Sort Method: external merge  Disk: 32768kB
```

`external merge Disk:` means the sort spilled. Increase `work_mem`, add an index matching the sort, or reduce the row count before sorting.

| Node | Meaning |
|---|---|
| `HashAggregate` | Hash table of groups; fast, memory-bound |
| `GroupAggregate` | Sorted input; no hash table; can stream |
| `Gather` | Collects parallel worker output |
| `Gather Merge` | Collects parallel output in sorted order |
| `Parallel Seq Scan` | Workers split the heap scan |

Parallelism is not free: workers add CPU and memory, and `Gather` is a synchronization point. For small queries, the planner correctly disables it.

---

## Index Types

```sql
-- B-tree: default; equality, range, sort, prefix LIKE
CREATE INDEX orders_created_btree ON orders (created_at);

-- Hash: equality only; rarely better than B-tree
CREATE INDEX orders_status_hash ON orders USING hash (status);

-- GIN: jsonb, arrays, full-text search
CREATE INDEX events_payload_gin ON events USING gin (payload jsonb_path_ops);
CREATE INDEX posts_search_gin ON posts USING gin (to_tsvector('english', body));

-- GiST: geometry, ranges, nearest-neighbor
CREATE INDEX places_geom_gist ON places USING gist (location);

-- BRIN: huge append-only tables with physical correlation
CREATE INDEX events_created_brin ON events USING brin (created_at);

-- SP-GiST: non-balanced structures (quadtree, radix)
CREATE INDEX places_geom_spgist ON places USING spgist (location);
```

| Index | Operators | Size | Write cost | Use |
|---|---|---|---|---|
| **B-tree** | `=`, `<`, `>`, `BETWEEN`, `IN`, `IS NULL`, prefix `LIKE` | Medium | Low | Default for most |
| **Hash** | `=` only | Small | Low | Rare; equality-only |
| **GIN** | `@>`, `?`, `@@`, array overlap | Large | High | JSONB, arrays, FTS |
| **GiST** | `&&`, `<->`, ranges | Medium | Medium | Geo, ranges, fuzzy |
| **BRIN** | Range (min/max per block) | Tiny | Very low | Time-series append-only |
| **SP-GiST** | Specialized | Medium | Medium | Non-balanced spatial |

**BRIN is not a replacement for B-tree.** It stores min/max per block range and only helps when values are physically correlated with insertion order. On randomly ordered data it degrades to a full scan.

---

## Composite Indexes

```sql
CREATE INDEX orders_user_status_created
    ON orders (user_id, status, created_at DESC);
```

**Leftmost-prefix rule:** the index can serve predicates on `user_id`, `(user_id, status)`, or `(user_id, status, created_at)`. It cannot efficiently serve `status` alone.

| Query predicate | Uses index? |
|---|---|
| `user_id = 42` | Yes (first column) |
| `user_id = 42 AND status = 'paid'` | Yes (first two) |
| `user_id = 42 AND status = 'paid' ORDER BY created_at DESC` | Yes; avoids sort |
| `status = 'paid'` | No (skips leading column) |
| `created_at > now() - interval '7 days'` | No (skips leading columns) |

**Ordering rule:** equality columns first (any order among them), then the range/sort column. `(user_id, created_at, status)` is worse for `status = ...` than `(user_id, status, created_at)`.

### Covering indexes

```sql
CREATE INDEX orders_user_covering
    ON orders (user_id) INCLUDE (status, total_cents);
```

`INCLUDE` columns are stored in the index but not part of the search key. They enable index-only scans without bloating the B-tree key. They still cost space and write amplification.

### Partial indexes

```sql
CREATE INDEX orders_pending_created
    ON orders (created_at)
    WHERE status = 'pending';
```

A partial index is smaller and faster when queries consistently filter on the same predicate. The predicate must appear in the query for the planner to use it.

### Expression indexes

```sql
CREATE INDEX users_lower_email ON users (lower(email));

-- Uses the index
SELECT * FROM users WHERE lower(email) = 'a@example.com';

-- Does not use it
SELECT * FROM users WHERE email ILIKE 'a@example.com';
```

The query expression must match the index expression exactly (or be logically implied).

---

## Sargability

A predicate is **sargable** if the planner can use an index range scan.

```sql
-- Not sargable: function on the column
WHERE date(created_at) = date '2026-12-01'

-- Sargable: range on the raw column
WHERE created_at >= date '2026-12-01'
  AND created_at <  date '2026-12-02'

-- Not sargable: leading wildcard
WHERE email LIKE '%@example.com'

-- Sargable: prefix
WHERE email LIKE 'a%@example.com'

-- Not sargable: implicit cast
WHERE user_id = '42'  -- if user_id is bigint, PostgreSQL may cast the literal (usually fine)
WHERE text_col = 42   -- may cast the column, killing the index

-- Sargable: explicit type
WHERE user_id = 42
```

**OR is harder than AND.** `WHERE a = 1 OR b = 2` may require a bitmap OR or a full scan. Consider `UNION ALL` of two indexed queries.

---

## Statistics

```sql
-- Refresh statistics manually
ANALYZE orders;

-- Inspect column stats
SELECT attname, n_distinct, correlation, most_common_vals
FROM pg_stats
WHERE tablename = 'orders';

-- Table size and live/dead tuples
SELECT relname, n_live_tup, n_dead_tup, last_vacuum, last_autovacuum, last_analyze
FROM pg_stat_user_tables
WHERE relname = 'orders';
```

| Stat | Meaning | Problem sign |
|---|---|---|
| `n_distinct` | Estimated distinct values | Negative = ratio; stale after data shift |
| `correlation` | Physical vs logical order (-1..1) | Near 0 means random I/O for ranges |
| `most_common_vals` | MCV list | Missing hot values → bad estimates |
| `n_dead_tup` | Dead tuples | High → bloat, vacuum behind |

**Correlated columns** (e.g., `city` and `country`) are estimated independently by default. PostgreSQL 10+ supports `CREATE STATISTICS` for multivariate stats:

```sql
CREATE STATISTICS orders_user_status_stats (dependencies)
    ON user_id, status FROM orders;
ANALYZE orders;
```

---

## Finding Bad Queries and Indexes

```sql
-- Requires pg_stat_statements in shared_preload_libraries
SELECT
    calls,
    round(total_exec_time::numeric, 2) AS total_ms,
    round(mean_exec_time::numeric, 2) AS mean_ms,
    rows,
    query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;

-- Unused indexes (not a license to drop without checking replicas/read paths)
SELECT
    schemaname, relname, indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid))
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;

-- Sequential scans on large tables
SELECT relname, seq_scan, seq_tup_read, n_live_tup
FROM pg_stat_user_tables
WHERE n_live_tup > 100000
ORDER BY seq_tup_read DESC
LIMIT 20;

-- Currently running queries and waits
SELECT pid, state, wait_event_type, wait_event,
       now() - query_start AS duration, left(query, 120) AS query
FROM pg_stat_activity
WHERE state <> 'idle'
ORDER BY duration DESC;

-- Locks
SELECT locktype, relation::regclass, mode, granted, pid
FROM pg_locks
WHERE NOT granted;
```

---

## Index Maintenance

```sql
-- Create without blocking writes (cannot run inside a transaction)
CREATE INDEX CONCURRENTLY orders_status_idx ON orders (status);

-- If it fails, it leaves an INVALID index; drop and retry
SELECT indexrelid::regclass, indisvalid
FROM pg_index
WHERE NOT indisvalid;

DROP INDEX CONCURRENTLY orders_status_idx;

-- Rebuild without blocking writes
REINDEX INDEX CONCURRENTLY orders_status_idx;

-- Bloat check (pgstattuple extension)
SELECT * FROM pgstattuple('orders');
```

| Operation | Blocks writes? | Notes |
|---|---|---|
| `CREATE INDEX` | Yes | Fast, but exclusive lock |
| `CREATE INDEX CONCURRENTLY` | No | Slower; can leave invalid index |
| `DROP INDEX` | Yes (brief) | Use `CONCURRENTLY` |
| `REINDEX` | Yes | Use `CONCURRENTLY` |
| `VACUUM` | No | Does not shrink file; marks space reusable |
| `VACUUM FULL` | Yes | Rewrites table; avoid in production |

**Every index slows writes.** Each `INSERT`/`UPDATE`/`DELETE` maintains every index. Audit indexes quarterly: unused, duplicate, and low-selectivity indexes are pure write overhead.

---

## Query Tuning Checklist

```text
1. Reproduce with EXPLAIN (ANALYZE, BUFFERS) at production-like data volume.
2. Compare estimated vs actual rows. Fix statistics first.
3. Check the scan type: seq scan on a large table with a selective filter?
4. Check the join type and loop count: nested loop with 100K loops?
5. Check sorts: external merge means spill; add an index or work_mem.
6. Check buffers: shared read vs hit; high read means cache miss.
7. Check filters: Rows Removed by Filter is wasted I/O.
8. Check for implicit casts and non-sargable predicates.
9. Add or adjust an index; re-run the plan.
10. Measure end-to-end latency, not just execution time.
```

---

## Common Mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Index every column | Write amplification, bloat | Index for query patterns |
| Composite index in the wrong order | Index unused | Equality first, then range/sort |
| `random_page_cost=4` on SSD | Planner avoids indexes | Lower to 1.1–2.0 |
| Never running `ANALYZE` | Bad row estimates | Autovacuum + manual after bulk load |
| `SELECT *` | Blocks index-only scans | Select needed columns |
| Function on indexed column | Seq scan | Expression index or rewrite |
| Duplicate indexes | Wasted writes | Drop exact/prefix duplicates |
| Ignoring `Heap Fetches` | Slow index-only scan | Vacuum; check visibility map |
| `work_mem` too low | Hash/sort spills | Raise per session, not globally |
| No `pg_stat_statements` | Blind tuning | Enable it |

---

## Related

- [Query patterns](01-query-patterns.md)
- [Window functions](02-window-functions.md)
- [Transactions and locking](04-transactions-and-locking.md)
- [PostgreSQL deep dive](../../../technologies/postgresql/README.md)
