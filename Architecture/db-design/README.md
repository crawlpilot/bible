# Database Design

> **The schema outlives the service. The index outlives the query.**
>
> Code is rewritten every few years; a table with two billion rows and a bad primary key is a tax the company pays for a decade. This folder covers the physical decisions that are expensive to reverse.

## Documents

| File | Topic | What it answers |
|---|---|---|
| [schema-and-index-design.md](schema-and-index-design.md) | Query-list-first design, selectivity, key and type choices, composite column order, partial and covering indexes, write amplification, partitioning, pagination, and schema change | Why is the query slow, and what does the fix cost in writes and cache? |
| [optimistic-locking.md](optimistic-locking.md) | Version-based conflict detection, CAS, ORM support, retry logic | How do concurrent writers detect a conflict without holding a lock? |
| [pessimistic-locking.md](pessimistic-locking.md) | `SELECT FOR UPDATE`, shared vs exclusive, deadlock detection, when to commit first | When is holding a lock cheaper than retrying? |
| [row-level-locking.md](row-level-locking.md) | Lock granularity, InnoDB gap locks, MVCC vs lock-based, HOT updates in PostgreSQL | How does the engine actually lock a row, and what does it cost? |

## The Three Decisions

| Decision | Default | Reverse when |
|---|---|---|
| **Key type** | bigint, or UUIDv7 if IDs are generated outside one writer | IDs must be unguessable and are public — keep a UUID unique column, cluster on a time-ordered key |
| **Locking** | Optimistic, with a bounded retry loop | Contention is high and retries are expensive or user-visible |
| **Indexing** | Five indexes on the top queries, no more | The table is read-only, or a query needs a covering index badly enough to pay the write |

## Optimistic vs Pessimistic, in One Screen

```text
Low contention, mostly reads, retries are cheap?
  → Optimistic locking (no locks held; check the version at commit)

High contention, write-heavy, retry is expensive or unacceptable?
  → Pessimistic locking (hold the lock for the transaction)

Multiple rows in one transaction, need exclusive access to a range?
  → Pessimistic plus row-level locks, with an index that supports the predicate

Cross-service boundary?
  → Neither. Use a reservation, a saga, or an idempotent command.
```

**The trap:** optimistic locking under high contention turns into a retry storm. If 200 writers compete for one row, the loser retries and loses again. Measure the conflict rate before choosing; above roughly 10% conflicts, pessimistic or a partitioned counter is usually cheaper.

## The Four Numbers to Remember

```text
6M orders/day × 400 B        = 2.4 GB/day = 876 GB/year
5 indexes × 105 GB           = 525 GB/year
Writes per insert            = 1 heap + 5 index entries = 6
2.19B rows/year              = index sizes measured in billions
```

Every index is a read optimization paid for by every write. The cap is a budget decision, not a style preference.

## How to Use This Section

- Write the query list before the DDL: frequency, latency target, predicate, sort.
- Estimate selectivity for each predicate. Above 5–10%, a B-tree is usually ignored.
- Order composite columns equality → range → sort, then verify with `EXPLAIN (ANALYZE, BUFFERS)` on realistic volume.
- Compute the write amplification and the cache footprint before adding the sixth index.
- Name the one-way doors: partition key, tenancy model, and primary key type.
- For every schema change, state how it runs while serving traffic.

## Gap List

- A dedicated treatment of isolation levels and write-skew with a worked anomaly
- Connection pooling and transaction lifetime at high concurrency
- Event-sourced and append-only schemas, and when they beat mutable rows
- A migration runbook with a failed-backfill recovery

## Cross-References

- [Consistency models](../distributed-systems/consistency-models.md) — write skew, isolation levels, and the anomalies locking prevents
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — when a lock would have to span services
- [Partitioning strategies](../distributed-systems/partitioning-strategies.md) — sharding and cross-shard locking
- [Write-ahead log](../distributed-systems/write-ahead-log-and-storage-internals.md) — why a write costs what it costs
- [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md) — expand-contract in full
- [Schema and index design](schema-and-index-design.md) — the physical cost model
