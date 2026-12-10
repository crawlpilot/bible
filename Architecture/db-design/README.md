# Database Design

> **The schema outlives the service. The index outlives the query.**
>
> Code is rewritten every few years; a table with two billion rows and a bad primary key is a tax the company pays for a decade. This folder covers the physical decisions that are expensive to reverse.

**Reading time:** 60 seconds to pick a document, 45 minutes to design a table end to end.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The three decisions](#the-three-decisions) | The defaults and when to reverse them |
| **⏱️ 10 minutes** | [Schema and index design](schema-and-index-design.md) | Access-pattern-first design with a cost model |
| **🧠 45 minutes** | [Schema](schema-and-index-design.md) + [isolation](isolation-levels-and-write-skew.md) + [migration](migration-runbook.md) | The physical model, the concurrency model, and the change plan |

### 🧭 Your Progress

- [ ] Queries before tables
- [ ] The index set and its write cost
- [ ] The isolation level and the invariant
- [ ] The lock, or the conditional write
- [ ] The connection budget
- [ ] The migration sequence
- [ ] The event log, if history matters

---

## Documents

| File | Topic | What it answers |
|---|---|---|
| [schema-and-index-design.md](schema-and-index-design.md) | Query-list-first design, selectivity, key and type choices, composite column order, partial and covering indexes, write amplification, partitioning, pagination, and schema change | Why is the query slow, and what does the fix cost in writes and cache? |
| [isolation-levels-and-write-skew.md](isolation-levels-and-write-skew.md) | The anomaly ladder, engine-by-engine behaviour, SSI, the four fixes, and the retry budget | Two transactions, different rows, both commit — how is the invariant broken? |
| [optimistic-locking.md](optimistic-locking.md) | Version-based conflict detection, CAS, ORM support, retry logic | How do concurrent writers detect a conflict without holding a lock? |
| [pessimistic-locking.md](pessimistic-locking.md) | `SELECT FOR UPDATE`, shared vs exclusive, deadlock detection, when to commit first | When is holding a lock cheaper than retrying? |
| [row-level-locking.md](row-level-locking.md) | Lock granularity, InnoDB gap locks, MVCC vs lock-based, HOT updates in PostgreSQL | How does the engine actually lock a row, and what does it cost? |
| [connection-pooling-and-transactions.md](connection-pooling-and-transactions.md) | Little's Law, fleet connection budgets, pooler modes, transaction lifetime, and the exhaustion incident | Why does a healthy database time out every request? |
| [event-sourced-schemas.md](event-sourced-schemas.md) | The event envelope, projections, checkpoints, snapshots, schema evolution, and PII erasure | When does the log beat the row, and what does it cost? |
| [migration-runbook.md](migration-runbook.md) | Six phases, the lock budget, a lag-throttled backfill, and failed-backfill recovery | How do you change a 2B-row table without downtime? |

---

## The Three Decisions

| Decision | Default | Reverse when |
|---|---|---|
| **Key type** | bigint, or UUIDv7 if IDs are generated outside one writer | IDs must be unguessable and are public — keep a UUID unique column, cluster on a time-ordered key |
| **Locking** | Optimistic, with a bounded retry loop | Contention is high and retries are expensive or user-visible |
| **Indexing** | Five indexes on the top queries, no more | The table is read-only, or a query needs a covering index badly enough to pay the write |

### The Fourth Decision, Added in This Pass

| Decision | Default | Reverse when |
|---|---|---|
| **Isolation** | Read Committed plus conditional writes | The invariant spans rows and cannot be materialized |

---

## The Decision Map

```mermaid
flowchart LR
    Q[Query list] --> S[Schema and indexes]
    S --> I{Invariant<br/>spans rows?}
    I -->|no| C[Conditional write]
    I -->|yes| M[Materialize conflict]
    M -->|too hot| R[Serializable + retry]
    S --> P[Connection budget]
    P --> G[Deployable]
    G --> MIG[Six-phase migration]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class Q client
    class S,G,MIG write
    class I,M,R storage
    class C,P read
```

**What to notice:** the schema is not the whole design. The invariant decides the concurrency mechanism, and the connection budget decides whether the design survives its own traffic.

---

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

---

## The Five Numbers to Remember

```text
6M orders/day × 400 B        = 2.4 GB/day = 876 GB/year
5 indexes × 105 GB           = 525 GB/year
Writes per insert            = 1 heap + 5 index entries = 6
2.19B rows/year              = index sizes measured in billions
1,000 tx/s × 5 ms            = 5 connections before the tail
```

Every index is a read optimization paid for by every write. Every connection is held for the length of a transaction. Both are budget decisions, not style preferences.

---

## How to Use This Section

- Write the query list before the DDL: frequency, latency target, predicate, sort.
- Estimate selectivity for each predicate. Above 5–10%, a B-tree is usually ignored.
- Order composite columns equality → range → sort, then verify with `EXPLAIN (ANALYZE, BUFFERS)` on realistic volume.
- Compute the write amplification and the cache footprint before adding the sixth index.
- Name the one-way doors: partition key, tenancy model, and primary key type.
- For every invariant that spans rows, choose a materialized conflict or serializability — not a row lock.
- Size the pool with Little's Law, including the tail, and divide the fleet budget by the instance count.
- For every schema change, state how it runs while serving traffic and how it rolls back.

---

## Gap Status

| Gap | Status | Where it now lives |
|---|---|---|
| Isolation levels and write skew with a worked anomaly | Closed | [Isolation levels](isolation-levels-and-write-skew.md) |
| Connection pooling and transaction lifetime | Closed | [Connection pooling](connection-pooling-and-transactions.md) |
| Event-sourced and append-only schemas | Closed | [Event-sourced schemas](event-sourced-schemas.md) |
| A migration runbook with failed-backfill recovery | Closed | [Migration runbook](migration-runbook.md) |

### What Is Still Open

| Gap | Why it matters | Next step |
|---|---|---|
| Partitioning in practice | The partitioning section is conceptual; no worked rebalancing | Add a partition-migration walkthrough with a hot-partition fix |
| Index bloat and vacuum operations | Bloat is mentioned, not operated | Add a runbook for detecting and repairing bloat |
| Multi-tenant row-level security | Tenancy is a one-way door, but enforcement is thin | Add a tenancy-pattern comparison with RLS examples |
| Query-plan regression testing | `EXPLAIN` is manual | Add a plan-diff gate to CI |

---

## Cross-References

- [Consistency models](../distributed-systems/consistency-models.md) — write skew, isolation levels, and the anomalies locking prevents
- [CAP and PACELC](../distributed-systems/cap-and-pacelc.md) — the guarantee the database actually provides
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — when a lock would have to span services
- [Partitioning strategies](../distributed-systems/partitioning-strategies.md) — sharding and cross-shard locking
- [Write-ahead log](../distributed-systems/write-ahead-log-and-storage-internals.md) — why a write costs what it costs
- [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md) — expand-contract in full
- [Schema and index design](schema-and-index-design.md) — the physical cost model

---

### Confidence Check

- [ ] 1 — I can write the query list before the DDL
- [ ] 2 — I can size an index and its write cost
- [ ] 3 — I can choose an isolation level for an invariant
- [ ] 4 — I can budget connections with Little's Law
- [ ] 5 — I can run a schema change without downtime

---

*Calibrated to: Principal Engineer data interviews — a query list, an index budget, an isolation level, and a migration that can be rolled back.*
