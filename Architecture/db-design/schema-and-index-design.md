# Schema and Index Design

> **Every index makes a read faster and a write slower. Nobody remembers the write.**
>
> At 6M orders a day, a missing index is a four-second query and an extra index is a terabyte of storage and a slower insert. Both are architecture decisions, not DBA chores.

**Scale of the worked example:** 6M orders/day · 2.19B rows/year · 200 inserts/s peak<br>
**Target:** Principal / Staff Engineer — any system where the database is the bottleneck<br>
**Decision:** table shape, key type, index set, and what not to index<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Write-ahead log](../distributed-systems/write-ahead-log-and-storage-internals.md) · [Partitioning](../distributed-systems/partitioning-strategies.md) · [Optimistic locking](optimistic-locking.md) · [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md)

> [!NOTE]
> This page assumes PostgreSQL semantics and generalizes to MySQL and managed equivalents. The numbers are stated assumptions for a mid-size commerce system, chosen so the arithmetic is checkable.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | State the index trade-off with numbers |
| **⏱️ 10 minutes** | [Level 1](#level-1--start-from-the-queries) + [Level 2](#level-2--the-index-set) | Design an index set from access patterns |
| **🧠 45 minutes** | The full page + [the cost model](#23-the-cost-model) | Defend the schema and the write amplification |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] Queries before tables
- [ ] Key and type choices
- [ ] The index set
- [ ] The cost model
- [ ] Partitioning and pagination
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Schemas are usually designed from an entity model, then indexes are added when a query is slow. By then the table is a terabyte, the slow query is in production, and the index that fixes it costs an hour of write blocking to build.

**Solution.** Design from the **access patterns**: list every query, its frequency, and its latency target before writing the DDL. Choose the primary key for locality, the column types for size, and the index set for the top queries only. Then compute the write amplification and the cache footprint and decide whether you can afford it.

**Hardest part.** Saying no. A database can support maybe five to eight indexes on a hot table before writes and cache suffer. Every additional index is a query someone wanted and a write everyone pays for.

**One sentence.** *Index for the queries you have, not the queries you might have.*

> [!IMPORTANT]
> The primary key is a physical decision, not a modeling formality. A random UUID primary key doubles index size and halves page fill compared with a time-ordered key, and you pay that cost on every insert for the life of the table.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Orders per day | **6M rows, ~2.4 GB/day** | 876 GB/year before indexes |
| Rows per year | **2.19B** | Indexes are sized in billions of entries |
| Index set | **5 indexes, ~304 GB/year total** | Each adds a write; the set is a budget, not a free read win |
| Write amplification | **6 writes per insert** | 1 heap + 5 index entries |
| Query without index | **4–8 s at 2.6 TB** | The difference between an SLO and an outage |

---

## The Big Picture

```mermaid
flowchart LR
    Q[Query list<br/>frequency + SLI] --> S[Selectivity<br/>estimate]
    S --> I[Index type<br/>B-tree, BRIN, GIN]
    I --> O[Column order<br/>equality, range, sort]
    O --> C[Cost check<br/>writes + cache]
    C --> V[Verify<br/>EXPLAIN at scale]
    V -.->|too expensive| Q

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class Q client
    class S,I,O write
    class C,V read
```

**The loop is the design.** Index design is not a one-time act; it is a negotiation between the read latency target and the write and storage budget, repeated whenever the query mix changes.

### Follow One Slow Query

| Time | What happens | Where |
|---|---|---|
| **T+0** | Customer opens order history; request hits the API | Edge |
| **T+5 ms** | Query: `WHERE customer_id = ? ORDER BY created_at DESC LIMIT 20` | App |
| **T+6 ms** | No composite index; planner chooses a bitmap scan on `customer_id` | Planner |
| **T+6 ms** | 4,200 matching rows fetched, then sorted | Executor |
| **T+4,100 ms** | 20 rows returned after a 4.1 s sort | DB |
| **T+4,200 ms** | Request times out at the gateway; customer retries | Client |
| **T+4,300 ms** | Retry adds a second identical scan | DB |

**What to notice:** the query is correct and the index exists — on `customer_id` alone. The problem is the sort. A composite index `(customer_id, created_at DESC)` returns the rows already ordered, and the scan stops after 20.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Which indexes?** | Add one per slow query | Design from the ranked query list; cap at 5–8 per hot table |
| 2 | **Which primary key?** | UUIDv4 because distributed | Time-ordered key (bigint or UUIDv7) for locality |
| 3 | **How do you change it later?** | `ALTER TABLE` and hope | Expand-contract, `CONCURRENTLY`, shadow verification |

> [!NOTE]
> **Interview lens:** The interviewer is testing whether you can connect a schema choice to a physical cost. "UUIDs are better for distributed systems" is a design slogan; "UUIDv4 costs 30–50% more index pages because inserts are random" is an answer.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why start from queries rather than from a normalized entity model?</summary>

Because normalization tells you how to avoid anomalies, not how the data will be read. A fully normalized schema with no indexes is correct and unusable at scale. Starting from the query list forces you to name the access paths first, then normalize within them and denormalize deliberately where a join would be too expensive.

</details>

<details>
<summary>Why is a random UUID primary key expensive?</summary>

Because inserts land at random positions in the B-tree. Pages fill to roughly 50–70% instead of 90%, and every insert can split a page and cause random I/O. A time-ordered key appends to the rightmost page, which is cache-resident and cheap. The key is also 16 bytes instead of 8, which doubles the index entry size and every secondary index that includes it.

</details>

<details>
<summary>What is the one sentence that captures the discipline?</summary>

*Index for the queries you have, not the queries you might have.*

</details>

---

## Level 1 — Start From the Queries

> 🧮 **Goal:** Turn a product surface into a ranked query list with selectivity and latency targets.

### 1.1 The Query List

Write this before the DDL. Every row becomes an index decision.

| ID | Query | Frequency | Target p99 | Predicate | Sort |
|---|---|---:|---:|---|---|
| Q1 | Fetch one order | 400/s | 5 ms | `order_id = ?` | — |
| Q2 | Customer order history | 120/s | 50 ms | `customer_id = ?` | `created_at DESC` |
| Q3 | Ops queue: pending > 5 min | 2/s | 200 ms | `status = 'PENDING' AND updated_at < ?` | `updated_at` |
| Q4 | Seller dashboard, 30 days | 60/s | 100 ms | `seller_id = ? AND created_at >= ?` | `created_at DESC` |
| Q5 | Finance daily total | 1/5 min | 5 s | `created_at` range | — |
| Q6 | Full-text product search | — | — | not this table | — |

**Q6 is on the list to be rejected.** It belongs in a search engine, not in a GIN index on a 2-billion-row table. Writing down what the table will not serve is part of the design.

### 1.2 Selectivity

Selectivity is the fraction of rows a predicate returns. The lower the fraction, the more useful a B-tree index.

| Predicate | Distinct values | Rows per day | Selectivity | Index? |
|---|---:|---:|---:|---|
| `order_id` | 6M/day | 1 | **0.00000005%** | Yes, primary key |
| `customer_id` | 50M | 0.12 | **~0.01%** of a customer's lifetime | Yes, composite |
| `seller_id` | 1M | 7.8 lines | **~0.001%** per month | Yes, on `order_lines` |
| `status` | 4 | 1.5M | **25%** | No — partial index instead |
| `created_at` | 6M/day | 6M | **100%** per day | BRIN or partition |

**Assumption:** `order_lines` averages 1.3 lines per order, so 6M orders/day produces 7.8M line rows/day. The seller index is on `order_lines`, not `orders`, because a seller fulfills lines.

**The crossover.** A B-tree index is usually chosen below roughly 5–10% selectivity. Above that, a sequential scan reads fewer pages than the index plus heap lookups, especially when the rows are not clustered. The exact point depends on correlation and cache, which is why you verify with `EXPLAIN (ANALYZE, BUFFERS)` on realistic volume.

### 1.3 Key and Type Choices

| Choice | Options | Recommendation | Why |
|---|---|---|---|
| **Primary key** | bigint, UUIDv4, UUIDv7/ULID | bigint if single-writer; **UUIDv7** if generated anywhere | Locality; 8 vs 16 bytes |
| **Money** | float, numeric, bigint minor units | **bigint minor units + currency** | Float is wrong; numeric is slower |
| **Timestamps** | `timestamp`, `timestamptz` | **`timestamptz`, stored UTC** | Time zones are a correctness bug |
| **Status** | native enum, `CHECK`, lookup table | **lookup table or `CHECK`** | Native enums cannot drop values |
| **JSON** | `json`, `jsonb` | **`jsonb`** | Binary, indexable, deduplicated keys |
| **Soft delete** | `deleted_at`, `is_deleted` | **`deleted_at timestamptz`** | Carries when, enables partial indexes |
| **Text** | `varchar(n)`, `text` | **`text` + `CHECK`** | `varchar(n)` has no performance benefit in PostgreSQL |

**The primary key arithmetic:**

```text
Rows per year:            2.19B
bigint key:               8 B key + 6 B TID + ~14 B overhead  ≈ 28 B/entry
UUIDv4 key:              16 B key + 6 B TID + ~14 B overhead  ≈ 36 B/entry

Index size, bigint:       2.19B × 28 B =  61 GB
Index size, UUIDv4:       2.19B × 36 B =  79 GB
Page fill, sequential:    ~90%
Page fill, random:        ~60%
Effective UUID size:      79 GB / 0.6 × 0.9 ≈ 118 GB

Difference:               ~57 GB per index, on the primary key alone
```

Every secondary index that includes the key pays the 8-byte difference again. On a table with five indexes, the key choice is a few hundred gigabytes over three years.

> [!WARNING]
> "Use UUIDs so IDs are globally unique" is a correctness argument that is usually satisfied by a UUID **column** with a unique constraint, not by making it the **clustered primary key**. You can have distributed ID generation and good locality with UUIDv7.

### Predict Before You Scroll

> **Predict:** A team adds an index on `status` to speed up the ops queue. `status` has four values. What happens?

<details>
<summary>Reveal</summary>

The index is rarely chosen. With 25% selectivity, the planner estimates that a sequential scan is cheaper than an index scan plus 1.5M heap lookups. The index consumes ~105 GB/year, slows every insert, and does nothing for the query.

The correct design is a **partial index**: `CREATE INDEX ... ON orders (updated_at) WHERE status = 'PENDING'`. It contains only the pending rows — typically under 0.1% of the table — so it is small, fast, and nearly free to maintain. When an order leaves `PENDING`, the entry is removed.

</details>

### Checkpoint 2 — The Queries

<details>
<summary>Why is selectivity per day the wrong denominator for a customer query?</summary>

Because a customer's orders accumulate over years. The relevant measure is how many rows match for one customer across the whole retention period, since that is what the index must scan before sorting or limiting. A predicate can return 0.12 rows per day and still match 400 rows over three years.

</details>

<details>
<summary>Why is a partial index better than a full index for a work queue?</summary>

Because the queue only cares about rows in a small set of states. A partial index contains only those rows, so it is orders of magnitude smaller, fits in cache, and is only maintained for the rows that matter. It also encodes the query's intent in the schema.

</details>

---

## Level 2 — The Index Set

> 🏗️ **Goal:** Choose one index per top query, order the columns correctly, and compute what it costs.

### 2.1 The Index Set

| Query | Index | Type | Size/year | Why |
|---|---|---|---:|---|
| Q1 | `PRIMARY KEY (order_id)` | B-tree | ~61 GB | Point lookup |
| Q2 | `(customer_id, created_at DESC)` | B-tree | ~105 GB | Equality then sort; index-only scan possible |
| Q3 | `(updated_at) WHERE status = 'PENDING'` | Partial B-tree | **< 1 GB** | Tiny; only live queue rows |
| Q4 | `(seller_id, created_at DESC)` on `order_lines` | B-tree | ~137 GB | Seller dashboard |
| Q5 | `BRIN (created_at)` | BRIN | **~200 MB** | Physically ordered by time; range scans |
| — | `(status)` full index | **rejected** | 105 GB | 25% selectivity; planner ignores it |

**Five indexes, ~304 GB/year, plus ~200 MB of BRIN.** The BRIN is effectively free because it stores one summary per block range rather than one entry per row.

### 2.2 Column Order

The rule for a composite B-tree: **equality first, then range, then sort.** A counterexample makes it concrete.

| Index | Q2 performance | Why |
|---|---|---|
| `(customer_id, created_at DESC)` | **2 ms** | Equality narrows, then the index is already sorted |
| `(created_at DESC, customer_id)` | 180 ms | Range scan over all customers, then filter |
| `(customer_id)` only | 4,100 ms | Fetch and sort 4,200 rows |
| `(customer_id, created_at DESC) INCLUDE (total, status)` | **1 ms** | Index-only scan; no heap access |

**The `INCLUDE` clause** adds payload columns to the leaf pages without making them part of the key. The index can then answer the query without visiting the heap, which is the difference between 2 ms and 1 ms at high cache pressure — and between 20 ms and 200 ms when the heap is cold.

### 2.3 The Cost Model

```text
Table:        6M rows/day × 400 B = 2.4 GB/day = 876 GB/year
Indexes:      PK 61 + Q2 105 + Q4 137 + BRIN 0.2 ≈ 304 GB/year
Total:        ~1.18 TB/year; ~3.5 TB over 3 years

Writes per insert:  1 heap + 5 index entries = 6 B-tree modifications
At 200 inserts/s:   1,200 index modifications/s
Each modification:  a page read (cached) + a page write (WAL + dirty page)

Write latency:      +10–20% per additional index on a hot table
Cache:              128 GB buffer pool
Working set:        last 30 days = 72 GB table + 25 GB indexes = 97 GB
                    → ~76% of the pool, leaving 31 GB for joins, vacuum, and other tables
```

**The cache is the real budget.** A 128 GB buffer pool holding a 97 GB hot set leaves 31 GB for joins, vacuum, and the other tables in the system. That is why the index count is capped: every index competes for the same pages as the heap.

### 2.4 What Not to Index

| Anti-pattern | Why it looks right | Why it fails |
|---|---|---|
| Index every foreign key | "Joins need indexes" | Only if the query filters or joins on it; unused indexes cost writes |
| Index every filterable column | "Reports might use it" | Each one costs ~105 GB/year and a write |
| Low-cardinality column alone | "Status filters are common" | 25% selectivity; planner ignores it |
| Duplicate index | "It was created twice by mistake" | Pure write cost; find with `pg_stat_user_indexes` |
| Index on `lower(email)` and `email` | "Case-insensitive login" | Keep one functional index, not both |
| GIN on a hot table | "Search is convenient" | Write amplification and slow updates; use a search engine |

**Finding unused indexes:**

```sql
SELECT relname, indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid))
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;
```

An index with zero scans over a full business cycle is a write tax with no reader.

### Choose the Index Strategy

> **Question:** A dashboard needs `WHERE seller_id = ? AND status = 'SHIPPED' AND created_at >= ?` ordered by `created_at DESC`. Which index?

| Option | Index |
|---|---|
| **A** | `(seller_id)` |
| **B** | `(seller_id, status, created_at DESC)` |
| **C** | `(seller_id, created_at DESC) WHERE status = 'SHIPPED'` |
| **D** | `(created_at DESC, seller_id, status)` |

<details>
<summary>Reveal the answer</summary>

**C.** It uses the two equality predicates — `seller_id` in the key and `status` in the partial predicate — then sorts by `created_at` for free. It is also much smaller than B because it only contains shipped rows.

A works but sorts; B works and is a reasonable general-purpose choice if the dashboard also filters other statuses. D is the classic wrong order: the leading range column prevents the equality columns from narrowing the scan. The decision between B and C is whether the partial index's narrower scope is worth having a separate index per status.

</details>

### Checkpoint 3 — The Index Set

<details>
<summary>Why does column order matter so much?</summary>

A B-tree can only use a prefix of its columns efficiently. With `(customer_id, created_at)`, the engine seeks to one customer and then walks the already-sorted entries. With `(created_at, customer_id)`, it must scan every customer's rows in the time range and filter. Same columns, same data, 90× difference.

</details>

<details>
<summary>When is a BRIN index better than a B-tree?</summary>

When the column is naturally correlated with physical row order, such as an append-only timestamp. BRIN stores min/max summaries per block range, so it is thousands of times smaller, and a range scan can skip most of the table. It is useless if the data is randomly ordered, because every block range contains every value.

</details>

<details>
<summary>Why cap the number of indexes?</summary>

Because each index adds a write on every insert and update, consumes buffer-pool pages, and needs vacuum. On a hot table the practical limit is about five to eight before write latency and cache pressure outweigh the read benefit. The cap forces prioritization instead of accumulation.

</details>

---

## Level 3 — Scale, Change, and the Traps

> 🔬 **Goal:** Survive the follow-ups on partitioning, migrations, and the schema choices that become permanent.

### 3.1 Partitioning

At 2.6 TB and 2.19B rows a year, a single table is workable but painful: vacuum takes hours, index builds block, and deleting old data is a mass `DELETE`.

**Partition by month** on `created_at`:

| Property | Single table | Monthly partitions |
|---|---|---|
| Retention | `DELETE` 6M rows/day, bloat, vacuum | `DROP PARTITION` in seconds |
| Index size | One 105 GB index | 36 × ~3 GB, only recent ones cached |
| Query planning | Simple | Pruning must match the partition key |
| Constraint | — | Unique keys must include the partition key |
| Vacuum | Whole table | Per partition, parallelizable |

**The unique-key trap.** A partitioned table's primary key must include the partition key. If `order_id` is globally unique but `created_at` is the partition key, the primary key becomes `(order_id, created_at)`, and every foreign key must carry both. That is a schema-wide decision, not a local one — it is a one-way door.

**Partition count.** Keep it under a few hundred. Thousands of partitions slow planning and consume file descriptors. Monthly partitions for three years is 36; daily would be 1,095 and is usually a mistake.

### 3.2 Pagination

| Approach | Query | Cost at page 500 | Problem |
|---|---|---|---|
| Offset | `LIMIT 20 OFFSET 10000` | Scans 10,020 rows | Cost grows linearly with page |
| Keyset | `WHERE (created_at, id) < (?, ?) LIMIT 20` | Scans 20 rows | Constant, needs a stable sort key |
| Cursor | Opaque token encoding the last key | Scans 20 rows | Same, plus an API contract |

```sql
-- Offset: 10,020 rows read to return 20
SELECT * FROM orders WHERE customer_id = $1
ORDER BY created_at DESC LIMIT 20 OFFSET 10000;

-- Keyset: 20 rows read, index-backed
SELECT * FROM orders WHERE customer_id = $1
  AND (created_at, order_id) < ($2, $3)
ORDER BY created_at DESC, order_id DESC LIMIT 20;
```

**Keyset pagination requires a tiebreaker.** `created_at` is not unique; two orders in the same millisecond can be skipped or repeated. Add `order_id` to the sort and the cursor.

### 3.3 Schema Changes at 2.6 TB

| Change | Naive | Safe |
|---|---|---|
| Add a nullable column | `ALTER TABLE` | Instant in modern PostgreSQL; still verify |
| Add a column with a default | Rewrite 2.6 TB | Add nullable, backfill in batches, set default |
| Add an index | `CREATE INDEX` blocks writes | `CREATE INDEX CONCURRENTLY` |
| Change a type | `ALTER TYPE` rewrites | New column, dual-write, backfill, swap |
| Drop a column | Instant, but breaks readers | Stop reading first, then drop |
| Add a constraint | Full scan and lock | `NOT VALID`, then `VALIDATE CONSTRAINT` |

```text
CREATE INDEX on 876 GB:      30–90 minutes, blocks writes
CREATE INDEX CONCURRENTLY:   2–3× longer, does not block writes
Backfill at 5,000 rows/s:    2.19B rows = 122 hours = 5 days
Backfill at 20,000 rows/s:   30 hours, with more replication lag
```

**The backfill rate is a replication decision.** Every batch is a write that the replicas must apply. Running at full speed creates lag that breaks read-your-writes for customers. Throttle to a rate the replicas can absorb, and measure lag, not throughput.

### 3.4 The Choices That Become Permanent

| Choice | Reversible? | Cost to change later |
|---|---|---|
| Partition key | **One-way** | Full rewrite with downtime or a dual-write migration |
| Primary key type | Expensive | Rewrite every index and every foreign key |
| Event/row identifier format | **One-way** for consumers | Every downstream system must migrate |
| Status encoding | Moderate | Data migration plus all readers |
| Money representation | Expensive | Every calculation and report |
| Soft-delete convention | Moderate | Queries and indexes must be audited |
| Tenancy model | **One-way** at scale | Data residency and noisy-neighbor isolation |

> [!CAUTION]
> The partition key and the tenancy model are the two schema decisions most often made casually and reversed never. A shared-schema multi-tenant table with no `tenant_id` in the leading index position cannot be split later without a full rewrite and a maintenance window.

### 3.5 Multi-Tenancy

| Model | Isolation | Cost | Use when |
|---|---|---|---|
| Shared schema, `tenant_id` column | Low | Lowest | Thousands of small tenants |
| Schema per tenant | Medium | Medium | Hundreds of tenants, per-tenant backup |
| Database per tenant | High | Highest | Regulated or very large tenants |

**If shared schema, `tenant_id` leads every index.** A query that filters by tenant but scans a globally ordered index reads pages for every tenant, and the cache thrashes. The leading column is what makes the index tenant-local.

### Interviewer Interrupt

> **Interviewer:** "The order history query is slow. Just add an index on `customer_id`, right?"

<details>
<summary>Model answer</summary>

That index probably already exists, and it is not the problem. The query filters by customer and sorts by `created_at` descending with a limit of 20. A single-column index finds the customer's rows but then has to fetch and sort all of them — about 4,200 rows over three years. The composite `(customer_id, created_at DESC)` returns them already ordered, so the scan stops after 20.

Then I would check the plan. If it is still hitting the heap, add the projected columns with `INCLUDE` so it becomes an index-only scan. And I would build it `CONCURRENTLY`, because the table is 876 GB and a blocking build is an outage.

</details>

### Decision Fork: Single Table or Partition Now?

> **Choose:** The table is 300 GB and growing 2.4 GB/day. Do you partition now or wait until it hurts?

<details>
<summary>Reveal the recommendation</summary>

Partition before you need it, while the table is small enough to migrate in a maintenance window, and before the partition key is baked into every foreign key. At 300 GB the rewrite is hours; at 3 TB it is days and needs a dual-write migration.

Reverse this if the table will plateau — a reference table, a per-tenant table with a bounded size, or a system being retired. Partitioning adds planning complexity, a unique-key constraint, and operational work; it is not free.

</details>

### Debug the Design

> **Scenario:** A candidate designs an `orders` table with a UUIDv4 primary key, a `status` column with an index on it, `FLOAT` for the total, `timestamp` without time zone, an index on every foreign key, and offset pagination. The table will hold 2 billion rows. Find the bugs.

<details>
<summary>Reveal the bugs</summary>

1. **UUIDv4 primary key.** Random inserts give ~60% page fill, 16-byte keys, and random I/O. Use bigint or UUIDv7 for locality, or keep UUIDv4 as a unique column with a time-ordered clustered key.
2. **Index on `status`.** Four values means ~25% selectivity; the planner will ignore it and you pay 105 GB/year plus a write. Use a partial index for the states that matter.
3. **`FLOAT` for money.** Binary floating point cannot represent decimal amounts. Use bigint minor units with an explicit currency.
4. **`timestamp` without time zone.** Ambiguous across regions and daylight-saving transitions. Use `timestamptz` and store UTC.
5. **Index on every foreign key.** Only useful if queries filter or join on it. Unused indexes are pure write cost; audit `pg_stat_user_indexes`.
6. **Offset pagination.** Cost grows linearly with page number and produces duplicates or gaps when rows change. Use keyset pagination with a tiebreaker.
7. **No partition plan at 2B rows.** Vacuum, index builds, and retention all become multi-hour operations. Partition by time and plan the unique-key constraint before it is expensive to change.

</details>

### Checkpoint 4 — The Traps

<details>
<summary>Why does a partitioned table's primary key have to include the partition key?</summary>

Because the uniqueness constraint must be enforceable within each partition independently. If the key did not include the partition key, the database would have to check every partition on every insert, which defeats the purpose. The consequence is that foreign keys must carry both columns.

</details>

<details>
<summary>Why is a backfill rate a replication decision?</summary>

Because every batch is a write that replicas must apply. Running the backfill at full speed generates WAL faster than replicas can consume it, creating lag that breaks read-your-writes and makes failover lose data. The right rate is the one that keeps lag within the SLO, not the fastest possible.

</details>

<details>
<summary>What makes a schema decision a one-way door?</summary>

When changing it later requires rewriting data, every index, and every downstream consumer at once. Partition keys, primary key types, identifier formats, and tenancy models are typical. They deserve the most review because the cost of being wrong is paid by everyone.

</details>

---

## Failure Modes

| Failure | What the user sees | Detection | Fix |
|---|---|---|---|
| Missing index | 4 s page, timeouts | Slow query log, p99 by statement | Add the composite index `CONCURRENTLY` |
| Wrong column order | Slow despite an index | `EXPLAIN` shows a sort | Rebuild with equality first |
| Index bloat | Gradual slowdown, disk growth | Index size vs table size | `REINDEX CONCURRENTLY` |
| Unused indexes | Slow writes | `idx_scan = 0` | Drop them |
| Blocking index build | Write outage | Lock wait alerts | `CONCURRENTLY`, off-peak |
| Backfill lag | Stale reads, failover risk | Replica lag | Throttle, batch, resume |
| Partition planning | High planning time | `EXPLAIN` planning ms | Fewer partitions, pruning |
| Offset pagination | Slow deep pages | p99 by page number | Keyset pagination |
| Bloat from soft deletes | Table grows forever | Dead tuple ratio | Archive, partial indexes |
| Connection exhaustion | Timeouts under load | Pool saturation | Pooler, shorter transactions |

### Consistency Per Operation

| Operation | Guarantee | Why |
|---|---|---|
| Order insert | Durable on commit | Financial record |
| Order history read | Read-your-writes for the buyer | The customer must see their order |
| Seller dashboard | Eventual, seconds | Reporting |
| Finance total | Snapshot at a consistent point | The sum must reconcile |
| Search | Eventual, separate store | Not this table |

### Spot the Mistake

> A candidate says: "Add an index to every foreign key, because joins need indexes."

<details>
<summary>Answer</summary>

An index helps a join only when the query filters or joins on that column **and** the planner chooses a nested loop or index scan. Many foreign keys are never used as a predicate — they exist for referential integrity. Those indexes are pure cost: storage, a write on every insert, cache pressure, and vacuum work.

The right process is to read `pg_stat_user_indexes`, find indexes with zero scans over a full business cycle, and drop them. On a hot table, dropping two unused indexes can improve write latency more than adding one clever index improves reads.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Query-list-first design | Entity-model-first | Indexes follow access paths | The table is a pure reference set |
| bigint or UUIDv7 key | UUIDv4 | Locality and size | IDs must be unguessable and are exposed |
| 5 indexes, capped | Index per query | Write and cache budget | The table is read-only |
| Partial index for the queue | Full index on status | 25% selectivity is useless | Most rows are pending |
| BRIN for time ranges | B-tree on `created_at` | 500× smaller, data is time-ordered | Rows arrive out of order |
| Monthly partitions | Single table | Retention and vacuum | The table plateaus below 100 GB |
| Keyset pagination | Offset | Constant cost, stable | The UI needs random page access |
| `CONCURRENTLY` for builds | Plain `CREATE INDEX` | No write blocking | The table is small or offline |
| `tenant_id` leads indexes | Global indexes | Tenant-local cache | Single-tenant deployment |
| No GIN on the hot table | Full-text in the DB | Write amplification | The corpus is small |

---

## The 45-Minute Whiteboard Drill

Design the schema for an order history feature at 6M orders/day.

| Minutes | What to do | What the interviewer watches |
|---|---|---|
| 0–5 | List queries, frequencies, latency targets | Do you start from access patterns? |
| 5–12 | Choose key, types, and table shape | Do you connect key choice to physical cost? |
| 12–20 | Estimate selectivity per predicate | Can you do the arithmetic? |
| 20–30 | Propose the index set and column order | Do you reject a low-selectivity index? |
| 30–38 | Compute write amplification and cache | Do you know what the indexes cost? |
| 38–43 | Handle retention and pagination | Partitioning and keyset |
| 43–45 | State the one-way doors | Partition key and key type |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Process | DDL first | Queries mentioned | Ranked query list with SLIs |
| Keys | UUID because distributed | bigint | Time-ordered key with the page-fill math |
| Indexes | One per column | Composite where needed | Partial, covering, BRIN, with a cost budget |
| Change | `ALTER TABLE` | `CONCURRENTLY` | Expand-contract, backfill throttled to replica lag |

<details>
<summary>Show the model outline</summary>

1. **Queries:** point fetch, customer history, ops queue, seller dashboard, finance range.
2. **Table:** `orders` ~400 B/row, 2.4 GB/day; `order_lines` ~200 B/row, 1.56 GB/day.
3. **Key:** bigint or UUIDv7, clustered; UUID exposed as a unique column if needed.
4. **Types:** bigint minor units for money, `timestamptz`, lookup table for status, `jsonb` for attributes only.
5. **Indexes:** PK; `(customer_id, created_at DESC) INCLUDE (...)`; partial `(updated_at) WHERE status='PENDING'`; `(seller_id, created_at DESC)` on lines; BRIN on `created_at`.
6. **Cost:** 5 indexes ≈ 304 GB/year; 6 writes per insert at 200/s = 1,200 index mods/s.
7. **Partition:** monthly on `created_at`; PK becomes `(order_id, created_at)`; plan foreign keys.
8. **Pagination:** keyset with `(created_at, order_id)`.
9. **Change:** `CONCURRENTLY`, expand-contract, backfill at replica-safe rate.
10. **Close:** "Index for the queries you have, not the queries you might have."

</details>

---

## Interview Simulator

### Q1. How do you decide which indexes to create?

<details>
<summary>Model answer</summary>

I start from a ranked query list: each query's frequency, latency target, predicates, and sort. I estimate selectivity for each predicate and reject anything above roughly 5–10%, using a partial index instead if the query targets a small state. For the survivors I choose the index type — B-tree for equality and range, BRIN for time-correlated ranges, GIN only when I control the write rate — and order composite columns equality, then range, then sort. Then I compute the write amplification and cache footprint and cap the set.

**What earns the point:** the query list, the selectivity cutoff, and the cost check.

</details>

### Q2. Why not use a UUID primary key?

<details>
<summary>Model answer</summary>

UUIDv4 is 16 bytes and random, so inserts spread across the B-tree, pages fill to about 60%, and every insert can split a page. That is roughly 30–50% more index pages plus random I/O, and every secondary index pays the 8-byte difference again. If I need globally unique IDs, I use UUIDv7, which is time-ordered with the same size, or keep a UUID as a unique column and cluster on a bigint.

**What earns the point:** page fill and index size, not just "UUIDs are slow".

</details>

### Q3. A query is slow even though the column is indexed. Why?

<details>
<summary>Model answer</summary>

Common causes: the index is on the wrong column order, so the engine scans a range and sorts; the predicate is low selectivity and the planner prefers a sequential scan; the query projects columns not in the index, forcing heap lookups; statistics are stale and the estimate is wrong; or the index is bloated. I would read `EXPLAIN (ANALYZE, BUFFERS)` and look at rows estimated versus actual, then at whether the sort spilled.

**What earns the point:** reading the plan and naming column order and selectivity.

</details>

### Q4. How do you add a column to a 2 TB table without downtime?

<details>
<summary>Model answer</summary>

Add it nullable, which is metadata-only in modern PostgreSQL. Backfill in batches at a rate that keeps replica lag inside the SLO, then add the default and constraint as `NOT VALID` and `VALIDATE CONSTRAINT`, which takes a lighter lock. Deploy the code that writes both paths before the backfill, and remove the old path only after verification. Never add a column with a volatile default to a large table; that rewrites it.

**What earns the point:** expand-contract and the replica-lag constraint.

</details>

### Q5. When would you partition, and by what?

<details>
<summary>Model answer</summary>

When retention, vacuum, or index size becomes operationally painful — typically hundreds of gigabytes to low terabytes. I partition by time when the dominant queries and the retention policy are time-based, because `DROP PARTITION` replaces a mass delete and pruning keeps indexes small. The cost is that the partition key must be in every unique constraint and foreign key, which is a schema-wide decision I want to make before the table is large.

**What earns the point:** the operational trigger and the unique-key consequence.

</details>

### Q6. How do you handle multi-tenancy in the schema?

<details>
<summary>Model answer</summary>

By tenant size and isolation requirement. Thousands of small tenants: shared schema with `tenant_id` leading every index, so each tenant's data is cache-local. Hundreds of tenants with per-tenant backup or compliance needs: schema per tenant. A few very large or regulated tenants: database per tenant. The decision is close to one-way at scale, so I make it explicitly and record it.

**What earns the point:** the leading-column consequence and the reversibility warning.

</details>

---

## Flashcards

<details>
<summary>Why design from queries instead of entities?</summary>

Normalization prevents anomalies but says nothing about access paths. The query list determines which indexes exist, which columns are denormalized, and whether the table needs partitioning.
</details>

<details>
<summary>What is selectivity, and what is the B-tree cutoff?</summary>

The fraction of rows a predicate returns. B-tree indexes are usually chosen below about 5–10%; above that a sequential scan reads fewer pages.
</details>

<details>
<summary>Why is a random UUID primary key expensive?</summary>

Random inserts fill pages to ~60% instead of ~90%, causing page splits and random I/O, and the 16-byte key doubles index entry size versus a bigint.
</details>

<details>
<summary>What is the composite index column order rule?</summary>

Equality columns first, then range, then sort. A B-tree can only use a prefix of its columns efficiently.
</details>

<details>
<summary>What is a covering index?</summary>

An index that contains every column the query needs, so the engine answers from the index without visiting the heap. In PostgreSQL this is `INCLUDE`.
</details>

<details>
<summary>When is a partial index the right choice?</summary>

When the query targets a small subset of rows, such as a work queue in a few states. The index is tiny and only maintained for those rows.
</details>

<details>
<summary>When is BRIN better than B-tree?</summary>

When the column correlates with physical order, such as an append-only timestamp. BRIN stores per-block summaries and is thousands of times smaller.
</details>

<details>
<summary>Why is `status` alone a bad index?</summary>

Low cardinality gives high selectivity — 25% for four values — so the planner ignores the index while you pay for its storage and writes.
</details>

<details>
<summary>Why does a partitioned table's primary key include the partition key?</summary>

Uniqueness must be enforceable within each partition. Without the partition key, every insert would have to check all partitions.
</details>

<details>
<summary>Why is offset pagination bad?</summary>

Cost grows linearly with the page number, and rows inserted or deleted during paging cause duplicates or gaps. Keyset pagination is constant cost and stable.
</details>

<details>
<summary>Why must `CREATE INDEX` be `CONCURRENTLY` on a hot table?</summary>

A plain build takes a lock that blocks writes for the duration — 30–90 minutes on a large table. `CONCURRENTLY` takes longer but does not block writes.
</details>

<details>
<summary>How does write amplification work?</summary>

Each insert writes one heap row plus one entry per index. Five indexes means six B-tree modifications per insert, which is why index count is capped.
</details>

<details>
<summary>What is the safest money type?</summary>

`bigint` minor units plus a currency column. Floating point cannot represent decimal amounts, and `numeric` arithmetic is slower.
</details>

<details>
<summary>What are the two schema one-way doors?</summary>

The partition key and the tenancy model. Both propagate into every unique constraint, foreign key, and index, and both require a full rewrite to change.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Process | Query list before DDL | **5 queries, 1 rejected** |
| Key | bigint or UUIDv7 | **8 B vs 16 B, 90% vs 60% fill** |
| Types | bigint money, `timestamptz`, `jsonb` | **No float, ever** |
| Index set | 5 indexes, capped | **~304 GB/year** |
| Column order | Equality → range → sort | **90× difference** |
| Low cardinality | Partial index | **25% → < 1%** |
| Time range | BRIN | **200 MB vs 105 GB** |
| Writes | 1 heap + 5 index entries | **6× at 200/s** |
| Partition | Monthly, before 1 TB | **36 partitions** |
| Change | `CONCURRENTLY`, expand-contract | **No write blocking** |
| Paging | Keyset with tiebreaker | **Constant cost** |

**The one sentence:** *Index for the queries you have, not the queries you might have.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Selectivity** | The fraction of rows matching a predicate; lower is better for B-trees |
| **Covering index** | An index containing all columns a query needs, avoiding heap access |
| **Partial index** | An index over a predicate, containing only matching rows |
| **BRIN** | Block Range Index: per-block summaries for physically ordered data |
| **GIN** | Generalized Inverted Index, used for arrays, JSONB, and full-text |
| **HOT update** | A heap-only tuple update that avoids index maintenance when no indexed column changes |
| **Write amplification** | Extra writes caused by indexes, WAL, and replication |
| **Bloat** | Dead tuples and index pages not yet reclaimed |
| **Keyset pagination** | Paging by the last seen key rather than an offset |
| **Partition pruning** | Skipping partitions that cannot match the query |

---

## Teach-Back Challenge

<details>
<summary>1. Why does column order change performance by 90×?</summary>

A B-tree can only use a leading prefix of its columns. With equality first, the engine seeks to the matching rows and then walks them in sort order, stopping at the limit. With a range or sort column first, it must scan the range across all values of the equality column and then filter, reading thousands of rows instead of twenty.

</details>

<details>
<summary>2. Why is an index on a low-cardinality column usually wasted?</summary>

Because a predicate matching 25% of rows is cheaper to satisfy with a sequential scan than with an index plus heap lookups. The index still costs storage and a write on every insert, so it is pure overhead unless it is partial or part of a composite key.

</details>

<details>
<summary>3. Why is the primary key a physical decision?</summary>

Because it determines insert locality and entry size. A time-ordered 8-byte key appends to the rightmost page at 90% fill; a random 16-byte key scatters inserts at ~60% fill and doubles every secondary index entry that carries it.

</details>

<details>
<summary>4. Why partition before the table is huge?</summary>

Because the migration cost grows with the table, and the partition key propagates into every unique constraint and foreign key. Doing it at 300 GB is hours; doing it at 3 TB is a multi-day dual-write migration.

</details>

<details>
<summary>5. Why is write amplification the hidden cost of indexing?</summary>

Because every index is another B-tree that must be modified on every insert or update, written to WAL, and replicated. Five indexes turn one logical write into six physical ones, which shows up as write latency and replication lag long before it shows up as storage cost.

</details>

---

## One-Minute Recall

<details>
<summary>Reveal the numbers</summary>

1. **6M orders/day**, **2.4 GB/day**, **876 GB/year**, **2.19B rows/year**.
2. **5 indexes**, **~304 GB/year**, **6 writes per insert**.
3. **25% selectivity** for a four-value status; partial index **< 1%** of rows.
4. **90×** difference between correct and incorrect composite column order.
5. **BRIN 200 MB vs B-tree 105 GB** for a time range.
6. **30–90 min** blocking index build; `CONCURRENTLY` is **2–3× longer** but non-blocking.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can write a query list with selectivity
- [ ] 3 — I can design the index set and column order
- [ ] 4 — I can compute the write and cache cost
- [ ] 5 — I can defend partition and key choices as one-way doors

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the drill on a table you own.

---

## Related

- [Optimistic locking](optimistic-locking.md) — version columns and retry loops
- [Pessimistic locking](pessimistic-locking.md) — when to hold a lock instead
- [Row-level locking](row-level-locking.md) — lock granularity and MVCC
- [Write-ahead log and storage internals](../distributed-systems/write-ahead-log-and-storage-internals.md) — why a write costs WAL
- [Partitioning strategies](../distributed-systems/partitioning-strategies.md) — hot keys and rebalancing
- [Zero-downtime deployments](../../HLD/cloud-architecture/zero-downtime-deployments.md) — expand-contract in full
- [Service decomposition](../microservices/service-decomposition.md) — why a table should have one writer
- [Architecture review playbook](../architecture-review-playbook.md) — the query-to-cost review

---

*Calibrated to: Principal Engineer data reviews — 6M orders/day, five indexes and a 6× write amplification, a 90× column-order difference, and two one-way doors named before the first migration.*
