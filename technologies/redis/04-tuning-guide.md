# Redis — Tuning Guide

**Scope:** The parameters that matter in production, with recommended values, sizing math, monitoring signals, and anti-patterns. Tuning Redis is mostly memory and latency management; the defaults are reasonable for development and wrong for scale.

---

## 1. Sizing the Node

```
Required RAM ≈ dataset_size × encoding_overhead × fragmentation
             + replication_backlog
             + client_output_buffers
             + fork_COW_headroom
```

| Workload | Multiplier | Example |
|---|---:|---|
| Cache, no persistence | 1.3–1.5× | 60 GB data → 80–90 GB node |
| AOF `everysec`, replicas | 1.5–1.8× | 60 GB → 96–108 GB |
| RDB snapshots under write load | 2× | 60 GB → 120 GB |
| Heavy fragmentation | 2–2.5× | Monitor `mem_fragmentation_ratio` |

**`maxmemory` should be 70–80% of the node's RAM**, not 100%. The remaining headroom covers fork COW, replication buffers, allocator metadata, and the OS. Setting `maxmemory` equal to RAM is how you get OOM-killed during a `BGSAVE`.

**Rule:** a single Redis node should hold **10–50 GB** for predictable fork and failover times. Above 100 GB, the fork pause, full resync time, and failover duration become operationally painful. Shard earlier rather than running a 500 GB node.

---

## 2. Core Configuration

```conf
# Memory
maxmemory 48gb
maxmemory-policy allkeys-lfu
maxmemory-samples 10

# Persistence (cache with warm restart)
save 900 1
save 300 10
appendonly yes
appendfsync everysec
no-appendfsync-on-rewrite no
auto-aof-rewrite-percentage 100
auto-aof-rewrite-min-size 4gb

# Networking
tcp-backlog 511
tcp-keepalive 300
timeout 0
io-threads 4
io-threads-do-reads yes

# Lazy freeing (avoid blocking on big deletes)
lazyfree-lazy-eviction yes
lazyfree-lazy-expire yes
lazyfree-lazy-server-del yes
lazyfree-lazy-user-del yes

# Slow log
slowlog-log-slower-than 10000   # 10 ms
slowlog-max-len 256

# Clients
maxclients 10000
```

### Parameter notes

| Parameter | Recommendation | Why |
|---|---|---|
| `maxmemory-policy` | `allkeys-lfu` for cache; `noeviction` for store | LFU handles skewed access better than LRU |
| `maxmemory-samples` | 10 | Better eviction accuracy; small CPU cost |
| `appendfsync` | `everysec` | ~1 s loss window; `always` is 2–10× slower |
| `no-appendfsync-on-rewrite` | `no` | `yes` risks unbounded loss during rewrite on some disks |
| `io-threads` | 4 (if ≥ 8 cores) | Helps socket I/O; command execution stays single-threaded |
| `lazyfree-*` | `yes` | Moves big-object frees off the main thread |
| `timeout` | 0 | Do not let Redis close idle clients unexpectedly; use client keepalive |
| `maxclients` | Based on `ulimit -n` | Each client consumes a file descriptor and buffers |

**Do not enable `io-threads` on a 2–4 core box.** The coordination overhead can reduce throughput. Measure with `redis-benchmark` before and after.

---

## 3. OS-Level Tuning

```bash
# 1. Disable transparent huge pages (reduces fork latency spikes)
echo never > /sys/kernel/mm/transparent_hugepage/enabled

# 2. Allow memory overcommit (fork + COW)
sysctl -w vm.overcommit_memory=1

# 3. Increase backlog for bursty connections
sysctl -w net.core.somaxconn=65535

# 4. File descriptors
ulimit -n 65535

# 5. Disable swap (or set swappiness=1)
sysctl -w vm.swappiness=1
```

**Why disable THP?** Transparent huge pages can make `fork()` and COW page faults much slower, causing latency spikes of hundreds of milliseconds during RDB saves. Most Redis operators disable THP.

**Why `overcommit_memory=1`?** `fork()` needs virtual memory for COW even if physical pages are not copied immediately. With overcommit disabled, `BGSAVE` can fail under memory pressure.

---

## 4. Hot Keys and Big Keys

### Hot keys

A single key receiving a disproportionate share of traffic (a celebrity post, a global config flag, a flash-sale item).

**Detection:**

```bash
redis-cli --hotkeys          # requires LFU policy
redis-cli --intrinsic-latency 100
redis-cli INFO commandstats  # per-command call counts
```

Or sample with `MONITOR` for a few seconds (never in production for long).

**Mitigation:**

1. **Client-side cache** the value for a few seconds.
2. **Key replication:** write `key:0..N` and pick a random suffix on read; update all copies on write.
3. **Local in-process cache** in the application (Caffeine/Guava) with a short TTL.
4. **Read replicas** for read-heavy hot keys (accept staleness).
5. **Split the key** if it is a counter: `counter:{shard}` and sum on read.

### Big keys

A key with millions of elements or hundreds of megabytes.

**Detection:**

```bash
redis-cli --bigkeys
redis-cli MEMORY USAGE key
redis-cli --memkeys
```

**Problems:**

- `DEL`/expiry blocks the event loop while freeing.
- `HGETALL`/`LRANGE 0 -1` returns a huge reply and can exhaust client buffers.
- Replication and AOF rewrite carry the whole object.
- Cluster slot distribution becomes uneven.

**Mitigation:**

- Split into buckets: `hash:{id}:{0..15}`.
- Use `UNLINK` instead of `DEL`.
- Avoid `HGETALL` on large hashes; use `HSCAN` with a count.
- Set a per-key size budget in code review; alert on keys > 10 MB.

---

## 5. Cache Stampede and TTL Design

**Stampede:** a hot key expires, thousands of requests miss simultaneously, and the database is overwhelmed.

**Mitigations:**

| Technique | How | Cost |
|---|---|---|
| TTL jitter | `TTL = base + random(0, 10%)` | None |
| Single-flight | One request rebuilds; others wait or serve stale | Locking complexity |
| Probabilistic early expiration | Recompute before expiry with increasing probability | Slightly more work |
| Stale-while-revalidate | Serve stale for a grace period while refreshing | Bounded staleness |
| Negative caching | Cache misses for a short TTL | Extra key space |
| Request coalescing | Collapse identical misses at the client/proxy | Client complexity |

**TTL guidelines:**

- Session: 15 min–24 h, sliding on access.
- Rate-limit counters: window + small grace.
- Product cache: 1–15 min with jitter.
- Config/feature flags: 30–60 s with pub/sub invalidation.
- Negative cache: 10–60 s (avoid caching transient errors for long).

**Never use `KEYS *` in production.** It is O(n) and blocks the event loop. Use `SCAN` with a cursor and a small `COUNT`.

---

## 6. Pipelining and Connection Management

**Pipelining** amortizes RTT:

```text
Without: 1000 commands × 0.2 ms RTT = 200 ms
With:    1000 commands in one batch  = ~2 ms + execution
```

Use a pipeline for bulk reads/writes, but cap the batch size (e.g., 500–1,000 commands) to bound memory and latency. A 1M-command pipeline can exhaust the client and server output buffers.

**Connection pooling:**

- Size the pool to the application's concurrency, not to the number of threads blindly.
- A pool of 50–100 connections per app instance is usually enough for 10K–50K ops/s with pipelining.
- Set connect and read timeouts; a hung Redis must not hang the app.
- Use a circuit breaker: after N consecutive failures, fail fast for a cooldown period.

**Client-side caching (Redis 6 tracking):** the server sends invalidation messages when keys change. This gives near-local read latency for static hot data, at the cost of tracking state and invalidation traffic. Use it for read-mostly data with a bounded working set.

---

## 7. Cluster Sizing and Resharding

| Decision | Guidance |
|---|---|
| Shards | Start with 3 masters + 3 replicas; add shards when memory or CPU > 70% |
| Slots | 16,384 fixed; distribute evenly; reshard in small batches |
| Replicas | At least 1 per master; 2 for critical data |
| Hash tags | Use `{tenant}:...` for multi-key operations |
| Cross-slot | Avoid; redesign or use client-side fan-out |
| Failover | Majority of masters must agree; keep an odd number of masters |
| Resharding | Move slots during low traffic; monitor `cluster_migration` and latency |

**When to shard:**

- Dataset > 50–100 GB per node.
- Ops/s > 70% of a node's capacity.
- Fork pauses > 200 ms.
- Failover recovery time is too long.

**When not to shard:** if the dataset fits comfortably on one node and availability is the only concern, Sentinel is simpler than Cluster.

---

## 8. Monitoring: The Metrics That Matter

| Metric | Healthy | Alert |
|---|---|---|
| `used_memory` / `maxmemory` | < 75% | > 85% |
| `mem_fragmentation_ratio` | 1.0–1.5 | > 1.8 for sustained periods |
| `evicted_keys` | Expected for cache | Sudden spike (working set grew) |
| `keyspace_hits` / `keyspace_misses` | Hit ratio > 90% | < 80% |
| `connected_clients` | Stable | Approaching `maxclients` |
| `blocked_clients` | Small | Growing (queue backlog) |
| `rejected_connections` | 0 | > 0 (maxclients or backlog) |
| `instantaneous_ops_per_sec` | Stable | Sudden drop (blocked) |
| `master_link_status` (replica) | `up` | `down` |
| `master_repl_offset` delta | < 1 MB | Growing (replica lag) |
| `aof_delayed_fsync` | 0 | > 0 (disk stall) |
| `rdb_last_bgsave_status` | `ok` | `err` |
| `latest_fork_usec` | < 100 ms | > 500 ms |
| `slowlog` entries | Few | Many > 10 ms |

**Latency monitoring:**

```bash
redis-cli --latency -h <host>
redis-cli --latency-history
redis-cli LATENCY DOCTOR
redis-cli SLOWLOG GET 10
```

**Dashboards:** graph p50/p99/p999 command latency, ops/s by command, memory by keyspace, evictions, replication lag, fork time, and error rate. Alert on user-visible symptoms (p99 latency, error rate), not just internal counters.

---

## 9. Anti-Patterns

| Anti-pattern | Why it hurts | Fix |
|---|---|---|
| `KEYS *` in production | O(n), blocks the event loop | `SCAN` with `COUNT` |
| `FLUSHALL` on a live node | Blocks for seconds/minutes | Delete by key pattern in batches, or failover to an empty replica |
| Huge values (> 10 MB) | Latency spikes, buffer exhaustion | Split or move to object storage |
| `HGETALL` on a 1M-field hash | Large reply, slow | `HSCAN` with `COUNT` |
| No TTL on cache keys | Memory grows until eviction/OOM | Set TTL on every cache key |
| `appendfsync always` for a cache | 5–10× throughput loss for no benefit | `everysec` or no persistence |
| `noeviction` on a cache | Writes fail when full | `allkeys-lfu` |
| One giant Redis for all use cases | Noisy neighbor, blast radius | Separate clusters by workload |
| Storing the only copy of data | Failover loses writes | System of record elsewhere |
| `DEL` on a 10M-element key | Blocks the loop | `UNLINK` + lazy free |
| Unbounded Lua loops | Blocks all clients | Keep scripts O(small), use `SCRIPT KILL` carefully |
| Cross-slot `MGET` in Cluster | `CROSSSLOT` error | Hash tags or per-slot fan-out |

---

## 10. Worked Sizing Example

**Requirement:** cache 200M user profiles, 2 KB each, 90% hit ratio, 30K read ops/s peak, 2K write ops/s.

```
Raw data:        200M × 2 KB = 400 GB
Encoding overhead (hash):    ×1.2 = 480 GB
Fragmentation:               ×1.2 = 576 GB
Fork/replication headroom:   ×1.25 = 720 GB

Shards:          12 masters × 60 GB = 720 GB
Replicas:        12 × 1 = 12 replicas; total 24 nodes
Ops/s per master: 30K / 12 = 2.5K reads/s — far below capacity
```

The binding constraint is memory, not throughput. Twelve shards also bound the blast radius of a node failure to ~8% of the cache.

**If the profile is read 10× more than written,** add read replicas rather than more shards; reads scale horizontally, writes do not.

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you size memory?** Raw data × encoding × fragmentation × fork headroom; `maxmemory` at 70–80% of RAM.
2. **Do you know the dangerous commands?** `KEYS`, `FLUSHALL`, `HGETALL`, big `DEL`, long Lua.
3. **Can you diagnose latency?** Fork pauses, AOF fsync stalls, hot keys, big keys, swap, THP.
4. **Do you design TTLs deliberately?** Jitter, negative caching, stampede protection, invalidation.
5. **Can you operate a cluster?** Resharding, hash tags, quorum, failover, cross-slot limits.

**30-second answer:**

> "I size for 1.5–2× the raw data, set `maxmemory` to 75% of RAM, and use `allkeys-lfu` for caches with 10 sampling points. `appendfsync everysec` is the durability/latency compromise; `always` is rarely worth it. I disable THP, enable overcommit, and use lazy free for big objects. The metrics I alert on are memory ratio, fragmentation, evictions, p99 latency, replication lag, fork time, and AOF fsync delays. The anti-patterns are `KEYS`, giant hashes, and treating Redis as the system of record."
