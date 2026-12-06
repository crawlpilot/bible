# PostgreSQL — Tuning Guide

**Scope:** The settings and practices that matter in production: memory, WAL, autovacuum, the planner, connections, indexes, monitoring, and the anti-patterns that cause most incidents.

---

## 1. Memory Settings

| Setting | Recommendation | What it actually does |
|---|---|---|
| `shared_buffers` | 25% of RAM (8 GB minimum for a real server) | PostgreSQL's own page cache |
| `effective_cache_size` | 50–75% of RAM | Planner *estimate* of OS + shared cache; not an allocation |
| `work_mem` | 4–16 MB global; 64–256 MB per analytics session | Per sort/hash node; a query with 5 sorts can use 5× |
| `maintenance_work_mem` | 1–2 GB | Vacuum, index builds, `ALTER TABLE` |
| `wal_buffers` | 16–64 MB (auto-tuned from `shared_buffers`) | Buffer for WAL before write |
| `huge_pages` | `try` | Reduces TLB misses for large shared buffers |

**`work_mem` is the most dangerous setting.** It is per operation, not per connection. A query with 10 hash joins and 100 concurrent sessions can allocate 10 × 100 × `work_mem`. Set a conservative global value and raise it per session for known analytics queries:

```sql
SET LOCAL work_mem = '256MB';
```

**`effective_cache_size` does not allocate memory.** It tells the planner how much data is likely cached (shared buffers + OS page cache). Setting it too low causes unnecessary index scans; too high causes bad nested-loop choices.

---

## 2. WAL and Checkpoints

```conf
wal_level = replica                 # logical if you need logical decoding
max_wal_size = 8GB                  # larger = fewer checkpoints, longer recovery
min_wal_size = 2GB
checkpoint_timeout = 15min
checkpoint_completion_target = 0.9  # spread I/O over 90% of the interval
wal_compression = on
full_page_writes = on               # never disable on bare metal
synchronous_commit = on             # off only for bulk/non-critical loads
```

**Trade-offs:**

- **`max_wal_size` too small:** frequent checkpoints, I/O spikes, more full-page writes.
- **`max_wal_size` too large:** longer crash recovery, more disk usage, longer replication catch-up.
- **`checkpoint_completion_target`:** 0.9 smooths writes; 0.5 causes bursts.
- **`synchronous_commit=off`:** removes the commit fsync; can lose ~3 × `wal_writer_delay` (default 200 ms) on crash. Use for bulk loads, staging, and reconstructible data.

**Group commit** already batches concurrent commits, so `synchronous_commit=on` does not mean one fsync per transaction. Measure commit latency before turning it off.

---

## 3. Autovacuum

Autovacuum is not optional. Disabling it to "reduce CPU" is how databases die.

```conf
autovacuum = on
autovacuum_max_workers = 4
autovacuum_naptime = 30s
autovacuum_vacuum_scale_factor = 0.05
autovacuum_analyze_scale_factor = 0.02
autovacuum_vacuum_cost_limit = 2000
autovacuum_vacuum_cost_delay = 2ms
```

**Per-table overrides for hot tables:**

```sql
ALTER TABLE events SET (
  autovacuum_vacuum_scale_factor = 0.01,
  autovacuum_vacuum_threshold = 1000,
  autovacuum_analyze_scale_factor = 0.005
);
```

**Monitor:**

```sql
-- Dead tuples and last vacuum
SELECT relname, n_live_tup, n_dead_tup, last_vacuum, last_autovacuum
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 20;

-- Transaction ID age (wraparound risk)
SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY xid_age DESC;

-- Long-running transactions holding back vacuum
SELECT pid, now() - xact_start AS age, state, query
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
ORDER BY age DESC;
```

**Freeze:** at ~2 billion transaction IDs, PostgreSQL must freeze old tuples or shut down. Alert at 1.5B. `autovacuum_freeze_max_age` (default 200M) forces a freeze vacuum; do not raise it casually.

**Bloat:** use `pgstattuple` or `pg_stat_user_tables`; remediate with `pg_repack` (online) rather than `VACUUM FULL` (ACCESS EXCLUSIVE lock).

---

## 4. Planner and Statistics

```conf
random_page_cost = 1.1          # NVMe/SSD; 4.0 is for spinning disks
effective_cache_size = 48GB
default_statistics_target = 100 # 500 for skewed columns
jit = on                        # beneficial for analytics; can hurt short OLTP
max_parallel_workers_per_gather = 4
max_parallel_workers = 8
```

**Statistics:**

- Run `ANALYZE` after bulk loads and large changes; autovacuum analyzes automatically.
- Increase `default_statistics_target` for columns with skewed distributions (e.g., `status`, `tenant_id`).
- Use `CREATE STATISTICS` for correlated columns (e.g., `city, state`) so the planner does not multiply selectivities incorrectly.

**Diagnose with:**

```sql
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT ...;
```

Look for:

- Estimated vs actual rows (a 100× error means bad stats or a correlation the planner missed).
- `Seq Scan` on a large table with a selective filter (missing index).
- `Nested Loop` with a large outer row count (should be hash/merge join).
- High `read` vs `hit` buffers (cache miss or working set too large).
- Temp files (`Sort Method: external merge`) → `work_mem` too low.

---

## 5. Connections and Pooling

Each connection is a process with its own memory. Direct connections beyond a few hundred are an anti-pattern.

| Setup | Recommendation |
|---|---|
| `max_connections` | 200–500 on a large primary |
| PgBouncer mode | `transaction` for OLTP; `session` only if needed |
| Pool size per app | 20–50, sized to DB capacity, not app replicas |
| Timeouts | `idle_in_transaction_session_timeout=60s`, `statement_timeout` per workload |
| TLS | Terminate at PgBouncer or the proxy; avoid per-connection overhead |

**Why transaction pooling:** a transaction holds a server connection only while it runs. Between transactions, the connection returns to the pool. This supports thousands of app clients with hundreds of server connections.

**Caveats:** transaction pooling does not support session-level features (advisory locks held across transactions, `SET` persistence, `LISTEN`, prepared statements in some configurations). Use session mode for those workloads.

---

## 6. Index Strategy

| Need | Index |
|---|---|
| Equality/range on one or more columns | B-tree (composite, order matters) |
| Case-insensitive email | `CREATE INDEX ON users (lower(email))` |
| JSONB containment | GIN |
| Array membership | GIN |
| Full-text search | GIN on `tsvector` |
| Geospatial | GiST/SP-GiST (PostGIS) |
| Large time-ordered table | BRIN on `created_at` |
| Hot subset only | Partial index `WHERE status='active'` |
| Index-only scan | `INCLUDE (col)` |

**Rules:**

- Index foreign keys; PostgreSQL does not create them automatically.
- Composite index order: equality columns first, then range/sort columns.
- Too many indexes slow writes and bloat vacuum; drop unused indexes (`pg_stat_user_indexes.idx_scan = 0`).
- `CREATE INDEX CONCURRENTLY` avoids blocking writes but takes longer and cannot run in a transaction.
- Monitor index bloat; `REINDEX CONCURRENTLY` rebuilds online.

**Random UUID primary keys** (UUIDv4) scatter inserts across the B-tree, causing page splits and bloat. Use UUIDv7/ULID (time-ordered) or a sequence for insert-heavy tables.

---

## 7. Monitoring: The Metrics That Matter

| Metric | Query / Source | Alert |
|---|---|---|
| Query latency | `pg_stat_statements` mean/percentiles | p99 regression |
| Cache hit ratio | `pg_stat_database.blks_hit / (blks_hit + blks_read)` | < 95% for OLTP |
| Dead tuples | `pg_stat_user_tables.n_dead_tup` | Growing without vacuum |
| xID age | `age(datfrozenxid)` | > 1.5B |
| Replication lag | `pg_stat_replication` LSN delta | > 10 s |
| Lock waits | `pg_stat_activity.wait_event_type='Lock'` | Sustained |
| Long transactions | `now() - xact_start` | > 5 min |
| Checkpoint frequency | `pg_stat_bgwriter` | Too frequent |
| Temp files | `pg_stat_database.temp_bytes` | Growing |
| Connection count | `pg_stat_activity` | > 80% of `max_connections` |
| Disk usage | OS / `pg_database_size` | > 80% |
| Backup age | PITR / basebackup | > RPO |

**Essential extensions:**

```sql
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
```

`pg_stat_statements` normalizes queries and aggregates calls, total time, rows, and buffers. It is the first tool for "what is slow?" — not `EXPLAIN` on a guess.

---

## 8. Anti-Patterns

| Anti-pattern | Why it hurts | Fix |
|---|---|---|
| Thousands of direct connections | Memory and context-switch overhead | PgBouncer transaction pooling |
| Autovacuum disabled | Bloat, wraparound shutdown | Enable it; tune per table |
| Long-running transactions | Hold xmin horizon, block vacuum | Timeouts, short transactions |
| `SELECT *` on wide tables | Reads TOAST, wastes I/O | Select only needed columns |
| `OFFSET 1000000` pagination | Scans and discards rows | Keyset pagination (`WHERE id > $last`) |
| Unindexed foreign keys | Slow joins/deletes, lock contention | Index every FK |
| UUIDv4 primary keys | Random inserts, page splits | UUIDv7/ULID or sequence |
| Too many indexes | Write amplification, bloat | Drop unused; composite instead of many |
| Functions on indexed columns | Index unusable | Expression index or rewrite |
| `NOT IN` with NULLs | Returns no rows unexpectedly | `NOT EXISTS` |
| Storing large blobs in the DB | TOAST, backup size, vacuum | S3/object storage + reference |
| DB as a high-volume queue | Lock contention, bloat | Kafka/SQS; `SKIP LOCKED` only at moderate volume |
| `VACUUM FULL` routinely | ACCESS EXCLUSIVE lock | `pg_repack` |
| No PITR backups | Cannot recover to a point in time | WAL archiving + base backups |
| Cross-region synchronous commit | 100+ ms commit latency | Regional sync + async cross-region |

---

## 9. Worked Sizing Example

**Server:** 64 GB RAM, 16 cores, NVMe, 500 GB database, 5K reads/s, 1K writes/s.

```conf
shared_buffers = 16GB
effective_cache_size = 48GB
work_mem = 16MB
maintenance_work_mem = 2GB
wal_buffers = 16MB
max_wal_size = 8GB
checkpoint_timeout = 15min
checkpoint_completion_target = 0.9
random_page_cost = 1.1
max_connections = 300
```

```
Shared buffers:        16 GB
OS page cache:         ~40 GB (effective_cache_size 48 GB)
Per connection:        ~10 MB × 300 = 3 GB
Work memory:           16 MB × concurrent sorts (bounded by query design)
WAL/checkpoint:        up to 8 GB of WAL segments
Headroom:              ~5 GB
```

**Pooling:** 300 server connections behind PgBouncer, supporting 3,000+ app clients. **Storage:** 500 GB fits on NVMe with room for indexes, WAL, and backups on separate volumes.

**When to scale up:** CPU > 70% sustained, cache hit ratio < 95%, or p99 commit latency > 10 ms. **When to add a replica:** read QPS > 60% of capacity and the workload tolerates lag. **When to partition:** a table > 100–200 GB or a time-series table with retention.

---

## 10. FAANG Interview Callout

**What the interviewer is testing:**

1. **Do you know the memory knobs?** `shared_buffers` vs `effective_cache_size`, `work_mem` per operation, `maintenance_work_mem`.
2. **Can you tune WAL without breaking durability?** Checkpoint size/frequency, `synchronous_commit`, full-page writes, recovery time.
3. **Do you treat autovacuum as reliability?** Scale factors, freeze age, long transactions, bloat.
4. **Can you read a plan?** Estimated vs actual rows, buffer hits, temp files, join strategy.
5. **Do you pool connections?** Process-per-connection, PgBouncer transaction mode, session-level caveats.

**30-second answer:**

> "I set `shared_buffers` to 25% of RAM, `effective_cache_size` to 50–75%, and keep `work_mem` small globally because it is per sort node. I size `max_wal_size` for 15-minute checkpoints and 0.9 completion target, and I never disable full-page writes. Autovacuum gets per-table scale factors on hot tables, and I alert on xID age and long transactions. Connections go through PgBouncer because each backend is a process. The first diagnostic is `pg_stat_statements`, then `EXPLAIN (ANALYZE, BUFFERS)`, then indexes and statistics."
