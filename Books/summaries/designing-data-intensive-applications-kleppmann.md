# Designing Data-Intensive Applications

> **One-line tension.** Three pillars, twelve chapters, and one question that decides most distributed designs: what does the system do when the network partitions?

**Book card:** Martin Kleppmann · O'Reilly, 2017 · Distributed data · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** HLD deep dives, storage-engine selection, replication and consistency, transactions, batch and stream processing.
**Skip if:** You have not designed a basic system yet; read [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) first.
**Prerequisites:** [CAP and PACELC](../../Architecture/distributed-systems/cap-and-pacelc.md) · [Consistency models](../../Architecture/distributed-systems/consistency-models.md) · [Isolation levels and write skew](../../Architecture/db-design/isolation-levels-and-write-skew.md)

> [!NOTE]
> This page covers DDIA Chapters 1–12. The observability material that previously lived here is from a different book; the canonical summary is [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md). The operational bridge is at the end of this page.

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The three clusters
- [ ] The decision toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the three pillars, the three moves, and the partition question |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Choose a storage engine, replication model, isolation level, and processing model |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend the choices under failure and scale follow-ups |

## The 60-Second Version

### The Problem the Book Answers

A data system is a stack of independent choices: database, cache, queue, index, batch job, stream processor. Each product documents its features; none documents the trade-off it hides. The failure appears under load, during a partition, or in a post-mortem.

### The Central Claim

Reliability, scalability, and maintainability are the three pillars. Every choice trades read amplification, write amplification, consistency, latency, and operability. A principal engineer names the trade-off and the failure behavior, not the product.

### The Mechanism in Three Moves

1. **Model the access pattern.** Choose the data model and storage engine from how the data is read and written, not from the product's reputation.
2. **Distribute the data.** Choose replication, partitioning, transactions, and a consistency guarantee from the failure the business can tolerate.
3. **Derive the views.** Separate the source of truth from derived indexes and caches; make every derived system rebuildable from a replayable log.

### The Strongest Counterargument

The book is a 2017 snapshot. Product names and managed-service defaults have changed. The principles — amplification, quorums, isolation anomalies, event time — remain; verify the implementation details. It is a reference, not a first book.

### One Sentence

Know your access pattern, name your consistency guarantee, and make every derived system rebuildable.

> [!IMPORTANT]
> The central decision: choose the storage engine and consistency model from the access pattern and failure requirement, not from the product default.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Pillars | 3 | Reliability, scalability, maintainability frame every design review. |
| Chapters | 12 | Four foundations, five distributed-data chapters, three derived-data chapters. |
| Storage families | 4 | B-tree, LSM-tree, hash index, column-oriented. Each has a different amplification profile. |
| Replication modes | 3 | Single-leader, multi-leader, leaderless. Each fails differently during a partition. |
| Processing models | 2 | Batch for bounded data; stream for unbounded data. The same dataflow model underlies both. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Access pattern] -->|shapes| B[Data model]
    B -->|selects| C[Storage engine]
    C -->|distributed by| D[Replication and partitioning]
    D -->|guarded by| E[Transactions and consistency]
    E -->|feeds| F[Batch and stream processing]
    F -->|materializes| G[Derived views]
    G -.->|rebuilt from| F

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B,C write
    class D,E storage
    class F,G read
```

The left-to-right order is the decision order. The dotted edge is the rebuild path: derived views are never the source of truth.

## The 10-Minute Tour

Read the three clusters in order. Each has a visible decision table and a collapsed reference detail for the numbers, edge cases, and interview language.

| Chapters | Cluster | Core question |
|---|---|---|
| 1–4 | Foundations | How do I model, store, and encode the data? |
| 5–9 | Distributed data | How do I replicate, partition, transact, and agree? |
| 10–12 | Derived data | How do I process and rebuild derived views? |

### Cluster 1 — Foundations (Chapters 1–4)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Three pillars | Reliability is fault tolerance; scalability is handling growth; maintainability is operability, simplicity, and evolvability | Framing any design review | Treating "scalable" as a single number |
| Data models | Relational for joins and integrity; document for self-contained trees; graph for traversal | The access pattern is known | Choosing by brand or popularity |
| Storage engines | B-tree for read-heavy OLTP; LSM-tree for write-heavy; column store for OLAP | The read/write ratio and amplification budget are known | Ignoring compaction, WAL, or write amplification |
| Encoding | Protobuf tags, Avro schema registry, JSON flexibility | Services deploy independently | Reusing Protobuf tags or renaming Avro fields |

**Numbers that decide:**

| Number | Value | Consequence |
|---|---:|---|
| B-tree page size | 4 KB | Matches the OS page; a tree traversal is a few page reads. |
| B-tree branching factor | 500–1,000 | A 4-level tree indexes 62.5 billion pages, about 256 TB. |
| LSM memtable threshold | ~4 MB | Flush to a sorted SSTable; sequential writes, not random I/O. |
| Bloom filter false-positive rate | ~1% | Skips most SSTables for missing keys; lower FPR costs more memory. |
| Write amplification | B-tree 2–5×; leveled LSM 10–30× | SSD wear and write throughput depend on this, not on the API. |

<details>
<summary>Reference detail — pillars, data models, storage engines, encoding</summary>

#### Reliability, scalability, maintainability

**Reliability** means the system continues to work correctly when components fail. A fault is a component failure; a failure is the whole system stopping. The goal is fault tolerance: detect and handle faults before they become failures.

| Fault type | Examples | Mitigation |
|---|---|---|
| Hardware | Disk crash, RAM corruption, power loss | RAID, redundant power, replication |
| Software | OS bug, cascading failure, memory leak | Process isolation, chaos testing, circuit breakers |
| Human | Misconfiguration, bad migration | Staging, rollback, gradual rollout |

Hardware faults are largely uncorrelated. Software faults are correlated: one bug can take down every instance. That is why software reliability is harder at scale.

**Scalability** is the ability to handle growth in data volume, read traffic, write traffic, or complexity. Quantify the load before designing.

Twitter's home timeline is the canonical case:

| Approach | Mechanism | Problem |
|---|---|---|
| Query on read | Join tweets from every followee at read time | 300K reads/s, each joining millions of follower rows |
| Fan-out on write | Precompute each follower's timeline when a tweet is written | 6K writes/s × 75 followers = 4.5M cache inserts/s for a celebrity |
| Hybrid | Fan-out for normal users; merge on read for accounts above ~1M followers | Reduces the fan-out storm; celebrity tweets merge at read time |

The lesson: the optimal architecture depends on the read/write ratio and the distribution of the data. A power-law follower distribution breaks a uniform fan-out design.

**Percentiles** are the right latency measure. The mean hides the tail. A request that calls 100 services serially has a much worse cumulative tail than any one service:

```text
Single service P99 = 200 ms
P(at least one of 100 calls hits P99) = 1 - 0.99^100 ≈ 63%
```

**Latency anchors** (order of magnitude):

| Operation | Latency |
|---|---:|
| L1 cache reference | 0.5 ns |
| L2 cache reference | 7 ns |
| Main memory reference | 100 ns |
| SSD random read | 150 µs |
| Network round trip, same datacenter | 500 µs |
| HDD seek | 10 ms |
| Network round trip, cross-continent | 150 ms |

Main memory is more than 1,000× faster than an SSD random read; an SSD random read is roughly two orders of magnitude faster than an HDD seek; a cross-continent round trip is roughly 300× a same-datacenter round trip. These ratios decide cache placement, data locality, and whether a fan-out design is viable.

**Maintainability** has three design principles: operability (easy to keep running), simplicity (remove accidental complexity), and evolvability (easy to adapt as requirements change).

#### Data models and query languages

| Model | Schema | Strengths | Best for |
|---|---|---|---|
| Relational (SQL) | Schema-on-write | Ad-hoc joins, multi-table ACID, mature tooling | Many-to-many, reporting, financial data, audit trails |
| Document (MongoDB, DynamoDB document mode) | Schema-on-read | Data locality: one read for a self-contained entity | One-to-many trees, résumés, product catalogs |
| Graph (Neo4j, Neptune, JanusGraph) | Property graph | Recursive traversal where relationships carry meaning | Social graphs, fraud rings, route planning, knowledge graphs |

| Language | Model | Paradigm | Key feature |
|---|---|---|---|
| SQL | Relational | Declarative | Optimizer chooses the execution plan |
| MQL | Document | Declarative | Rich projection and aggregation pipeline |
| Cypher | Graph | Declarative pattern matching | `MATCH (a)-[:KNOWS]->(b)` |
| Gremlin | Graph | Imperative traversal | Step-by-step traversal across graph databases |
| Datalog | Graph/relational | Declarative logic | Recursive rules; foundation of Datomic |
| MapReduce | Any | Imperative functional | Parallel batch computation over partitions |

The impedance mismatch: in-memory objects do not map cleanly to relational tables, especially for nested structures. Document databases reduce the mismatch for tree-shaped data; ORMs bridge it for relational systems.

#### Storage engines

**Hash indexes.** An in-memory hash map stores `key → byte offset` in an append-only log. Writes append; reads seek to the offset. Compaction merges segments and keeps the latest value per key. Limitation: all keys must fit in RAM, and range queries are impossible. Bitcask (Riak) is the canonical system.

**SSTables and LSM-trees.** The write path:

```text
Client write
    │
    ▼
Memtable (in-memory balanced tree)
    │ exceeds ~4 MB
    ▼
SSTable flush (sorted, sequential write)
    │ background
    ▼
Compaction (merge SSTables)
```

An SSTable is a sorted file of key-value pairs. A sparse index (every ~1 KB) plus a block scan finds a key. A Bloom filter answers "definitely not in this file" or "maybe in this file" before any disk read; a ~1% false-positive rate eliminates most unnecessary reads for missing keys.

The read path checks the memtable, then the newest SSTable, then older SSTables. Bloom filters make the missing-key case cheap.

| Compaction strategy | Mechanism | Write amplification | Space amplification | Read performance | Used by |
|---|---|---|---|---|---|
| Size-tiered | Merge same-size SSTables into larger ones | Lower | Higher: overlapping ranges across tiers | Slower: check all tiers | Cassandra default, HBase |
| Leveled | L0 → L1 → …; each level ~10× larger; non-overlapping ranges | Higher, ~10–30× | Lower | Faster: check fewer files per level | LevelDB, RocksDB, Cassandra option |

**B-trees.** Data is divided into fixed-size pages, typically 4 KB. Internal pages route; leaf pages store key-value pairs. A branching factor of 500–1,000 means a 4-level tree indexes about 62.5 billion pages, enough for 256 TB. Writes locate the leaf, modify it in place, and split it when full. A write-ahead log (WAL) is written before the page so a crash can reconstruct the intended state.

**B-tree versus LSM-tree:**

| Dimension | B-tree | LSM-tree |
|---|---|---|
| Write performance | Slower: random I/O to update leaf pages | Faster: sequential writes to memtable |
| Read performance | Faster: O(log n) page reads, predictable | Slower: check memtable and multiple SSTables |
| Space amplification | Low: in-place updates reclaim space | Higher until compaction runs |
| Write amplification | ~2–5× | ~10–30× with leveled compaction |
| Range queries | Efficient: sequential leaf traversal | Efficient: keys sorted within SSTables |
| Crash recovery | Replay WAL | Replay commit log; rebuild memtable |
| Compaction pauses | None | Yes: compaction can saturate disk I/O |
| Missing-key lookup | Fast and definitive | Needs a Bloom filter |
| Best for | Read-heavy OLTP, complex queries | Write-heavy: time-series, logs, event sourcing |
| Examples | PostgreSQL, MySQL InnoDB, SQLite | Cassandra, HBase, RocksDB, InfluxDB |

**Indexes.** A primary index is keyed on the primary key. A secondary index can store a reference to the row, the row itself (clustered), or extra columns (covering). A multi-column index is efficient for a prefix of its columns and useless for later columns alone. For partitioned data, a local index is written on the same partition as the row and requires scatter-gather reads; a global index is partitioned by the indexed value and supports efficient reads with asynchronous updates.

| Index type | Write path | Read path | Example |
|---|---|---|---|
| Local (document-partitioned) | Index entry on the same partition as the row | Scatter-gather across all partitions | Cassandra local indexes, MongoDB |
| Global (term-partitioned) | Index entries distributed by indexed value | Read from one or a few index partitions | DynamoDB GSI, Elasticsearch |

**OLTP versus OLAP:**

| Dimension | OLTP | OLAP |
|---|---|---|
| Query pattern | Small rows by key; low latency | Aggregates over millions of rows; high latency acceptable |
| Write pattern | Random access, concurrent | Bulk ETL or event stream |
| Schema | Normalized (3NF) | Denormalized star/snowflake |
| Dataset | GB–TB | TB–PB |
| Storage | Row-oriented (B-tree, LSM) | Column-oriented (Parquet, ORC) |
| Examples | PostgreSQL, MySQL, DynamoDB | Redshift, BigQuery, Snowflake, ClickHouse |

**Column-oriented storage.** An OLAP query that touches one column of a 100-column table reads 1/100th of the data compared with row storage. Column data is homogeneous and compresses well: bitmap encoding for low-cardinality columns, run-length encoding for sorted columns, and vectorized SIMD processing for arithmetic. Sorting by date enables run-length encoding on that column; a second sort key compresses another column at the cost of another full copy.

#### Encoding and evolution

Services deploy independently, so old and new code must read each other's data. Backward compatibility means new code reads old data (do not remove or repurpose fields). Forward compatibility means old code reads new data (ignore unknown fields gracefully).

| Format | Schema | Encoding | Backward | Forward | Size | Best for |
|---|---|---|---|---|---|---|
| JSON | No | Text | Partial | Partial | Large | Human-readable APIs, config |
| XML | No | Text | Partial | Partial | Largest | Legacy enterprise integrations |
| Protobuf | Yes (`.proto`) | Binary, field tags | Yes: add optional fields | Yes: ignore unknown tags | Small | High-performance gRPC |
| Thrift | Yes (IDL) | Binary, field tags | Yes | Yes | Small | Thrift services |
| Avro | Yes (schema registry) | Binary, no tags | Yes via schema rules | Yes | Smallest | Kafka event streams, Hadoop |
| MessagePack | No | Binary | Partial | Partial | Medium | JSON replacement where bytes matter |

**Protobuf:** each field has a numeric tag, not a name. Renaming is safe; adding an optional field is safe; never reuse a tag. Mark removed fields `reserved`. Adding a `required` field breaks backward compatibility, so avoid `required` in production schemas.

**Avro:** the binary encoding has no tags, only values in schema order. Reader and writer schemas are reconciled at read time through a schema registry. Matching is by field name, so renaming breaks compatibility. Adding a field with a default is safe; removing a field is safe if it had a default. Avro is the default choice for Kafka pipelines with many consumers at different schema versions.

</details>

### Cluster 2 — Distributed Data (Chapters 5–9)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Replication | Single-leader, multi-leader, leaderless; quorums | Read scaling, multi-datacenter resilience, availability | Ignoring replication-lag anomalies |
| Partitioning | Key-range, hash, consistent hashing; local or global secondary indexes | Data or write throughput exceeds one node | Ignoring hot keys and rebalancing cost |
| Transactions | ACID, isolation levels, MVCC, SSI | Invariants span multiple rows or objects | Assuming the database defaults to serializable |
| Partial failure | Timeouts, clocks, GC pauses, fencing tokens | Leader election, distributed locks, leases | Trusting wall clocks to order events |
| Consensus | Raft or ZAB, majority quorum | Agreement on one value | Implementing consensus yourself |

<details>
<summary>Reference detail — replication, partitioning, transactions, partial failure, consensus</summary>

#### Replication

Replication keeps a copy of the data on multiple nodes for fault tolerance, read throughput, and latency. The three models fail differently.

**Single-leader replication.** One leader accepts writes; followers replay the log. Reads can go to followers for eventual consistency or to the leader for stronger consistency.

| Log method | Mechanism | Pro | Con |
|---|---|---|---|
| Statement-based | Replicate SQL statements | Human-readable | Non-deterministic functions (`NOW()`, `RAND()`, auto-increment) break consistency |
| WAL shipping | Send raw WAL bytes | Exact replica of leader state | Coupled to storage-engine version |
| Row-based logical | Replicate before/after row images | Storage-engine independent; supports heterogeneous replication | Larger log for wide rows |
| Trigger-based | Application triggers write to a replication table | Flexible, any logic | High overhead, error-prone |

Replication lag creates three anomalies:

| Anomaly | Scenario | Fix |
|---|---|---|
| Read-your-writes | A user writes, refreshes, and reads a stale replica; their update appears lost | Route the user's reads to the leader for 30–60 seconds after a write, or compare the write timestamp with replica lag |
| Monotonic reads | Two reads hit replicas at different lag; the second returns older data and time appears to go backward | Session affinity: route each user to the same replica |
| Consistent prefix reads | Causally related messages appear out of order: the answer appears before the question | Put causally related writes on the same partition, or use causal timestamps |

The Mr. Poons and Mrs. Cake example: a response is read from a replica that has not yet received the question. Consistent prefix reads prevents the response from existing without its context.

**Leader failover risks:** split-brain (two nodes believe they are leader; needs fencing or STONITH), data loss (the new leader may not have every write), and asynchronous replication (unacknowledged writes are discarded by design). Synchronous or semi-synchronous replication reduces data loss at the cost of latency.

**Multi-leader replication.** Use it for multi-datacenter writes, offline clients, and collaborative editing. Each leader accepts local writes and replicates asynchronously. Conflicts are inevitable.

| Conflict strategy | Mechanism | Risk |
|---|---|---|
| Last-write-wins | Highest timestamp wins | Clock skew silently discards concurrent writes |
| Merge values | Concatenate or union concurrent values | Works for sets/lists, not scalars |
| Record siblings | Store all conflicting versions and resolve later | Complex UX; may need user intervention |
| CRDT | Mathematically defined merge functions | Only for specific data types |
| Custom handler | Application callback on conflict | Most flexible, most complex |

Topologies: circular (one failure breaks the ring), star (central point of failure), all-to-all (most resilient, needs version vectors to prevent out-of-order replication).

**Leaderless replication.** Any replica accepts writes; the client sends writes to N replicas and reads from R replicas. No leader election.

```text
W + R > N  →  at least one read replica has the latest write

Typical: N=3, W=2, R=2
  → tolerates one unavailable node
  → W + R = 4 > N = 3

High availability: N=3, W=1, R=1
  → any single node serves reads or writes
  → W + R = 2 = N, so the latest write is not guaranteed

Strong: N=3, W=3, R=1
  → every write waits for all three nodes
  → W + R = 4 > N = 3, but write latency is the slowest node
```

**Sloppy quorum** accepts writes on reachable nodes outside the normal preference list when fewer than W normal nodes are available. **Hinted handoff** moves those writes to the correct home nodes after the partition heals. The cost is weaker consistency.

**Read repair** writes the latest value back to stale replicas when a read detects divergence. Hot keys are repaired often; cold keys may stay stale. **Anti-entropy** compares replicas in the background using **Merkle trees**, comparing hashes top-down and descending only into differing subtrees.

**Version vectors** detect concurrent writes:

```text
Replica 1: [R1=1, R2=0, R3=0]  (R1 wrote first)
Replica 2: [R1=1, R2=1, R3=0]  (R2 wrote after seeing R1)
Replica 3: [R1=1, R2=0, R3=1]  (R3 wrote concurrently with R2)

R2 and R3 are concurrent: neither dominates → siblings → resolve
```

#### Partitioning

Partitioning splits the dataset across nodes when data volume or write throughput exceeds one node.

| Strategy | Mechanism | Pro | Con | Best for |
|---|---|---|---|---|
| Key-range | Contiguous ranges per partition | Efficient range queries | Hotspots on monotonically increasing keys | Time-series, alphabetical scans |
| Hash | `hash(key) mod N` | Even distribution | Range queries scatter-gather | Random access, key-value |
| Consistent hashing | Keys and nodes on a ring; each node owns a range; 256 virtual nodes per physical node is a common configuration | Adding or removing a node moves only ~1/N of keys | Uneven load without virtual nodes | Caches, DHTs, Cassandra |

**Hot-key mitigation.** Append a random suffix to a hot key: `"bieber"` becomes `"bieber-01"`, `"bieber-47"`, and so on. Writes spread across 100 virtual partitions. Reads must scatter-gather across all suffixes and merge, so reads become up to 100× more expensive. The application decides whether the write hotspot justifies the read cost.

**Secondary indexes on partitioned data:** local indexes write on the same partition as the row and require scatter-gather reads; global indexes are partitioned by the indexed value and support efficient reads with asynchronous updates.

| Strategy | Mechanism | Pro | Con |
|---|---|---|---|
| Fixed partition count | Create many more partitions than nodes at startup; move whole partitions | Simple migration | Partition count must be estimated upfront |
| Dynamic partitioning | Split when a partition exceeds a threshold; merge when it shrinks | Adapts to data size | One partition initially; pre-splitting needed |
| Proportional to nodes | Fixed partitions per node; split existing partitions when adding a node | Partition size stays roughly constant | Random splits can skew the key distribution |

**Request routing:** ZooKeeper tracks the partition map (HBase, Kafka, SolrCloud); gossip lets any node forward to the correct node (Cassandra coordinator); client-side routing caches the map and routes directly.

#### Transactions

A transaction groups reads and writes so that either all operations commit or none do.

| Property | Precise definition | Common misconception |
|---|---|---|
| Atomicity | If aborted, all writes are rolled back | It is not about concurrency; it is abortability |
| Consistency | Application invariants hold | The database only enforces declared constraints; business logic is the application's job |
| Isolation | Concurrent transactions appear serial | Many databases default to read committed, not serializable |
| Durability | A committed write survives a crash | Replication helps, but correlated failures can still lose data |

**Isolation levels and anomalies:**

| Isolation level | Dirty read | Non-repeatable read | Phantom read | Write skew | Lost update |
|---|---|---|---|---|---|
| Read uncommitted | Possible | Possible | Possible | Possible | Possible |
| Read committed | Prevented | Possible | Possible | Possible | Possible |
| Repeatable read | Prevented | Prevented | Partial* | Possible | Prevented |
| Snapshot isolation | Prevented | Prevented | Prevented | Possible | Prevented |
| Serializable | Prevented | Prevented | Prevented | Prevented | Prevented |

*MySQL Repeatable Read uses gap locks to prevent phantoms; PostgreSQL snapshot isolation prevents them as a side effect of MVCC.

Definitions:

- **Dirty read:** reading a value written by an uncommitted transaction that later aborts.
- **Non-repeatable read:** reading the same row twice and getting different values because another transaction committed in between.
- **Phantom read:** re-running a query and getting a different set of rows because another transaction inserted or deleted a matching row.
- **Lost update:** two read-modify-write transactions overwrite each other; one increment disappears.
- **Write skew:** two transactions read the same data, make a decision, and each writes a value that invalidates the other's assumption. Neither transaction violates a constraint alone; together they do.

```text
Business rule: at least one doctor must be on call.

T1: SELECT COUNT(*) FROM doctors WHERE on_call = TRUE;  → 2 (safe)
T2: SELECT COUNT(*) FROM doctors WHERE on_call = TRUE;  → 2 (safe)
T1: UPDATE doctors SET on_call = FALSE WHERE id = 1; COMMIT;
T2: UPDATE doctors SET on_call = FALSE WHERE id = 2; COMMIT;
→ 0 doctors on call. The rule is violated by the pair, not by either write.
```

**Snapshot isolation and MVCC.** The database keeps multiple row versions. A transaction sees rows where `created_by_txn_id <= its id` and `deleted_by_txn_id` is null or greater than its id. Writers do not block readers and readers do not block writers. Old versions are garbage-collected when no active transaction needs them (PostgreSQL `VACUUM`).

**Implementing serializability:**

| Method | Mechanism | Throughput | Latency | Deadlocks | Use when |
|---|---|---|---|---|---|
| Actual serial execution | One transaction at a time in memory | One CPU core | Low | Impossible | Very short transactions; dataset fits in RAM |
| Two-phase locking | Shared/exclusive locks held until commit | Low under contention | High | Frequent; detect and abort | Historical standard |
| Serializable snapshot isolation | Run under snapshot isolation; detect anti-dependencies and abort at commit | Higher than 2PL under low contention | Low | None; abort instead | PostgreSQL Serializable, CockroachDB |

SSI tracks which transactions read which keys. If a transaction's reads are overwritten before it commits, SSI detects the anti-dependency and aborts one transaction. Under low contention most transactions succeed; under high contention the application must retry. The summary reports a ~20% throughput penalty over snapshot isolation on the ledger example; the correctness guarantee is the reason to pay it.

#### The trouble with distributed systems

Distributed systems have **partial failures**: some components fail while others continue. A timeout cannot distinguish a crashed node from a slow one. A packet can be lost, delayed, duplicated, reordered, or delivered to a node that crashes after processing it. One datacenter study observed about 12 network faults per month, some causing partial connectivity.

**Clocks:**

| Clock | Guarantee | Across nodes | Safe for |
|---|---|---|---|
| Wall clock | Approximately physical time | Not synchronized; can differ by 100 ms–1 s under NTP | Human-readable timestamps; not event ordering |
| Monotonic clock | Moves forward only | Meaningless across processes | Measuring elapsed time within one process |
| Logical clock (Lamport, vector) | Causal ordering | Comparable by design | Event ordering in distributed systems |

Last-write-wins with wall clocks is dangerous: two nodes can write concurrently with skewed clocks, and the "later" timestamp may belong to the write that happened first. Google Spanner's TrueTime uses GPS and atomic clocks to bound uncertainty (typically ~7 ms) and waits out the interval before committing, enabling external consistency.

**Process pauses.** GC stop-the-world pauses, hypervisor preemption, paging, and synchronous I/O can pause a process for seconds. A paused leader can resume after its lease expired:

```text
T=0:  Node A is leader, holds a ZooKeeper lease
T=1:  Node A pauses in GC (15 seconds)
T=5:  Lease expires; Node B becomes leader
T=16: Node A resumes and still believes it is leader → split-brain
```

**Fencing tokens** fix this. Each lease gets a monotonically increasing token; every write to the guarded resource includes the token; the resource rejects stale tokens.

```text
T=0:  Node A gets token=33
T=1:  Node A pauses
T=5:  Node B gets token=34
T=10: Node B writes with 34 → accepted
T=16: Node A resumes, writes with 33 → rejected
```

#### Consistency and consensus

| Model | Guarantee | Example | Latency | During partition |
|---|---|---|---|---|
| Linearizability | Operations appear instantaneous on a single copy; a completed write is visible to every later read | ZooKeeper, etcd, Spanner | High; waits for replicas | Unavailable without quorum |
| Sequential consistency | All nodes see operations in the same order, consistent with each client's local order | GPU caches | Medium | Unavailable like linearizability |
| Causal consistency | Causally related operations are seen in the same order everywhere; concurrent operations may differ | MongoDB causal sessions, CockroachDB follower reads | Medium | Available for independent operations |
| Eventual consistency | Replicas converge if writes stop; no guarantee on when or on intermediate states | DynamoDB, Cassandra default | Lowest | Fully available |

**Linearizability versus serializability:**

| | Linearizability | Serializability |
|---|---|---|
| Scope | One object, one operation | Multiple objects, a transaction |
| Guarantee | Recency: reads see the latest committed write | Isolation: concurrent transactions appear serial |
| Violation example | A read returns an older value immediately after a write completes | Two transfers both see the same balance and both commit |
| Example system | ZooKeeper registers | PostgreSQL Serializable (SSI) |

A system can be serializable without being linearizable (snapshot isolation reads a past snapshot) and linearizable without being serializable (a single-register compare-and-swap).

**CAP and PACELC.** CAP says a distributed system can provide at most two of consistency (linearizability), availability, and partition tolerance. Kleppmann's critique: partitions are not optional, so the real question is what the system does during a partition. PACELC adds the normal-operation trade-off:

```text
During a (P)artition: choose (A)vailability or (C)onsistency
Else (normal):        choose (L)atency or (C)onsistency
```

| System | Partition behavior | Normal behavior | Classification |
|---|---|---|---|
| Cassandra default | Available | Low latency, eventual | PA/EL |
| DynamoDB eventually consistent reads | Available | Low latency | PA/EL |
| Google Spanner | Consistent, waits for quorum | Consistent, waits out TrueTime | PC/EC |
| ZooKeeper | Consistent, rejects writes without quorum | Linearizable reads | PC/EC |
| MySQL read replicas | Consistent writes; stale replica reads | Replication lag | PC/EL |

**Consensus.** Consensus means a cluster agrees on one value even if up to `(N-1)/2` nodes crash. FLP impossibility says deterministic consensus cannot guarantee termination in an asynchronous network with faults; real systems use timeouts and randomization to terminate in practice.

Raft, the algorithm to know:

```text
Roles: Leader, Follower, Candidate

Normal operation:
  1. Client writes to the leader
  2. Leader appends the entry with a term number
  3. Leader sends AppendEntries to followers
  4. Followers append and acknowledge
  5. Majority acknowledgment → entry committed
  6. Leader applies to the state machine and responds
  7. Followers learn the commit on the next AppendEntries

Leader election:
  1. No heartbeat within 150–300 ms randomized timeout
  2. Follower increments term, becomes Candidate, votes for itself
  3. Sends RequestVote to all nodes
  4. Votes yes if it has not voted this term and the candidate's log is at least as up-to-date
  5. Majority → Leader
  6. Randomized timeouts reduce split votes
```

**ZooKeeper and ZAB.** ZooKeeper provides linearizable reads and writes of znodes, ephemeral nodes that disappear when a session expires, and one-time watches. It uses ZAB, which is Raft-like, internally. Leader election uses an ephemeral node; followers watch it; a crash expires the session and triggers a new election. The zxid is a fencing token. Use ZooKeeper or etcd for leader election, locks, configuration, and service discovery; do not implement Raft yourself.

</details>

### Cluster 3 — Derived Data (Chapters 10–12)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Batch processing | MapReduce or dataflow DAGs over bounded input | ETL, historical recomputation, large joins | Materializing every intermediate stage |
| Stream processing | Log-based brokers, windows, event time, watermarks | Unbounded data, real-time views, CDC | Using processing time for out-of-order events |
| Derived data | Source of truth versus derived views; CDC; Kappa | Indexes, caches, analytics, search views | Treating a derived view as authoritative or dual-writing without a log |

<details>
<summary>Reference detail — batch, stream, and the future of data systems</summary>

#### Batch processing

The MapReduce model:

```text
Input (partitioned files)
    │
    ▼ Map phase (parallel, one mapper per input partition)
mapper(key, value) → emit(intermediate_key, intermediate_value)
    │
    ▼ Shuffle and sort
Group values by intermediate key; sort within each reducer input
    │
    ▼ Reduce phase (parallel, one reducer per key group)
reducer(key, [values]) → emit(output_key, output_value)
    │
    ▼ Output (partitioned files)
```

Fault tolerance comes from immutable input: if a mapper or reducer fails, the framework re-runs it on another node with the same input. Intermediate results are materialized between jobs, which makes each job independently retryable but adds HDFS write/read cost.

**Why MapReduce still matters:** the mental model — partition the data, compute locally, shuffle by key, aggregate — describes any distributed computation. Spark, Flink, and BigQuery implement the same model, usually without materializing every intermediate stage.

**Limitations:** materialized intermediate state makes multi-step pipelines slow; batch only; rigid two-phase model; complex DAGs require chaining jobs.

**Dataflow engines** generalize map and reduce into operators that accept any number of inputs and produce any number of outputs. The optimizer builds a DAG, pipelines intermediate results in memory when possible, pushes predicates down, and prunes projections. The same code can run on bounded and unbounded data in Flink.

**Batch join strategies:**

| Strategy | Mechanism | Memory | Latency | Best for |
|---|---|---|---|---|
| Sort-merge join | Sort both inputs by key; merge in one pass | Spills to disk | High: must sort both sides | Both sides large |
| Broadcast hash join | Build a hash table from the small side; broadcast it | Small side fits in RAM per node | Low: no shuffle of the large side | One small dimension table, one large fact table |
| Partitioned hash join | Hash-partition both sides by key; join locally | Each partition fits in RAM | Medium | Both sides large; keys evenly distributed |

A worked example: joining 100 GB of click events with 1 GB of campaign metadata uses a broadcast hash join. The metadata fits in each executor's memory; broadcasting it avoids shuffling 100 GB. The summary reports ~15 minutes for a week of data versus ~2 hours for a sort-merge join.

#### Stream processing

| Dimension | Batch | Stream |
|---|---|---|
| Dataset | Bounded | Unbounded |
| Processing time | After the data lands | As the data arrives |
| Fault tolerance | Re-run from input | Checkpoint state; replay from log |
| Output | Final result at job end | Continuously updated result |
| State | Reduce phase handles grouping | Stateful operators with keyed state |
| Examples | Spark batch, Hadoop MapReduce | Flink, Kafka Streams, Spark Structured Streaming |

**Message brokers:**

| System | Delivery | Retention | Ordering | Consumer model | Best for |
|---|---|---|---|---|---|
| RabbitMQ | At-most-once or at-least-once | Until acknowledged | Per queue | Competing consumers: one consumer per message | Task queues, RPC, work distribution |
| Kafka | At-least-once; exactly-once with transactions | Configurable, days to forever | Per partition | Log-based: each group tracks its own offset; messages are not deleted | Event sourcing, audit logs, fan-out, stream processing |
| Kinesis | At-least-once | 24 hours–365 days | Per shard | Similar to Kafka | AWS-native streaming |
| SQS | At-least-once; exactly-once with FIFO | Until consumed | FIFO queues only | Competing consumers | Decoupling microservices |

**Log-based broker properties.** Messages are appended to a log; a consumer group tracks its own offset; messages are not deleted after consumption, so consumers can replay from any offset. A topic with 100 partitions can be consumed by up to 100 consumers in a group. Compacted topics retain only the latest value per key, which makes them a changelog or database snapshot for CDC. Consumer-group rebalancing pauses consumption when membership changes; longer session timeouts reduce rebalances.

**Stream-table join.** Load the reference table into local state as a materialized view from a CDC changelog topic. Each event enriches from local state with O(1) access and no remote database lookup at processing time.

**Stream-stream join.** Buffer both streams in keyed state for a time window. An impression is buffered for 30 minutes; a matching conversion emits the pair; no conversion emits a null conversion record. State size is the number of unmatched events in the window times the event size.

**Windowing:**

| Window | Definition | Example | Use |
|---|---|---|---|
| Tumbling | Fixed, non-overlapping | [0–5), [5–10) | Hourly totals, per-minute rate |
| Hopping | Fixed, overlapping; step < size | [0–5), [1–6), [2–7) | Moving averages |
| Sliding | Continuous; triggered by each event in a range | All clicks within 30 seconds of each other | Session identification |
| Session | Variable; grouped by an inactivity gap | Activity with a 30-minute idle timeout | User session analytics |

**Event time versus processing time.** Processing time is when the processor sees the event; it is easy but wrong for out-of-order data. Event time is the producer's timestamp; it is correct but events arrive late. Use event time for production pipelines.

**Watermarks.** A watermark at time T asserts that all events with event time < T have arrived. Events after the watermark are late data. Handling options: ignore it, allow lateness and emit an updated window, or route it to a side output.

```text
Events: e1(t=100), e3(t=102), e2(t=101)  ← out of order
Watermark with 5 s max delay: max(event_time) - 5 s
After e3(t=102): watermark = 97
  → any event with event_time < 97 is late
```

#### The future of data systems

**Lambda architecture** runs a batch layer for accurate historical views and a speed layer for approximate real-time views, then merges them at query time. The same logic is implemented twice, and the two implementations diverge.

**Kappa architecture** keeps one log and one stream processor. Real-time processing reads recent events; historical reprocessing restarts the job from offset 0 and replays at maximum throughput. Requirements: a log with enough retention and a processor that can checkpoint state and resume from any offset.

**Unbundling the database.** Traditional databases bundle storage, query optimization, transactions, replication, caching, and indexing. Modern systems unbundle them: Kafka as the durable log, Flink as the stream processor, Redis as the cache, Elasticsearch as the inverted index, PostgreSQL as the OLTP store, and ClickHouse or Druid as the OLAP store.

The integration challenge is consistency across the pieces. **CDC** captures every write to the source database and publishes it to a log; downstream views update from the log. **Dual writes** write to two systems in one request and fail partially. **Event sourcing** writes events as the primary record and derives state from them.

**Source of truth versus derived data.** The source of truth is where data is first written. Derived data is computed from it and can always be rebuilt. Make the derivation explicit: if you know which systems are derived, you can rebuild them; if you do not, you treat them as authoritative and resist changes out of fear.

</details>

<details>
<summary>Chapter map — one line per chapter</summary>

| Chapter | Core idea | Interview takeaway |
|---:|---|---|
| 1 | Reliability, scalability, maintainability | State load parameters before proposing a design |
| 2 | Data models and query languages | Access patterns choose relational, document, or graph |
| 3 | Storage and retrieval | B-tree versus LSM; Bloom filters; column stores for OLAP |
| 4 | Encoding and evolution | Protobuf tags versus Avro schema registry; compatibility |
| 5 | Replication | Single, multi-leader, leaderless; lag anomalies; quorums |
| 6 | Partitioning | Key-range, hash, consistent hashing; hotspots; secondary indexes |
| 7 | Transactions | Isolation levels; write skew; SSI |
| 8 | The trouble with distributed systems | Partial failure; clocks; GC pauses; fencing tokens |
| 9 | Consistency and consensus | PACELC; linearizability versus serializability; Raft |
| 10 | Batch processing | Map, shuffle, reduce; dataflow; join strategies |
| 11 | Stream processing | Kafka; windows; event time; watermarks |
| 12 | The future of data systems | Lambda versus Kappa; CDC; source of truth versus derived |

</details>

## The Toolkit

| Decision | Default | Choose differently when | Failure mode |
|---|---|---|---|
| Storage engine | B-tree for read-heavy OLTP | Write-heavy time-series or logs above ~50K writes/s: LSM | Compaction saturates disk I/O and spikes P99 reads |
| Consistency | Eventual for views; strong for invariants | Money, inventory, uniqueness: linearizable or serializable | Write skew, lost update, double-spend |
| Data model | Relational for joins and integrity | Self-contained trees: document; traversal: graph | Cross-partition joins become scatter-gather |
| Isolation level | Read committed | Booking: snapshot; ledger: serializable (SSI) | Snapshot allows write skew; read committed allows lost updates |
| Batch engine | Dataflow (Spark, Flink batch) | Very simple one-pass jobs: MapReduce mental model is enough | Materializing every stage adds hours of latency |
| Broker | Log (Kafka) for replay, fan-out, audit | One consumer per message: queue (SQS, RabbitMQ) | A queue deletes the message before a new consumer can replay |
| Batch versus stream | Stream for latency; batch for throughput and complex joins | Flink unifies both; replay the log for history | Processing-time windows give wrong results for late events |
| Quorum | N=3, W=2, R=2 | Payment writes: W=3; audit reads: R=3 | Sloppy quorum breaks the linearizability assumption |
| Conflict resolution | CRDT for mergeable data; server-timestamp LWW otherwise | Custom merge when the data type is not a set, counter, or register | Client-clock LWW silently discards concurrent writes |
| Time semantics | Event time with watermarks | Only when all producers are controlled and latency is bounded: processing time | Windows and joins misclassify late or out-of-order events |

### Choose the Isolation Level

> **Question:** A booking service checks that a seat is free, then marks it taken. Two users race for the same seat. Which isolation level prevents the double booking?

| Option | Choice |
|---|---|
| **A** | Read committed with application retries |
| **B** | Snapshot isolation |
| **C** | Serializable snapshot isolation |
| **D** | Repeatable read with a longer transaction timeout |

<details>
<summary>Reveal the answer</summary>

**C.** Both transactions read the same predicate — the seat is free — and write different rows. Each write is valid alone, but together they violate the invariant. That is write skew. Read committed and snapshot isolation permit it; a longer timeout changes the timing, not the correctness. SSI tracks the anti-dependency and aborts one transaction, which the application retries. A unique constraint on the seat is the simpler alternative when the invariant is expressible as a constraint.

</details>

## Apply It

**Answer skeleton:** access pattern → data model → storage engine → replication and partitioning → isolation and consistency → derived views.

### Scenario 1 — The Payment Ledger

> **Predict:** Two concurrent withdrawals each read a $1,000 balance and each withdraw $800. The balance check is application code. What happens under Read Committed, and how do you fix it?

<details>
<summary>Reveal the model answer</summary>

Both transactions read $1,000, both decide the withdrawal is safe, and both write a new balance. The second write overwrites the first: a lost update and a double-spend. Read Committed does not prevent write skew or lost updates.

Fix: use `SERIALIZABLE` (SSI) for the balance check and write, or enforce a database constraint that makes the invalid state impossible. Add an idempotency key per withdrawal request and an append-only ledger entry so retries cannot double-apply. SSI aborts one transaction; the application retries it.

**What earns the point:** naming write skew, not just "use a transaction," and adding idempotency.

</details>

### Scenario 2 — 500K Writes per Second

> **Predict:** You need 500K writes/s, 30-day retention, and range scans by time. B-tree or LSM? Which compaction strategy, and what does the read path cost?

<details>
<summary>Reveal the model answer</summary>

LSM-tree (Cassandra or RocksDB). Writes are sequential appends to the memtable and commit log, not random page updates. Use leveled compaction for predictable read latency, and accept the ~10–30× write amplification. Partition by time bucket plus a hash to avoid hotspots. Use Bloom filters for missing-key reads; the read path checks the memtable, then SSTables from newest to oldest. TTL and rollups keep the 30-day window bounded.

**What earns the point:** connecting the workload to write amplification, compaction, and the read path rather than naming Cassandra.

</details>

### Scenario 3 — The Multi-Region Shopping Cart

> **Predict:** A cart must accept writes in three regions during a partition and merge concurrent adds from two devices. Which replication model and conflict strategy?

<details>
<summary>Reveal the model answer</summary>

Leaderless replication with N=3, W=2, R=2, sloppy quorum, and hinted handoff. The cart is merge-friendly: use an OR-Set CRDT so concurrent adds are unioned rather than overwritten. Read repair and anti-entropy converge replicas. Do not use last-write-wins: it silently drops one of the concurrent adds when clocks skew.

**What earns the point:** choosing the conflict strategy from the data type, and explaining what happens during the partition.

</details>

<details>
<summary>HLD answer skeletons — database, replication, stream</summary>

**Database selection:**

```text
1. Map entity relationships → relational / document / graph
2. State the consistency requirement → strong or eventual
3. Measure the read/write ratio → B-tree / LSM / column store
```

**Replication design:**

```text
1. Write concurrency → single-leader / multi-leader / leaderless
2. Lag tolerance → read-your-writes, monotonic, consistent prefix fixes
3. Quorum → N, W, R, and the sloppy-quorum policy
```

**Stream pipeline:**

```text
1. Time semantics → event time or processing time
2. Join type → stream-table or stream-stream
3. Completeness → watermark and allowed lateness
```

</details>

<details>
<summary>Leadership-round bridges</summary>

| Behavioral question | DDIA hook |
|---|---|
| "Describe a data architecture decision that affected multiple teams" | Storage engine, data model, or consistency-model choice |
| "How did you handle a database incident?" | Replication lag, write skew, hotspot, or compaction pause |
| "How did you teach a complex distributed-systems concept?" | Isolation levels, PACELC, or event-time semantics |

</details>

## The 45-Minute Defense

### Checkpoint 1 — Isolation

<details>
<summary>Why does snapshot isolation allow write skew?</summary>

Snapshot isolation gives each transaction a consistent snapshot, but it does not check whether the rows a transaction read were changed by another transaction that commits concurrently. Two transactions can read the same condition and write disjoint rows; each write is valid alone, but the pair violates the invariant. SSI adds anti-dependency tracking and aborts one transaction.

</details>

### Checkpoint 2 — Storage

<details>
<summary>Why is an LSM-tree write-optimized but read-amplified?</summary>

Writes append to a memtable and flush sorted SSTables sequentially; no random page updates. Reads must check the memtable and potentially several SSTables, so they trade write speed for read amplification. Bloom filters and sparse indexes reduce the cost, but compaction still rewrites data and can spike read latency.

</details>

### Checkpoint 3 — Quorums

<details>
<summary>What does W + R > N guarantee, and what does it not guarantee?</summary>

It guarantees that a read quorum intersects a write quorum when the write succeeded under a strict quorum. It does not guarantee linearizability when sloppy quorums accept writes outside the preference list, when concurrent writes create siblings, or when asynchronous read repair returns a stale value. It also says nothing about clock ordering.

</details>

### Checkpoint 4 — Stream Time

<details>
<summary>Why use event time instead of processing time?</summary>

Event time is when the event happened; processing time is when the processor saw it. Mobile devices, offline queues, and network delays reorder events, so processing-time windows mix events from different real-time periods. Event time with watermarks and allowed lateness gives correct windows and joins.

</details>

### Five Phrases That Signal Depth

1. "The choice between a B-tree and an LSM-tree is a choice between read amplification and write amplification; I profile the read/write ratio and measure the amplification before deciding."
2. "Snapshot isolation prevents dirty reads, non-repeatable reads, and phantoms, but it does not prevent write skew; that needs serializable isolation, which PostgreSQL implements with SSI."
3. "Linearizability and serializability are often conflated: linearizability is a recency guarantee on one object; serializability is an isolation guarantee across a transaction."
4. "With N=3, W=2, R=2, W+R>N gives quorum overlap, but it does not guarantee linearizability when sloppy quorums or concurrent siblings are possible."
5. "Event time versus processing time is a correctness decision; processing time is only safe when all producers are controlled and latency is bounded."

### Interview Simulator

#### Question 1 — Walk me through how Cassandra handles a write.

<details>
<summary>Model answer</summary>

The coordinator hashes the partition key to find the replicas. Each replica appends to its commit log and writes to its memtable, then acknowledges according to the write consistency level. When the memtable exceeds its threshold, it flushes to a sorted SSTable; compaction merges SSTables in the background. If a replica is unavailable, hinted handoff stores the write on a reachable node and delivers it later. The read path checks the memtable, then Bloom filters and SSTables, and may read-repair stale replicas.

</details>

**What earns the point:** the write path, the flush/compaction step, and one failure behavior.

#### Question 2 — How do you prevent double-spend in a payment system?

<details>
<summary>Model answer</summary>

Use a serializable transaction for the balance check and debit, or a database constraint that makes a negative balance impossible. Add an idempotency key per request and an append-only ledger so retries and duplicate deliveries cannot apply twice. Under SSI, one of two conflicting transactions aborts and is retried. Application-level read-then-write under Read Committed is not sufficient.

</details>

**What earns the point:** naming write skew and idempotency, not just "use a transaction."

#### Question 3 — What consistency guarantees does your design provide?

<details>
<summary>Model answer</summary>

I state it per operation using PACELC. During a partition, the profile service chooses availability and eventual convergence; the payment service chooses consistency and becomes unavailable without quorum. In normal operation, the profile reads from the nearest replica for latency; payments wait for quorum. I distinguish linearizability (recency on one object) from serializability (isolation across a transaction).

</details>

**What earns the point:** per-operation guarantees and the partition behavior, not a single "strong" or "eventual" label.

#### Question 4 — How do you handle read-your-writes in a multi-region setup?

<details>
<summary>Model answer</summary>

Route the user's reads to the leader for a short window after a write, or attach a version/timestamp to the session and wait until the replica has caught up. Session affinity prevents monotonic-reads violations. If the user must read from a local replica, use causal consistency or a read token from the write response. The cost is additional latency or leader load; the benefit is that the user never sees their own update disappear.

</details>

**What earns the point:** naming the anomaly and the trade-off, not just "use sticky sessions."

#### Question 5 — How would you build a real-time fraud detection pipeline?

<details>
<summary>Model answer</summary>

Ingest transactions into Kafka. Process with Flink using event time and watermarks. Join the transaction stream with a user-behavior stream over a 15-minute window; keep unmatched events in keyed state backed by RocksDB. Emit suspicious patterns — more than five transactions from more than three geos in 15 minutes — to a Kafka topic consumed by the blocking service. Use exactly-once sink semantics or idempotent writes; route late data to a side output.

</details>

**What earns the point:** event time, state, and the failure path for late data.

### Decision Fork

> **Choose:** A global user profile service: single-leader with read replicas, or leaderless Dynamo-style?

<details>
<summary>Reveal the recommendation</summary>

Single-leader with read replicas for the profile. Profile updates are relatively rare, conflicts are not merge-friendly, and users expect to read their own writes. Route post-write reads to the leader and use session affinity. Use leaderless replication for the cart, where concurrent adds are mergeable with an OR-Set CRDT. Reverse the profile decision if multi-region write availability becomes more important than conflict-free profile reads.

</details>

### Spot the Mistake

> **Scenario:** A candidate uses last-write-wins for a shopping cart, W=1 and R=1 for payments, and wall-clock timestamps to order events.

<details>
<summary>Reveal the errors</summary>

1. LWW silently drops concurrent cart additions when clocks skew; use an OR-Set CRDT.
2. W=1 and R=1 give W+R=N, so a read is not guaranteed to see the latest write; use N=3, W=2, R=2 or stronger for payments.
3. Wall clocks are not synchronized across nodes and cannot order events; use logical clocks or version vectors.
4. There is no idempotency key, so retries can double-apply a payment.

</details>

### Interviewer Interrupt

> **Interviewer:** "N=3, W=2, R=2, and one node is partitioned. Is the system linearizable?"

<details>
<summary>Model answer</summary>

Not necessarily. W+R>N gives quorum overlap only when the write succeeded under a strict quorum. Sloppy quorum and hinted handoff can accept writes outside the preference list; read repair is asynchronous; concurrent writes create siblings. A linearizable read needs a leader lease, a quorum read that repairs before returning, or consensus. I would state the guarantee per operation and name the partition behavior.

</details>

### Teach-Back

> **Explain write amplification without notes, and say why it matters for SSDs.**

<details>
<summary>Model answer</summary>

Write amplification is bytes written to storage divided by bytes written by the application. A leveled LSM-tree rewrites data as it moves through levels, typically 10–30×; a B-tree rewrites pages and WAL records, typically 2–5×. Higher amplification consumes SSD endurance and sustained write bandwidth, and compaction competes with foreground reads. The number belongs in the storage-engine decision, not in a footnote.

</details>

### One-Minute Recall

<details>
<summary>Six numbers from this page</summary>

3 pillars · 12 chapters · 4 storage families · 3 replication modes · 2 processing models · W + R > N.

</details>

## Failure Modes of Applying the Book

| Misapplication | What happens | Fix |
|---|---|---|
| Using the database default isolation for a ledger | Write skew or lost update creates a double-spend | Serializable isolation, a database constraint, and idempotency keys |
| Choosing LSM for read-heavy OLTP without tuning compaction | Compaction spikes P99 latency and consumes SSD write bandwidth | Choose a B-tree, or tune leveled compaction and monitor it |
| Using client-clock last-write-wins for mergeable data | Concurrent writes silently overwrite each other | Server timestamps for scalars; CRDTs for sets, counters, and carts |
| Treating a cache or search index as the source of truth | The view drifts and cannot be rebuilt | CDC from the source of truth; make every derived view replayable |
| Dual-writing to two systems in one request | A partial failure leaves the systems inconsistent | Write once to a log or outbox; derive the second view asynchronously |
| Using processing time for mobile or offline events | Windows and joins include the wrong events | Event time with watermarks and an allowed-lateness policy |

## Flashcards

<details>
<summary>1. What are the three pillars of a data system?</summary>

Reliability (fault tolerance), scalability (handling growth), and maintainability (operability, simplicity, evolvability).

</details>

<details>
<summary>2. How does a B-tree write differ from an LSM-tree write?</summary>

A B-tree locates and modifies a page in place, writing a WAL first. An LSM-tree appends to a memtable and commit log, flushes a sorted SSTable, and compacts in the background.

</details>

<details>
<summary>3. What is write amplification?</summary>

The ratio of bytes written to storage to bytes written by the application. B-trees are roughly 2–5×; leveled LSM-trees are roughly 10–30×.

</details>

<details>
<summary>4. What does a Bloom filter guarantee?</summary>

"No" is definitive: the key is definitely not in the SSTable. "Maybe" can be a false positive. A ~1% false-positive rate eliminates most unnecessary disk reads.

</details>

<details>
<summary>5. How do you fix a read-your-writes violation?</summary>

Route the user's own reads to the leader for a short window after a write, or track the write timestamp/version and wait for the replica to catch up.

</details>

<details>
<summary>6. How do you fix a monotonic-reads violation?</summary>

Use session affinity so each user reads from the same replica, or use a consistency token that guarantees the replica has caught up.

</details>

<details>
<summary>7. How do you fix a consistent-prefix violation?</summary>

Put causally related writes on the same partition, or use causal timestamps so the reader sees the question before the answer.

</details>

<details>
<summary>8. What does W + R > N guarantee, and what does it miss?</summary>

It guarantees quorum overlap when the write succeeded under a strict quorum. It does not guarantee linearizability with sloppy quorums, concurrent siblings, or asynchronous read repair.

</details>

<details>
<summary>9. Write skew versus lost update?</summary>

Lost update: two read-modify-write transactions overwrite the same row. Write skew: two transactions read the same condition and write different rows, each valid alone but together violating an invariant.

</details>

<details>
<summary>10. Linearizability versus serializability?</summary>

Linearizability is a recency guarantee on one object and operation. Serializability is an isolation guarantee across multiple objects in a transaction. You can have one without the other.

</details>

<details>
<summary>11. What is PACELC?</summary>

During a partition, choose availability or consistency; else, choose latency or consistency. It is more useful than CAP because it states the normal-operation trade-off.

</details>

<details>
<summary>12. Event time versus processing time?</summary>

Event time is when the event happened; processing time is when the processor saw it. Event time with watermarks is correct for late and out-of-order data.

</details>

<details>
<summary>13. What is a watermark?</summary>

An assertion that all events with event time below a threshold have arrived. Events after the watermark are late data and need an ignore, reopen, or side-output policy.

</details>

<details>
<summary>14. When do you use a log instead of a queue?</summary>

Use a log for replay, fan-out to multiple consumer groups, audit trails, and event sourcing. Use a queue when one consumer should process each message and the message can be deleted after acknowledgment.

</details>

<details>
<summary>15. Source of truth versus derived data?</summary>

The source of truth is where data is first written. Derived data is computed from it and can be rebuilt by replaying the source. If you cannot rebuild it, you are treating it as authoritative.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ DDIA — THE ONE-SCREEN MODEL                                          │
├──────────────────────────────────────────────────────────────────────┤
│ 3 PILLARS   Reliability · Scalability · Maintainability              │
│ 3 MOVES     Access pattern → distribution → derived views            │
│ 1 QUESTION  What happens during a partition?                         │
├──────────────────────────────────────────────────────────────────────┤
│ STORAGE                                                              │
│ B-tree: read-optimized; 4 KB pages; WAL; 2–5× write amp              │
│ LSM:    write-optimized; memtable → SSTable → compaction; 10–30×     │
│ Column: OLAP; compress + vectorize; read only needed columns         │
├──────────────────────────────────────────────────────────────────────┤
│ REPLICATION                                                          │
│ Single-leader: simple; lag anomalies (RYW, monotonic, prefix)        │
│ Multi-leader: multi-DC; conflicts → LWW / CRDT / custom              │
│ Leaderless: W + R > N; sloppy quorum + hinted handoff                │
├──────────────────────────────────────────────────────────────────────┤
│ TRANSACTIONS                                                         │
│ Read committed: no dirty reads; write skew possible                  │
│ Snapshot: no dirty/non-repeatable/phantom; write skew possible       │
│ Serializable: SSI prevents write skew; aborts on anti-dependency     │
├──────────────────────────────────────────────────────────────────────┤
│ CONSISTENCY                                                          │
│ Linearizable: recency on one object                                  │
│ Serializable: isolation across a transaction                         │
│ PACELC: partition → A/C; else → L/C                                  │
├──────────────────────────────────────────────────────────────────────┤
│ DERIVED DATA                                                         │
│ Batch: bounded; map → shuffle → reduce; broadcast hash join          │
│ Stream: unbounded; event time + watermarks; Kafka log = replay       │
│ Source of truth → CDC/log → rebuildable views; never dual-write      │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for HLD deep dives on storage, replication, transactions, or streaming | You have not designed a basic system yet; start with [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) |
| You need to justify a database or consistency choice with amplification, quorum, and isolation language | You need a product-specific tuning guide; use the technology deep dives |
| You want a reference for production failure modes, not just happy-path designs | You need a quick interview primer the night before; use the [cheat card](#one-screen-cheat-card) and flashcards |

## Related

| Document | Connection |
|---|---|
| [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) | The interview-design baseline that DDIA deepens |
| [Alex Xu Vol. 2](alex-xu-system-design-vol2.md) | Harder designs that apply DDIA trade-offs |
| [Fundamentals of Software Architecture](fundamentals-of-software-architecture-richards-ford.md) | Architecture characteristics and style trade-offs |
| [Observability Engineering](observability-engineering-majors-fong-jones-miranda.md) | Operating the systems DDIA helps you design |
| [The Art of Scalability](art-of-scalability-abbott-fisher.md) | The AKF scale cube and organizational constraints |
| [PostgreSQL deep dive](../../technologies/postgresql/README.md) | B-tree, MVCC, WAL, vacuum, and isolation in practice |
| [Redis deep dive](../../technologies/redis/README.md) | Caching, persistence, and cluster behavior |
| [DynamoDB deep dive](../../technologies/dynamodb/README.md) | Partitioning, quorums, GSIs, and adaptive capacity |
| [CAP and PACELC](../../Architecture/distributed-systems/cap-and-pacelc.md) | The consistency framing in one place |
| [Consistency models](../../Architecture/distributed-systems/consistency-models.md) | Linearizability, causal, and eventual guarantees |
| [Isolation levels and write skew](../../Architecture/db-design/isolation-levels-and-write-skew.md) | The transaction anomaly drill |
| [Distributed failure scenarios](../../Architecture/distributed-systems/failure-scenarios.md) | Worked partition, clock, and failover incidents |
| [SQL versus NoSQL](../../HLD/trade-offs/sql-vs-nosql.md) | The data-model decision in interview form |
| [Strong versus eventual consistency](../../HLD/trade-offs/strong-vs-eventual-consistency.md) | The consistency trade-off in interview form |
| [Batch versus streaming](../../HLD/trade-offs/batch-vs-streaming.md) | The processing-model trade-off in interview form |

**Complementary books:** *Database Internals* (Petrov) for storage-engine implementation depth; *Understanding Distributed Systems* (Vitillo) for a lighter conceptual pass; *Kafka: The Definitive Guide* for Chapter 11 implementation detail.

### Operational Lens

| DDIA topic | What to monitor |
|---|---|
| Replication lag | `replication_lag_seconds` per replica; alert above the read-your-writes budget |
| Partition hotspots | Request rate and latency by partition key; histogram skew |
| LSM compaction | P99 write/read spikes during compaction; disk saturation |
| Leader election | Election frequency per hour; flapping leaders |
| Kafka consumer lag | `kafka_consumer_group_lag` per topic-partition |
| MVCC vacuum | `pg_stat_bgwriter`, `pg_stat_database`, table bloat |
| Sloppy quorum | Hinted-handoff events; frequency and age |
| Stream watermarks | Watermark lag versus event time; late-data volume |

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the three pillars and the three moves
- [ ] 3 — I can draw the operating model
- [ ] 4 — I can choose a storage engine, replication model, and isolation level
- [ ] 5 — I can defend the choices under a partition and a 10× scale follow-up




