# PostgreSQL — Architecture

**Scope:** The process model, storage layout, MVCC, WAL, buffer management, indexes, partitioning, and replication. The goal is to explain why PostgreSQL behaves the way it does under concurrency, crashes, and scale.

---

## 1. Process Model

PostgreSQL uses a **process-per-connection** architecture, not a thread-per-connection model.

```text
┌─────────────────────────────────────────────────────────────┐
│                         postmaster                          │
│  (supervises, accepts connections, starts backends)         │
└───────┬───────────┬───────────┬───────────┬─────────────────┘
        │           │           │           │
   backend 1   backend 2   backend 3   background workers
   (client)    (client)    (client)    ├─ checkpointer
                                       ├─ background writer
                                       ├─ WAL writer
                                       ├─ autovacuum launcher
                                       ├─ logical replication launcher
                                       └─ parallel workers
```

| Process | Role |
|---|---|
| **postmaster** | Listens, forks a backend per connection, restarts crashed children, triggers recovery |
| **backend** | Executes one client's queries; has its own memory and snapshot |
| **checkpointer** | Periodically flushes dirty buffers and writes a checkpoint record |
| **background writer** | Gradually writes dirty buffers to disk to smooth checkpoint I/O |
| **WAL writer** | Flushes WAL buffers to disk |
| **autovacuum launcher/workers** | Reclaim dead tuples, update statistics, prevent wraparound |
| **parallel workers** | Execute parts of a query (scan, join, aggregate) |
| **logical replication launcher** | Applies logical changes on a subscriber |

**Consequences:**

- Each connection costs **5–10 MB of RAM** plus work memory. Thousands of direct connections exhaust memory and context-switch overhead. Use **PgBouncer** in transaction mode above ~200–300 connections.
- A backend crash takes down the whole instance (shared memory corruption risk); the postmaster restarts and performs crash recovery.
- Parallelism is inter-process; the coordinator collects results from workers.

---

## 2. Storage Layout

```text
Cluster (data directory)
└── database
    └── schema
        └── table
            ├── heap file(s)     8 KB pages
            ├── TOAST table      large values
            └── indexes          B-tree, GIN, ...
```

### Pages and tuples

Every table and index is an array of **8 KB pages**:

```text
┌──────────────────────────────────────────────┐
│ page header (24 B)                           │
│ line pointers (4 B each) → tuple offsets      │
│ free space                                   │
│ tuples (row versions), growing from the end  │
└──────────────────────────────────────────────┘
```

A tuple header contains the MVCC metadata:

| Field | Meaning |
|---|---|
| `xmin` | Transaction that created this row version |
| `xmax` | Transaction that deleted/updated it (0 if live) |
| `cid` | Command ID within the transaction |
| `ctid` | Physical location `(block, offset)` of the next version |
| `infomask` | Flags: has nulls, has variable-width fields, HOT updated, etc. |

**There is no in-place update.** An `UPDATE` writes a new tuple and marks the old one deleted (`xmax` set). This is the root of bloat and the reason vacuum exists.

### TOAST

Values larger than ~2 KB are compressed and/or stored out-of-line in a **TOAST** table. The main tuple keeps a 18-byte pointer.

- `PLAIN`: no TOAST (fixed-length types).
- `EXTENDED`: compress then out-of-line (default for text/bytea).
- `EXTERNAL`: out-of-line without compression.
- `MAIN`: try to keep inline, compress only if necessary.

TOAST is why a `text` column can hold 1 GB, and why `SELECT *` on wide rows is more expensive than selecting only the columns you need.

---

## 3. MVCC: How Concurrency Works

PostgreSQL uses **multi-version concurrency control**. Each transaction gets a snapshot; a row version is visible if:

```text
xmin is committed and visible to the snapshot
AND (xmax is 0 OR xmax is not visible to the snapshot)
```

```text
Transaction 100: UPDATE users SET name='B' WHERE id=1
  old tuple: xmin=90, xmax=100, data='A'
  new tuple: xmin=100, xmax=0,   data='B'

Transaction 101 (snapshot before 100 commits):
  sees the old tuple ('A') — readers do not block writers

Transaction 102 (snapshot after 100 commits):
  sees the new tuple ('B')
```

**Properties:**

- Readers never block writers; writers never block readers.
- `UPDATE`/`DELETE` create dead tuples; they are reclaimed by `VACUUM`.
- The **xmin horizon** is the oldest snapshot still active. Dead tuples newer than the horizon cannot be removed. A long-running transaction (or an old replication slot) holds the horizon back and causes bloat.
- **HOT updates:** if no indexed column changes and the new tuple fits on the same page, PostgreSQL avoids updating indexes (heap-only tuple). This is a major optimization for status counters and timestamps.

**Isolation levels:**

| Level | Behavior | Use |
|---|---|---|
| Read Committed (default) | Each statement sees a new snapshot; no dirty reads | Most OLTP |
| Repeatable Read | One snapshot per transaction; no non-repeatable reads | Reports, consistent reads |
| Serializable | SSI detects serialization conflicts and aborts | Financial invariants, correctness-critical |

**Serializable Snapshot Isolation (SSI)** is PostgreSQL's serializable implementation: it tracks read/write dependencies and aborts transactions that would create a serialization anomaly. It is not the same as two-phase locking; it has no read locks but can abort more often. Retry logic is required.

---

## 4. WAL: Durability and Crash Recovery

Every change is written to the **Write-Ahead Log** before the corresponding data page is flushed. This is the durability contract.

```text
Transaction:
  1. Modify heap/index pages in shared_buffers (dirty)
  2. Append WAL records to WAL buffer
  3. On COMMIT, flush WAL to disk (synchronous_commit=on)
  4. Acknowledge the client
Background:
  5. Checkpointer flushes dirty data pages at a checkpoint
  6. WAL before the checkpoint's redo LSN can be recycled
```

**Key concepts:**

- **LSN (Log Sequence Number):** a byte offset in the WAL stream. Every record has one.
- **Checkpoint:** a consistent point where all dirty pages up to a LSN are flushed. Recovery starts from the last checkpoint.
- **Full-page writes:** after a checkpoint, the first change to each page writes the entire 8 KB page to WAL. This protects against torn pages at the cost of WAL volume.
- **WAL segments:** 16 MB files; recycled after checkpoints.
- **Crash recovery:** replay WAL from the last checkpoint, redo committed and uncommitted changes, then roll back uncommitted transactions using the clog (commit log).

**Synchronous commit:**

```sql
SET synchronous_commit = on;        -- wait for local WAL flush (default)
SET synchronous_commit = remote_apply; -- wait for replica to apply
SET synchronous_commit = off;       -- acknowledge before flush (can lose ~3× wal_writer_delay)
```

`off` is useful for bulk loads and non-critical writes; it can lose recent transactions on crash.

---

## 5. Buffer Management

PostgreSQL has two cache layers:

1. **Shared buffers** (`shared_buffers`, typically 25% of RAM): PostgreSQL's own page cache.
2. **OS page cache**: the kernel caches data files; PostgreSQL relies on it for the rest.

```text
Backend → shared_buffers → OS page cache → disk
```

**Clock-sweep eviction:** shared buffers use a clock algorithm with usage counts, not strict LRU. The background writer flushes dirty pages gradually so checkpoints do not cause I/O spikes.

**Why not set `shared_buffers` to 90% of RAM?** Double caching: the OS also caches the files. A very large shared buffer set increases checkpoint and recovery time without proportional benefit. 25% is the common starting point; tune with `pg_stat_bgwriter` and cache hit ratios.

---

## 6. Indexes

| Index | Best for | Notes |
|---|---|---|
| **B-tree** | Equality, range, ordering | Default; Lehman-Yao concurrency; deduplication since PG 13 |
| **Hash** | Equality only | Smaller than B-tree for long keys; not WAL-logged before PG 10 |
| **GIN** | Arrays, JSONB, full-text, trigrams | Inverted index; fast multi-key lookup, slower updates |
| **GiST** | Geometry, ranges, nearest-neighbor | Extensible; used by PostGIS |
| **SP-GiST** | Non-balanced structures (quadtree, radix) | Good for phone numbers, IP ranges |
| **BRIN** | Very large, naturally ordered tables | Tiny index; min/max per block range |
| **Bloom** | Multi-column equality | Probabilistic; avoids many separate indexes |

**Covering indexes:** `INCLUDE (col)` stores non-key columns in the index for index-only scans. This trades index size for avoiding heap access.

**Partial indexes:** `WHERE status = 'active'` indexes only the rows you query. Smaller and faster for skewed data.

**Expression indexes:** `CREATE INDEX ON users (lower(email))` supports case-insensitive lookups. The query must use the same expression.

**Index bloat:** indexes accumulate dead entries from updates/deletes. `REINDEX CONCURRENTLY` rebuilds without blocking writes; monitor with `pg_stat_user_indexes` and `pgstattuple`.

---

## 7. Partitioning

Declarative partitioning (range/list/hash) splits a logical table into physical partitions:

```sql
CREATE TABLE events (
    id          BIGSERIAL,
    tenant_id   UUID NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL,
    payload     JSONB
) PARTITION BY RANGE (created_at);

CREATE TABLE events_2026_12 PARTITION OF events
    FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
```

**Benefits:**

- **Pruning:** queries with a partition key scan only relevant partitions.
- **Maintenance:** vacuum, reindex, and archive per partition.
- **Bulk delete:** `DROP PARTITION` instead of a billion-row `DELETE`.

**Limits:**

- No global indexes across partitions (each partition has its own).
- Unique constraints must include the partition key.
- Too many partitions (thousands) increase planning time and catalog overhead.
- Cross-partition joins can be slower; ensure the planner can prune.

**Sharding** (Citus, application-level, or foreign data wrappers) is a separate step. Exhaust vertical scaling, read replicas, and partitioning before sharding.

---

## 8. Replication

### Physical streaming replication

- The primary streams WAL to standbys.
- The standby applies WAL continuously; it is a block-level copy.
- Supports **synchronous** mode (`synchronous_standby_names`) for zero-loss failover at the cost of commit latency.
- Read-only queries on the standby are allowed; they see a slightly stale snapshot.

### Logical replication

- Publishes row-level changes for selected tables.
- The subscriber applies them via a replication slot.
- Supports cross-version replication and selective tables.
- Does **not** replicate DDL, sequences, or large objects (handle separately).
- Used for CDC, zero-downtime upgrades, and fan-out to analytics.

### Failover

| Tool | Mechanism | RTO |
|---|---|---|
| Patroni + etcd/Consul | Leader lease, automated promotion | 10–30 s |
| repmgr | Witness/quorum, manual or automatic | 10–60 s |
| Cloud managed (RDS/Aurora/Cloud SQL) | Provider-managed | 30–120 s |

**Split-brain:** a primary that loses its lease may still accept writes if clients can reach it. Fencing (STONITH, network isolation, or a consensus-backed leader lease) is required. Patroni handles this with a distributed configuration store; DIY failover scripts usually do not.

**Replication slots** retain WAL until the consumer acknowledges it. An abandoned slot can fill the disk. Monitor `pg_replication_slots` and set `max_slot_wal_keep_size`.

---

## 9. Extensions That Change the Decision

| Extension | What it adds | When it changes the architecture |
|---|---|---|
| **PostGIS** | Geometry/geography types, spatial indexes | Replaces a separate geospatial service for moderate scale |
| **pgvector** | Vector columns, HNSW/IVFFlat indexes | Replaces a vector DB under ~10M vectors |
| **TimescaleDB** | Hypertables, compression, continuous aggregates | Replaces a time-series DB for moderate ingestion |
| **Citus** | Distributed tables, sharding, parallel query | Enables horizontal scale without app-level sharding |
| **pg_partman** | Partition automation | Makes time-based partitioning operable |
| **pg_stat_statements** | Query normalization and stats | Essential for tuning |
| **pgcrypto** | Hashing/encryption functions | Avoids app-side crypto for simple cases |

**Caution:** extensions add upgrade and operational complexity. A vector index in PostgreSQL is convenient, but at 100M+ vectors a dedicated system will win on latency and cost.

---

## 10. Architecture Diagram

```mermaid
graph TD
    C[Clients] --> PB[PgBouncer<br/>transaction pooling]
    PB --> P[Primary<br/>postmaster + backends]
    P --> SB[(Shared Buffers)]
    P --> WAL[(WAL)]
    WAL -->|streaming| R1[Sync Replica]
    WAL -->|streaming| R2[Async Replica]
    P -->|checkpoint| D[(Data Files)]
    R1 -->|read queries| C
    R2 -->|read queries / analytics| C
    P --> AV[Autovacuum Workers]
    P --> BG[Background Writer]
    P --> CK[Checkpointer]
```

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Do you understand MVCC?** Updates create new tuples; readers see snapshots; vacuum reclaims dead versions; long transactions cause bloat.
2. **Can you explain durability?** WAL before data, `synchronous_commit`, checkpoints, crash recovery, replication lag.
3. **Do you know why connections are expensive?** Process-per-connection, memory per backend, PgBouncer.
4. **Can you scale it?** Vertical first, read replicas, partitioning, then sharding (Citus/app-level). Know the limits.
5. **Do you know the operational failure modes?** Bloat, wraparound, replication slot disk fill, failover split-brain, lock contention.

**30-second answer:**

> "PostgreSQL is a CP relational database with MVCC and WAL. Updates write new row versions, so vacuum is mandatory and long transactions cause bloat. Durability comes from WAL; synchronous commit trades latency for zero loss. It scales vertically and with read replicas, then partitioning, then sharding. Each connection is a process, so I pool with PgBouncer. The hard operational problems are vacuum, connection storms, replication lag, and failover fencing — not query syntax."
