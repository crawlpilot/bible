# Redis — Trade-Offs and Alternatives

**Scope:** Redis's position on consistency, durability, and scale; how it compares with Memcached, DynamoDB, Cassandra, PostgreSQL, and Kafka; and when to choose something else.

---

## 1. CAP and PACELC Position

Redis is often described as **AP**, but the accurate statement is more nuanced.

### Single node

A single Redis node executes one command at a time. For a single key, operations are **linearizable**: every client sees the same order of writes, and a read returns the latest acknowledged write. There is no partition to tolerate because there is one node.

### Replicated deployment

With asynchronous primary → replica replication:

```text
Client → Primary: SET k v   (acknowledged)
Primary → Replica: SET k v  (in flight)
Primary crashes before the replica applies it
Replica promoted → GET k returns the old value
```

The acknowledged write is lost. This is an **AP** system under a network partition or failover: it prioritizes availability and low latency over consistency.

`WAIT numreplicas timeout` narrows the window by blocking until replicas acknowledge, but:

- It is not a consensus protocol; it does not prevent a split-brain primary from accepting writes.
- It adds latency proportional to replication RTT.
- It does not make reads on a replica linearizable.

### PACELC

| Condition | Choice |
|---|---|
| Partition (P) | Availability (A) — the primary keeps accepting writes; replicas may serve stale reads |
| Else (E) | Latency (L) — asynchronous replication and in-memory serving prioritize latency over consistency |

**Interview framing:** "Redis is single-node linearizable per key, but the replicated system is eventually consistent. I would not use it for a bank balance without a durability and consensus layer in front of it."

---

## 2. Durability Trade-Offs

| Configuration | Loss window | Write latency | Throughput | Use |
|---|---|---:|---:|---|
| No persistence | Entire dataset on restart | Lowest | Highest | Pure cache, reconstructible |
| RDB every 5 min | Up to 5 min | Low (fork pauses) | High | Warm restart, backups |
| RDB every 1 min | Up to 1 min | Fork pauses | High | Cache with faster recovery |
| AOF `everysec` | ~1 s | Moderate | High | Session/queue with bounded loss |
| AOF `always` | ~0 (one write) | High (fsync per write) | Low | Near-durable, small write rate |
| AOF + replica + `WAIT` | Bounded by replica ack | Higher | Lower | Stronger durability, not consensus |

**The key point:** durability and latency are coupled. `appendfsync always` can reduce throughput by 5–10× on spinning disks and 2–3× on NVMe. Most production systems use `everysec` and accept a ~1-second loss window, because the data is reconstructible or the business can tolerate it.

**RDB is not a backup strategy by itself.** A snapshot every 5 minutes means a node loss can lose 5 minutes of writes. If that is unacceptable, use AOF, replicas, and an external write-ahead log (Kafka, PostgreSQL) as the source of truth.

---

## 3. Consistency Options

| Option | Consistency | Latency | Use |
|---|---|---|---|
| Single primary, all reads/writes | Linearizable per key | Lowest | Sessions, counters, locks |
| Primary writes, replica reads | Eventually consistent | Lower read latency | Read-heavy caches |
| `WAIT` after write | Bounded staleness | +1 RTT | Near-durable writes |
| Client-side caching (tracking) | Invalidation-based | Lowest read latency | Static hot data |
| Redlock (multi-node lock) | Contentious; not fault-tolerant | +RTT | **Avoid for correctness-critical locks** |

**Redlock:** the multi-node locking algorithm proposed by antirez. Martin Kleppmann's critique is required reading: Redlock cannot guarantee mutual exclusion under process pauses, clock jumps, or network delays without fencing tokens. For distributed locks, use a system with consensus (etcd, ZooKeeper) or design idempotent operations with fencing tokens. Redis `SET NX PX` is fine for **best-effort** locking (avoid duplicate work), not for **correctness** (prevent double spend).

**Cache consistency patterns:**

| Pattern | How | Trade-off |
|---|---|---|
| Cache-aside | App reads cache, on miss reads DB and populates | Simple; stale on write until TTL |
| Write-through | App writes cache and DB together | Consistent-ish; dual-write failure |
| Write-behind | App writes cache, async flush to DB | Fast; data loss risk |
| TTL-only | Expire after N seconds | Simple; bounded staleness |
| CDC invalidation | DB change stream deletes cache key | Near-real-time; pipeline complexity |

**The dual-write problem:** updating the database and deleting the cache are not atomic. The standard fix is **delete cache after DB commit**, plus a TTL as a backstop, plus a change-data-capture stream for critical keys. Do not update the cache before the DB commit — a failed commit leaves a permanently wrong cache entry.

---

## 4. Comparison: Redis vs Memcached

| Dimension | Redis | Memcached |
|---|---|---|
| Data structures | Strings, hashes, lists, sets, zsets, streams, HLL, geo | Strings/blobs only |
| Threading | Single-threaded command execution (I/O threads optional) | Multi-threaded |
| Throughput per node | 100K–200K ops/s; 1M+ pipelined | 500K–1M+ ops/s |
| Persistence | RDB + AOF | None |
| Replication | Async primary/replica | None (client-side sharding) |
| Cluster | Built-in, 16K slots | Client-side consistent hashing |
| Memory efficiency | Higher overhead for small values | Lower overhead per item |
| Eviction | LRU/LFU/TTL/random | LRU |
| Pub/Sub | Yes | No |
| Transactions/Lua | Yes | No (`gets`/`cas` only) |
| Operational complexity | Higher | Lower |

**Recommendation:**

- **Memcached** when you need a pure, multi-threaded, horizontally sharded object cache with the lowest possible overhead and no persistence.
- **Redis** when you need data structures, atomic operations, replication, persistence, or pub/sub. The operational cost is justified by the feature set.

At FAANG scale, both are common: Memcached for raw page/object caching, Redis for rate limits, queues, leaderboards, and session state.

---

## 5. Comparison: Redis vs DynamoDB

| Dimension | Redis | DynamoDB |
|---|---|---|
| Model | In-memory data structures | Managed key-value/document |
| Latency | Sub-ms | Single-digit ms (often 1–5 ms) |
| Scale | Vertical per node + cluster shards | Effectively unlimited, managed |
| Durability | Optional, async replication | 11 nines, replicated across AZs |
| Consistency | Single-node linearizable; eventual replicas | Strong or eventual per read |
| Query | Key + data-structure operations | Key, GSI, LSI, PartiQL |
| Cost | RAM-bound; predictable at steady state | Pay per request + storage; can spike |
| Ops | You run it (or ElastiCache) | Fully managed |
| Best for | Hot state, caching, counters, queues | Durable, scalable system of record |

**Decision rule:** if the data must survive a node failure without reconstruction and the access pattern is key-based, DynamoDB is the safer default. If the data is hot, reconstructible, and needs sub-millisecond atomic operations, Redis.

---

## 6. Comparison: Redis vs Cassandra

| Dimension | Redis | Cassandra |
|---|---|---|
| Storage | RAM | Disk (LSM-tree) |
| Latency | Sub-ms | 1–10 ms |
| Throughput | 100K–1M ops/s per node | 50K–500K writes/s per node |
| Data volume | GBs per node | TBs per node |
| Durability | Optional | Durable by default |
| Consistency | Single-node linearizable | Tunable quorum |
| Query | Data-structure commands | CQL, partition-key access |
| Multi-region | Cluster with async replication | Active-active multi-DC |
| Best for | Hot state | Large, write-heavy, durable datasets |

**Decision rule:** Redis is a cache/hot-state layer; Cassandra is a durable, write-heavy store. They are complementary: Cassandra for the durable timeline, Redis for the hot 300 entries.

---

## 7. Comparison: Redis vs PostgreSQL

| Dimension | Redis | PostgreSQL |
|---|---|---|
| Model | Key-value data structures | Relational, SQL, ACID |
| Latency | Sub-ms | 1–10 ms |
| Durability | Optional | WAL, synchronous commit |
| Transactions | Single-key / same-slot Lua | Full ACID, multi-row, multi-table |
| Queries | Key + structure ops | Joins, aggregations, indexes |
| Scale | Cluster shards | Vertical + read replicas + sharding |
| Best for | Cache, counters, queues | System of record, complex queries |

**Decision rule:** PostgreSQL for correctness and relationships; Redis for the hot path in front of it. Do not replace a relational transaction with a Redis Lua script unless the operation is genuinely single-key and the data is reconstructible.

---

## 8. Comparison: Redis vs Kafka (for queues)

| Dimension | Redis Lists/Streams | Kafka |
|---|---|---|
| Durability | Memory + optional AOF | Disk, replicated |
| Retention | Until consumed/trimmed | Time/size-based, replayable |
| Consumer groups | Streams support groups | First-class |
| Ordering | Per key/list | Per partition |
| Throughput | 100K+/s | 1M+/s |
| Latency | Sub-ms | 5–50 ms |
| Best for | Small jobs, RPC-ish queues | Event streaming, replay, multiple consumers |

**Decision rule:** Redis Streams for lightweight job queues with low latency and small backlog; Kafka for durable event logs, replay, and multiple independent consumers. Redis Lists are the simplest queue but have no acknowledgement — a crashed worker loses the job unless you use `BRPOPLPUSH`/`LMOVE` to a processing list.

---

## 9. Decision Flowchart

```text
Do you need sub-millisecond access to hot data?
│
├─ No → Use PostgreSQL / DynamoDB / Cassandra for durable storage.
│
└─ Yes
   │
   ├─ Is the data reconstructible from a system of record?
   │   ├─ Yes → Redis as a cache. TTL + eviction. Accept loss on failover.
   │   └─ No
   │       ├─ Can you tolerate ~1 s of loss? → Redis + AOF everysec + replicas.
   │       └─ No → Do not use Redis as the system of record. Use a durable DB,
   │               or keep a WAL (Kafka/Postgres) as the source of truth.
   │
   ├─ Do you need data structures/atomic ops (zsets, Lua, streams)?
   │   ├─ Yes → Redis.
   │   └─ No  → Memcached may be simpler and faster per node.
   │
   ├─ Does the dataset fit in RAM (with 1.5–2× overhead)?
   │   ├─ Yes → Single node or Sentinel.
   │   └─ No  → Redis Cluster, or a disk-based store (Cassandra/DynamoDB).
   │
   └─ Do you need cross-key transactions?
       ├─ Same slot → Redis Lua / MULTI.
       └─ Cross-slot → PostgreSQL/Spanner; redesign the data model.
```

---

## 10. Trade-Off Summary

| Decision | Choose Redis | Choose the alternative | Recommendation |
|---|---|---|---|
| Cache | Need structures, persistence, replication | Pure object cache, lowest overhead | Redis unless Memcached's simplicity wins |
| Durable store | Data reconstructible, loss tolerant | Must survive failover | PostgreSQL/DynamoDB/Cassandra |
| Queue | Low latency, small backlog | Replay, multiple consumers, durability | Kafka for event logs; Redis Streams for jobs |
| Locking | Best-effort mutual exclusion | Correctness-critical exclusion | etcd/ZooKeeper or fencing tokens |
| Counters | Atomic, high-frequency | Auditable financial counters | Redis for rate limits; DB for money |
| Sessions | TTL, fast reads | Regulatory durability | Redis + AOF everysec, or DB-backed sessions |
| Leaderboard | Sorted sets | Complex ranking with joins | Redis |
| Geospatial | Simple radius queries | Route optimization, traffic | Redis GEO for candidate search; specialized service for routing |

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you state the consistency model precisely?** "AP" is not enough; say single-node linearizable, replicated eventually consistent, and explain the failover loss window.
2. **Do you know the durability knobs?** RDB vs AOF, `everysec` vs `always`, fork pauses, and why most systems accept ~1 s loss.
3. **Can you compare alternatives on the right axes?** Memcached on threading/features, DynamoDB on durability/scale, Kafka on replay/durability.
4. **Do you understand the dual-write problem?** Cache invalidation is a distributed-systems problem, not a `DEL` call.
5. **Would you use Redlock?** The correct answer is "not for correctness-critical locks" and explain fencing tokens.

**30-second answer:**

> "Redis is single-node linearizable but eventually consistent across replicas, and replication is asynchronous, so a failover can lose about a second of writes with AOF everysec. That makes it a cache or hot-state store, not a system of record. I choose it for sub-millisecond data structures and atomic single-key operations; I choose Memcached for a pure multi-threaded object cache, DynamoDB for durable scale, and Kafka when I need replay. Cache invalidation is the hard part — I delete after commit, keep a TTL, and use CDC for critical keys."
