# Redis — Architecture

**Scope:** How Redis is structured internally: the event loop, data structures, memory model, replication, clustering, and persistence. The goal is to reason about latency, memory, and failure — not to memorize command syntax.

---

## 1. The Core Design: One Thread, One Command at a Time

Redis executes commands on a single thread. That sounds like a limitation; it is the source of most of Redis's strengths:

- **No locks on data structures.** Every command sees a consistent view because no other command runs concurrently.
- **Atomicity for free.** `INCR`, `SETNX`, `LPUSH`, and Lua scripts are atomic without explicit transactions.
- **Predictable latency.** No lock contention, no context switches in the hot path.
- **Simple reasoning.** A command either completed or it did not.

The event loop is a classic reactor:

```text
┌─────────────────────────────────────────────────────┐
│                    Main thread                      │
│                                                     │
│  epoll_wait() ──► ready fds ──► read query          │
│       ▲                              │              │
│       │                              ▼              │
│  update epoll                    parse command      │
│       ▲                              │              │
│       │                              ▼              │
│  write reply ◄── execute command ◄── lookup key     │
│                                                     │
│  Timers: serverCron (10 Hz), expiry, rehash, AOF    │
└─────────────────────────────────────────────────────┘
```

**What the single thread does NOT cover:**

| Work | Thread |
|---|---|
| Command execution | Main thread |
| Socket read/write | Main thread by default; I/O threads since Redis 6 |
| RDB fork / AOF rewrite | Child process (`fork`) |
| Background close of slow sockets | Background thread |
| Unlink of large objects | Background thread (lazy free) |
| Cluster gossip | Main thread (small messages) |

**Redis 6+ I/O threads:** `io-threads 4` lets multiple threads read sockets and write replies, but command execution stays single-threaded. This helps at high connection counts and large payloads, not at CPU-bound command execution. The consistency model is unchanged.

**Why not multi-threaded execution?** Shared data structures would need fine-grained locking, and the complexity/latency cost outweighs the benefit for the target workload. Redis scales horizontally (Cluster) rather than vertically per node.

---

## 2. Data Structures and Their Encodings

Redis exposes logical types, but each type has multiple internal encodings chosen by size and cardinality.

### Strings — SDS

Redis strings are **Simple Dynamic Strings (SDS)**, not C strings:

```c
struct sdshdr {
    uint32_t len;      // used length
    uint32_t alloc;    // allocated capacity
    char buf[];        // binary-safe buffer + '\0'
};
```

Properties:

- **O(1) length** (no `strlen` scan).
- **Binary-safe** (embedded nulls allowed).
- **Amortized O(1) append** with preallocation.
- **No buffer overflow** from missing null terminators.

Strings hold counters, JSON blobs, serialized objects, and bitmaps. The 512 MB limit is a protocol limit, not a recommendation.

### Hashes — listpack or dict

| Encoding | When | Lookup |
|---|---|---|
| `listpack` | Small hashes (≤ 128 fields, ≤ 64 B values by default) | O(n) scan, cache-friendly |
| `hashtable` (dict) | Large hashes | O(1) average |

The **dict** is a chained hash table with incremental rehashing:

```text
dictht[0]  ──► buckets ──► entries
dictht[1]  ──► buckets ──► entries   (rehashing in progress)
```

During rehash, Redis moves a few buckets per operation instead of stopping to rehash the whole table. This avoids latency spikes but means memory can temporarily double.

### Sorted Sets — listpack or skiplist + dict

| Encoding | When | `ZADD` | `ZRANGE` | `ZSCORE` |
|---|---|---|---|---|
| `listpack` | ≤ 128 members, ≤ 64 B values | O(n) | O(n) | O(n) |
| `skiplist` + dict | Large sets | O(log n) | O(log n + k) | O(1) |

The skiplist is a probabilistic multi-level linked list:

```text
level 3:  1 ──────────────────────────► 9
level 2:  1 ──────────► 5 ─────────────► 9
level 1:  1 ──► 3 ────► 5 ──► 7 ──────► 9
level 0:  1 ──► 3 ──► 4 ──► 5 ──► 7 ──► 8 ──► 9
```

The dict maps member → score for O(1) `ZSCORE`; the skiplist maintains order for range queries and rank. This dual structure is why sorted sets cost more memory than a plain hash.

### Lists — quicklist

A list is a **quicklist**: a doubly linked list of **listpacks**, each holding many elements.

```text
quicklist
  ┌────────┐   ┌────────┐   ┌────────┐
  │listpack│◄─►│listpack│◄─►│listpack│
  │ a b c  │   │ d e f  │   │ g h i  │
  └────────┘   └────────┘   └────────┘
```

This balances memory efficiency (listpack) with O(1) push/pop at both ends. `LPUSH`/`RPUSH` are O(1); indexing in the middle is O(n).

### Sets — intset, listpack, or dict

| Encoding | When | Memory |
|---|---|---|
| `intset` | All integers, small cardinality | Sorted array, very compact |
| `listpack` | Small non-integer sets | Compact |
| `hashtable` | Large sets | O(1) membership, more memory |

### Streams — rax + listpacks

Streams use a radix tree (`rax`) keyed by stream ID, with listpacks holding entries. They support consumer groups, pending entries (PEL), and blocking reads. This is Redis's durable-ish queue primitive; unlike Pub/Sub, entries persist until trimmed.

### Specialized structures

| Structure | Use | Notes |
|---|---|---|
| HyperLogLog | Approximate distinct count | 12 KB per key, 0.81% standard error |
| Bitmap | Bit-level operations | `SETBIT`, `BITCOUNT`, 2^32 bits max |
| Geospatial | Nearby queries | Geohash in a sorted set |
| Bloom/Cuckoo (Redis Stack) | Membership | Probabilistic, false positives |
| JSON (Redis Stack) | Document access | Path-based updates |

---

## 3. Memory Model

Redis uses **jemalloc** by default. Memory is the dominant cost and the dominant failure mode.

```
Total RSS ≈ dataset + overhead + fragmentation + replication buffers + client buffers
```

| Component | Typical overhead |
|---|---|
| Key metadata (dict entry, SDS header, expiry) | 50–100 B per key |
| Value encoding overhead | 10–50% |
| Allocator fragmentation | 1.1–1.5× |
| Replication backlog | 1 MB default, grows with write rate |
| Client output buffers | Per connection; can explode on slow consumers |
| Fork copy-on-write (RDB/AOF) | Up to 2× during writes |

**Rule of thumb:** provision **1.5× the raw data size** for a cache, **2×** if you run RDB snapshots under write load or have high fragmentation. A 100 GB dataset on a 128 GB node is a recipe for OOM.

**`maxmemory`** caps dataset + overhead. When reached, the eviction policy decides what to remove. If `noeviction`, writes fail with `OOM command not allowed`.

**Big keys** are the silent killer: a hash with 10M fields, a list with 5M elements, or a 500 MB string. They cause:

- Long command execution (blocks the single thread).
- Large fork COW pages.
- Slow replication and failover.
- Uneven cluster slot distribution.

Detect with `redis-cli --bigkeys` or `MEMORY USAGE`. Split big keys into sharded sub-keys (`hash:{id}:{bucket}`).

---

## 4. Replication

```text
Primary
  │  write commands
  ├──────────────► Replica 1 (async)
  └──────────────► Replica 2 (async)
```

**Handshake:**

1. Replica connects, sends `PSYNC <replid> <offset>`.
2. If the offset is in the primary's replication backlog, **partial resync** (only missing bytes).
3. Otherwise **full resync**: primary forks, writes an RDB snapshot, sends it, then streams the backlog.

**Properties:**

- Replication is **asynchronous** by default. The primary acknowledges writes before replicas receive them.
- `WAIT numreplicas timeout` blocks until N replicas acknowledge, bounding the loss window — but it is not a consensus protocol and does not guarantee durability on failover.
- Replicas are read-only by default (`replica-read-only yes`).
- Chained replication (replica of replica) reduces primary fanout cost.
- Replication lag is visible via `INFO replication` (`master_repl_offset` vs `slave_repl_offset`).

**Failover:**

| Mechanism | How | RTO | Split-brain risk |
|---|---|---|---|
| Manual | Promote a replica | Minutes | Operator error |
| Sentinel | Quorum of sentinels elects a promoter | 5–30 s | Possible during partition |
| Cluster | Masters vote; majority required | 10–60 s | Bounded by quorum |

**The durability gap:** a primary can acknowledge a write, then crash before any replica receives it. On failover, that write is lost. This is acceptable for a cache; unacceptable for a ledger. If you need bounded loss, use `WAIT` and accept higher latency, or use a system with synchronous replication (PostgreSQL synchronous_commit, DynamoDB, Spanner).

---

## 5. Cluster

Redis Cluster shards data across masters using **16,384 hash slots**.

```text
slot = CRC16(key) mod 16384
```

```text
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│  Master A   │   │  Master B   │   │  Master C   │
│ slots 0–5460│   │5461–10922   │   │10923–16383  │
└──────┬──────┘   └──────┬──────┘   └──────┬──────┘
       │                 │                 │
  Replica A1        Replica B1        Replica C1
```

**Key properties:**

- **Gossip protocol** over the cluster bus (port + 10000) exchanges node state, slot ownership, and failure reports.
- **MOVED** redirect: the client is told the correct node and updates its slot map.
- **ASK** redirect: during slot migration, the client is temporarily redirected.
- **Hash tags:** `{user:123}:profile` and `{user:123}:sessions` hash to the same slot because only the text inside `{}` is hashed. This enables multi-key operations on related keys.
- **No cross-slot transactions.** `MULTI` cannot span slots; Lua scripts must only touch keys in the same slot.
- **Quorum:** a master is marked failed only when a majority of masters agree. Failover promotes a replica with the most recent offset.
- **Scale limit:** 16,384 slots and a practical recommendation of ≤ 1,000 nodes. Resharding moves slots incrementally; clients follow redirects.

**Client requirements:** a cluster-aware client that maintains a slot map and handles `MOVED`/`ASK`. A non-cluster client talking to a cluster will fail on most keys.

**Sentinel vs Cluster:**

| | Sentinel | Cluster |
|---|---|---|
| Sharding | No (single dataset) | Yes (16K slots) |
| Failover | Sentinel quorum | Master quorum |
| Multi-key ops | Yes (single node) | Only same slot |
| Operational complexity | Lower | Higher |
| Use when | Dataset fits one node; HA only | Dataset > one node; horizontal scale |

---

## 6. Persistence

Redis offers two mechanisms, usually used together.

### RDB (snapshot)

- Point-in-time binary snapshot of the dataset.
- `BGSAVE` forks a child; the child writes the RDB while the parent serves traffic.
- **Copy-on-write:** pages modified during the fork are duplicated, so memory can grow up to 2× under write load.
- Compact, fast to load, ideal for backups and full resync.
- **Loss window:** everything since the last snapshot (minutes to hours, depending on config).

### AOF (append-only file)

- Every write command is appended to a log.
- **fsync policy:**
  - `always`: fsync every write. Durability ~1 write, latency penalty (often 2–10×).
  - `everysec`: fsync once per second. Loss window ~1 s; the default recommendation.
  - `no`: let the OS flush. Fastest, loss window unbounded (up to 30 s or more).
- **AOF rewrite:** compacts the log by rewriting the current dataset as the minimal command set. Triggered by size growth; forks a child.
- **Hybrid persistence (Redis 4+):** the AOF starts with an RDB preamble, then appends commands. Faster load, smaller file.

### Recommended configurations

| Use case | Persistence |
|---|---|
| Pure cache, data reconstructible | None (or RDB for warm restart) |
| Session store, tolerable loss | AOF `everysec` + RDB |
| Queue / near-durable | AOF `everysec`, replicas, monitor lag |
| "We need no loss" | Do not use Redis as the system of record |

**Fork pause:** `fork()` itself is O(number of pages), not O(dataset size), but page-table copy can take tens of milliseconds per GB. On a 100 GB instance, expect a 50–200 ms pause. Use `THP` (transparent huge pages) carefully — it can increase pause times; disable THP on Redis hosts in most configurations.

---

## 7. Architecture Diagram

```mermaid
graph TD
    C1[Client 1] --> P[Primary<br/>single-threaded event loop]
    C2[Client 2] --> P
    P -->|async replication| R1[Replica 1]
    P -->|async replication| R2[Replica 2]
    P -->|fork + COW| BG[BGSAVE child]
    BG --> RDB[(RDB snapshot)]
    P -->|append| AOF[(AOF)]
    AOF -->|rewrite| AR[AOF rewrite child]
    S1[Sentinel 1] -.->|monitor| P
    S2[Sentinel 2] -.->|monitor| P
    S3[Sentinel 3] -.->|monitor| P
```

---

## 8. FAANG Interview Callout

**What the interviewer is testing:**

1. **Do you know why single-threaded execution is fast?** No locks, cache-friendly, no context switches. Then: what blocks it? Big keys, `KEYS *`, Lua loops, `SAVE`, fork pauses.
2. **Can you reason about durability?** Async replication + RDB means a failover can lose writes. State the RPO and why it is acceptable.
3. **Do you understand cluster limits?** 16K slots, cross-slot operations, hash tags, quorum failover.
4. **Can you size memory?** Raw data × overhead × fragmentation; fork COW; replication buffers.
5. **Do you know the difference between cache and system of record?** This is the judgment question. Redis is usually a cache; saying otherwise without a durability design is a red flag.

**30-second answer:**

> "Redis executes commands on one thread, so every single-key operation is atomic and sub-millisecond. It scales by sharding across 16,384 hash slots, not by adding threads. Persistence is RDB plus AOF, but replication is asynchronous, so failover can lose a second of writes — I only put reconstructible data in it. The production risks are big keys blocking the loop, fork pauses during snapshots, hot slots, and memory fragmentation."
