# Redis — Production, Research, and Interview Framing

**Scope:** Where Redis came from, who runs it at scale, the failure patterns that show up repeatedly, and how to talk about it in a principal-level interview.

---

## 1. Origin and Design Lineage

Redis was created by **Salvatore Sanfilippo (antirez)** in 2009 while building a real-time web analytics product. He needed a store that could handle high write rates with predictable latency and richer operations than Memcached's `GET`/`SET`. The first version was a fork of the `rredis` key-value server; the name "Redis" comes from **RE**mote **DI**ctionary **S**erver.

There is **no foundational research paper** for Redis in the way Dynamo (2007) or Spanner (2012) have one. Its design lineage is engineering-driven:

| Influence | What Redis took |
|---|---|
| Memcached | In-memory key-value serving, simple protocol |
| LSM / B-tree databases | The idea that persistence is a separate, pluggable concern |
| Lua | Atomic server-side scripting |
| Erlang/actor systems | Single-threaded per-node execution, message-passing mindset |
| Unix reactor pattern | Event loop + non-blocking I/O |

The result is a system whose paper trail is the source code, the documentation, and antirez's blog rather than an academic publication. That matters in interviews: do not invent a paper; talk about the design choices and their consequences.

**Primary sources:**

- Source code: <https://github.com/redis/redis>
- Documentation: <https://redis.io/docs/latest/>
- antirez's blog: <http://antirez.com/>
- "Redis设计与实现" (Huang Jianhong) — the most detailed internals book
- "Redis in Action" (Josiah Carlson) — patterns and data modeling
- Kleppmann's Redlock critique: <https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html>

---

## 2. Companies Using Redis (and Why)

| Company | Publicly described use | Why Redis fit | Lesson |
|---|---|---|---|
| **Twitter** | Early timeline cache and timeline fanout | Sub-ms reads for millions of timelines; simple list/zset operations | Cache is not the source of truth; fanout strategy dominates |
| **Instagram** | Feed and activity data at scale | Fast reads for a read-heavy social product; hashes/lists | Large fleets need sharding and per-workload isolation |
| **GitHub** | Background jobs via Resque | Lists as queues; simple worker model | Queue durability depends on persistence and worker ack semantics |
| **Uber** | Caching and real-time state in dispatch | Low-latency reads; geospatial primitives | At 250K location updates/s, a custom in-memory index may beat Redis GEO |
| **Stripe** | Rate limiting and idempotency-adjacent state | Atomic counters and `SET NX` | Correctness still lives in the database; Redis is the fast path |
| **Airbnb** | Session and cache layers | TTL, fast reads | Session loss on failover must be acceptable or backed by a durable store |
| **Shopify** | Cache and queue workloads | Simple ops, predictable latency | Multi-tenant isolation prevents noisy neighbors |
| **Snap** | Ephemeral state and caching | TTL and low latency | Ephemeral data is a natural fit; durable data is not |

**Important:** these are architectural patterns, not endorsements of a specific configuration. The interesting interview material is *why* Redis fit and *what they had to build around it* — sharding, replication, isolation, and a durable system of record.

---

## 3. Operational Lessons from Production

### 3.1 Fork pauses grow with dataset size

`BGSAVE` and AOF rewrite fork a child. The fork itself copies page tables; the child then writes the snapshot. On a 100 GB instance, expect a **50–200 ms pause** at fork, and potentially more under heavy write load due to COW page faults.

**Symptom:** periodic p99 latency spikes every snapshot interval.
**Mitigation:** smaller nodes (10–50 GB), disable THP, schedule snapshots off-peak, use replicas for backups, or move to a persistence-free cache.

### 3.2 Full resync storms

When a replica falls too far behind, it requests a full resync. The primary forks, writes an RDB, and sends it. Several replicas doing this at once can saturate the primary's disk and network.

**Symptom:** replication lag spikes, primary CPU/disk spikes, repeated `Full resync` log lines.
**Mitigation:** size `repl-backlog-size` to cover peak write volume × expected disconnect time; add replicas in waves; use diskless replication (`repl-diskless-sync yes`) where appropriate; monitor `master_link_status` and offset deltas.

### 3.3 AOF fsync stalls

With `appendfsync everysec`, a slow disk can delay the background fsync. Redis may block writes for up to 2 seconds to avoid unbounded loss. `aof_delayed_fsync` increments.

**Symptom:** periodic 1–2 s write latency spikes; `aof_delayed_fsync > 0`.
**Mitigation:** use NVMe, isolate the AOF volume, set `no-appendfsync-on-rewrite no` carefully, monitor disk latency, or accept `everysec` with a replica.

### 3.4 Hot slots in Cluster

Cluster shards by key hash. A single hot key (celebrity, flash sale, global flag) lands on one slot and one master, regardless of cluster size.

**Symptom:** one master at 100% CPU while others are idle; p99 latency on that shard.
**Mitigation:** client-side cache, key replication with random suffixes, split counters, or move the hot key to a dedicated cluster.

### 3.5 Memory fragmentation after mass expiry

Deleting millions of keys does not necessarily return memory to the OS; jemalloc may hold free pages. `mem_fragmentation_ratio` rises.

**Symptom:** RSS stays high after a cache flush; `used_memory` low but `used_memory_rss` high.
**Mitigation:** `activedefrag yes` (Redis 4+), restart during a maintenance window, or accept the fragmentation if headroom exists.

### 3.6 Cache stampede

A hot key expires and thousands of requests hit the database simultaneously.

**Symptom:** database QPS spike correlated with cache TTL boundaries; latency cascade.
**Mitigation:** TTL jitter, single-flight, stale-while-revalidate, negative caching (§5 of the tuning guide).

### 3.7 Failover loses writes

Async replication means an acknowledged write can be lost when the primary dies before a replica applies it.

**Symptom:** after failover, a small number of recent writes are missing; application-level invariants break.
**Mitigation:** do not use Redis as the system of record; use `WAIT` for critical writes; reconcile from the durable store; design idempotent operations.

### 3.8 Resharding mistakes

Moving slots while clients use multi-key commands or while a large key is being migrated can cause `CROSSSLOT`, `ASK` loops, or latency spikes.

**Symptom:** `CROSSSLOT` errors, `TRYAGAIN`, elevated latency during migration.
**Mitigation:** hash tags, migrate in small batches, throttle `cluster-migration-barrier`, test with a canary client, monitor `cluster_migration`.

---

## 4. Failure Pattern Summary

| Failure | Detection | Immediate mitigation | Long-term fix |
|---|---|---|---|
| Fork pause | `latest_fork_usec`, p99 spikes | Off-peak snapshot | Smaller nodes, replica backups |
| Full resync storm | Replication logs, lag | Throttle replica reconnects | Larger backlog, diskless sync |
| AOF fsync stall | `aof_delayed_fsync` | Fail over to replica | NVMe, separate volume |
| Hot slot | Per-node CPU skew | Client cache, key replication | Re-shard or dedicated cluster |
| Fragmentation | `mem_fragmentation_ratio` | `activedefrag`, restart | Sizing headroom, allocation tuning |
| Stampede | DB QPS spike at TTL | Single-flight, stale serving | TTL jitter, early refresh |
| Failover loss | Post-failover reconciliation | Replay from durable store | `WAIT`, idempotency, system of record |
| Big key delete | Slowlog, latency spike | `UNLINK` | Split key, lazy free |
| Noisy neighbor | Per-tenant latency | Isolate workloads | Separate clusters by use case |

---

## 5. What Principal-Level Candidates Should Emphasize

1. **Redis is a cache unless proven otherwise.** The first question is "what is the system of record?" If the answer is Redis, the candidate must justify durability, failover, and reconciliation.
2. **Latency is a budget, not a benchmark.** Sub-millisecond p50 is easy; p99 under fork pauses, hot keys, and fsync stalls is the engineering problem.
3. **Memory is the capacity plan.** Raw data × overhead × fragmentation × fork headroom; shard before the node becomes operationally unwieldy.
4. **Failure modes are design inputs.** Hot keys, stampedes, and failover loss should be addressed in the architecture, not patched in production.
5. **The alternatives are complementary, not competitors.** Redis + PostgreSQL + Kafka + S3 is a normal stack; the principal question is which component owns which invariant.

---

## 6. Interview Questions and Answer Shapes

**Q1: "Design a cache for 100M users. Why Redis?"**
Start with the access pattern: profile reads, 10:1 read/write, 2 KB values, 90% hit ratio. Size the working set (hot 20% = 20M users × 2 KB = 40 GB), choose Redis for sub-ms reads and TTL, shard by user_id, add replicas for read scale, and put PostgreSQL behind it as the source of truth. Mention cache-aside, TTL jitter, and invalidation on write.

**Q2: "Redis is single-threaded. How does it handle 1M ops/s?"**
Pipelining amortizes RTT; simple commands are O(1); the bottleneck is the network, not CPU. For higher throughput, shard across Cluster nodes. For CPU-bound work (Lua, big collections), the single thread is a real limit — measure and redesign.

**Q3: "How do you make a distributed lock?"**
`SET key value NX PX 30000` for best-effort locking. For correctness, use fencing tokens and a consensus store (etcd/ZooKeeper), or design the operation to be idempotent. Explain why Redlock is not safe under process pauses without fencing.

**Q4: "What happens when Redis runs out of memory?"**
Depends on `maxmemory-policy`: `noeviction` returns OOM on writes; LRU/LFU evict sampled keys; TTL policies evict expiring keys. Eviction of a big key can block; use lazy free. The real fix is sizing and sharding, not tuning the policy after the incident.

**Q5: "How do you migrate a Redis cluster without downtime?"**
Dual-write to old and new clusters, backfill, verify with shadow reads, shift reads gradually, then cut writes. For same-version clusters, reshard slots incrementally with `redis-cli --cluster reshard`; for a major version, use a replica-based migration and a canary. Always have a rollback path and a reconciliation script.

**Q6: "Why not use Redis as the primary database?"**
Because replication is asynchronous and persistence has a loss window. A failover can lose writes, and a restart can lose minutes with RDB. If the business can tolerate that (cache, sessions, ephemeral state), fine; if not, use a durable database and keep Redis as the fast path.

---

## 7. 60-Second Summary

> "Redis is an in-memory data-structure server with a single-threaded command loop, so single-key operations are atomic and sub-millisecond. It scales by sharding across 16,384 hash slots, with asynchronous replication and optional RDB/AOF persistence. That makes it a cache or hot-state store, not a system of record: a failover can lose about a second of writes even with AOF everysec. I use it for sessions, rate limits, leaderboards, queues, and feed caches, and I design around hot keys, big keys, fork pauses, and stampedes. The alternatives are complementary: PostgreSQL for truth, Kafka for replay, DynamoDB for durable scale, Memcached for a pure object cache."

---

**Related:** [HLD: URL shortener](../../HLD/designs/url-shortener.md) for cache hierarchy, [HLD: Rate limiter](../../HLD/designs/rate-limiter.md) for atomic counters, [HLD: News feed](../../HLD/designs/news-feed.md) for timeline caching.
