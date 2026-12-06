# Redis — Overview & Decision Guide

**Type**: In-memory data-structure store  
**CAP Position**: AP by default (asynchronous replication); CP-ish only within a single node's command execution  
**Consistency Model**: Single-node linearizable per key; cross-node/replica eventually consistent  
**Data Model**: Keys → strings, hashes, lists, sets, sorted sets, streams, HLL, bitmaps, geospatial  
**Durability**: Optional RDB snapshots + AOF; not a system of record by default  
**Origin**: Created by Salvatore Sanfilippo (antirez) in 2009; Redis Ltd. maintains it

---

## What Is Redis?

Redis is a single-threaded (for command execution) in-memory data-structure server. It keeps the entire dataset in RAM, serves most operations in under a millisecond, and exposes rich primitives — sorted sets, streams, Lua scripting, atomic counters — that turn "cache" into a general-purpose real-time data platform.

The design philosophy is deliberately narrow:

- **Memory is the storage engine.** Persistence is a backup/recovery mechanism, not the primary access path.
- **One command executes at a time.** This removes internal locking and makes every single-key operation atomic.
- **Data structures are the API.** You do not bring your own schema; you choose the structure that makes the operation O(1) or O(log n).
- **The network is the bottleneck.** Pipelining, Lua, and client-side caching exist to reduce round trips.

Redis is not a database in the PostgreSQL sense. It is a **latency-optimized operational store** that sits beside the system of record.

---

## Quick-Reference Card

| Property | Value |
|---|---|
| Command execution | Single-threaded event loop (I/O threads optional since 6.0) |
| Typical latency | p50 ~100 µs, p99 < 1 ms on a local network |
| Throughput per node | 100K–200K ops/s simple commands; 1M+ with pipelining |
| Max key/value size | 512 MB (practical limit much lower) |
| Persistence | RDB snapshot, AOF (append-only file), or both |
| Replication | Async primary → replicas; `WAIT` for bounded confirmation |
| Clustering | 16,384 hash slots; CRC16 key hashing; gossip + cluster bus |
| Eviction | LRU/LFU approximations, random, TTL; `noeviction` default |
| Expiry | Lazy on access + active sampling 10×/s |
| Transactions | `MULTI/EXEC`, `WATCH` optimistic locking; Lua is atomic |
| Pub/Sub | Fire-and-forget; no persistence; use Streams for durability |
| Memory overhead | ~1.2–2× raw data (dict, allocator, fragmentation) |
| Persistence loss window | RDB: minutes; AOF `everysec`: ~1 s; AOF `always`: ~0 |

---

## Decision Drivers: When to Choose Redis

**Choose Redis when most of the following are true:**

1. **Latency is the product.** Session lookups, rate-limit counters, feature flags, leaderboards, real-time presence — operations that must complete in under a millisecond.
2. **The data fits in memory, or a hot subset does.** 100 GB of RAM is affordable; 10 TB is not. Redis is a cache or a hot-state store, not a data lake.
3. **The access pattern maps to a data structure.** Sorted sets for leaderboards, streams for event delivery, hashes for objects, HLL for cardinality, bitmaps for presence.
4. **You can tolerate bounded loss.** If the node dies, a few seconds of writes may be lost unless AOF `always` is configured (at a latency cost).
5. **You need atomic single-key operations.** `INCR`, `SETNX`, `ZADD`, Lua scripts — Redis is excellent at "check and mutate" on one key.
6. **You can shard by key.** Cluster or client-side sharding; no cross-slot transactions.

**The single most important question:** *Is this data reconstructible from a system of record?* If yes, Redis is a cache and can be flushed. If no, you need persistence, replication, and a clear RPO — or a different database.

---

## Use Cases

| Use Case | Why Redis Fits | Example |
|---|---|---|
| **Cache / read-through** | Sub-ms reads, TTL, eviction policies | Product pages, user profiles, feed pages |
| **Session store** | Fast reads/writes, TTL, atomic updates | Web sessions, auth tokens |
| **Rate limiting** | Atomic `INCR`/Lua, TTL windows | API quotas, login throttling |
| **Leaderboards** | Sorted sets, O(log n) rank | Gaming, engagement rankings |
| **Counters / metrics** | Atomic increments, HLL, bitmaps | Views, unique visitors, DAU |
| **Job queues** | Lists/streams, blocking pops, consumer groups | Background jobs, task queues |
| **Pub/Sub / presence** | Low-latency fanout, TTL heartbeats | Chat presence, notifications |
| **Geospatial** | GEO commands backed by sorted sets | Nearby drivers, stores |
| **Idempotency keys** | `SET NX EX`, atomic | Payment retries, API dedup |
| **Feature flags / config** | Fast reads, pub/sub invalidation | Runtime configuration |

---

## Anti-Patterns: When NOT to Use Redis

| Situation | Better Alternative |
|---|---|
| **Primary system of record** with strict durability | PostgreSQL, DynamoDB, Cassandra |
| **Dataset much larger than RAM** | Cassandra, S3, ClickHouse |
| **Complex queries, joins, aggregations** | PostgreSQL, ClickHouse |
| **Multi-key transactions across shards** | PostgreSQL, Spanner, CockroachDB |
| **Durable event log with replay** | Kafka, Redis Streams (small scale) |
| **Large binary objects (video, images)** | S3 + CDN |
| **Analytics over billions of rows** | ClickHouse, BigQuery |
| **Strong global consistency** | Spanner, DynamoDB strong reads |
| **Search with relevance ranking** | Elasticsearch, OpenSearch |

**The classic mistake:** using Redis as the only store for user data, then discovering that a failover loses 30 seconds of writes and the backup is a 6-hour-old RDB. Redis is a cache unless you have explicitly designed for durability.

---

## Key Numbers (Production Scale)

| Metric | Typical | Large Production |
|---|---|---|
| Dataset per node | 10–50 GB | 100–200 GB (with care) |
| Ops/s per node | 100K–200K | 1M+ with pipelining |
| p99 latency (same AZ) | 0.5–1 ms | 0.2–0.5 ms |
| Replication lag | < 10 ms | 1–50 ms cross-region |
| Cluster size | 3–12 nodes | 100+ nodes, 16K slots |
| Failover time (Sentinel/Cluster) | 5–30 s | 10–60 s with quorum |
| Fork pause (RDB/AOF rewrite) | 10–100 ms per GB | Seconds at 100 GB |
| Memory overhead | 1.2–1.5× | 2× with fragmentation |

---

## File Map

| File | What's Inside |
|---|---|
| [01-architecture.md](01-architecture.md) | Event loop, data structures, memory model, replication, cluster, persistence |
| [02-read-write-path.md](02-read-write-path.md) | Command execution, expiry, eviction, replication propagation, Lua, cluster redirects |
| [03-trade-offs-and-alternatives.md](03-trade-offs-and-alternatives.md) | CAP/durability, vs Memcached / DynamoDB / Cassandra / Kafka, decision flowchart |
| [04-tuning-guide.md](04-tuning-guide.md) | `maxmemory`, eviction, persistence, pipelining, hot keys, latency, anti-patterns |
| [05-production-and-research.md](05-production-and-research.md) | Companies, incidents, operational lessons, FAANG interview framing |

---

## FAANG Interview Callout (30-second version)

> "Redis is an in-memory data-structure store with a single-threaded command loop, so every single-key operation is atomic without locks. I use it for hot state — sessions, rate limits, leaderboards, feed caches — never as the system of record. Replication is asynchronous, so failover can lose a small window of writes; `WAIT` can bound it, but the real answer is that the data must be reconstructible. Cluster gives horizontal scale via 16,384 hash slots, at the cost of cross-slot transactions. The main production risks are hot keys, big keys, fork pauses during persistence, and cache stampedes — all of which are design problems, not Redis bugs."
