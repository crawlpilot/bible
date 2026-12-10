# System Design Interview — An Insider's Guide, Volume 1

> **One-line tension.** Forty-five minutes, an ambiguous prompt, and no numbers yet. The design is decided by the estimate you have not done.

**Book card:** Alex Xu · 2nd edition · System design interviews · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** The HLD loop at Google, Meta, Amazon, and Stripe; the baseline fluency check before any principal-level design round.
**Skip if:** You need storage-engine or consensus depth; read [DDIA](designing-data-intensive-applications-kleppmann.md), then return for the design drills.
**Prerequisites:** [DDIA](designing-data-intensive-applications-kleppmann.md) · [Rate limiter design](../../HLD/designs/rate-limiter.md) · [URL shortener design](../../HLD/designs/url-shortener.md)

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The four clusters
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the method, the 15 designs, and the number that decides each one |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Pick the right building block for a prompt and name its failure mode |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend the estimate, the quorum, the fan-out, and the failure policy |

## The 60-Second Version

### The Problem the Book Answers

An interview gives you 45 minutes and an ambiguous prompt. The failure is not ignorance of Redis; it is drawing boxes before you know the read/write ratio, payload size, and latency budget.

### The Central Claim

Fifteen canonical problems share one method: clarify scope, estimate capacity, pick the data model, draw the happy path, then spend the rest on two deep dives and failure modes.

### The Mechanism in Three Moves

1. **Size it.** DAU → QPS (÷86,400) → peak (×2) → storage per day → five-year storage. The numbers select the architecture.
2. **Choose the building block.** Cache-aside for read-heavy redirects, consistent hashing for elastic membership, Snowflake IDs for sortable keys, quorum for tunable consistency.
3. **Name what breaks.** Cache stampede, celebrity fan-out, clock drift, replication lag, each with a mitigation and a residual risk.

### The Strongest Counterargument

The designs are deliberately simplified: one region, no compliance, generous latency. Principal-level interviewers reward the candidate who names the simplification and prices the alternative.

### One Sentence

Estimate first, match the building block to the read/write shape, and spend the last ten minutes on what fails first.

> [!IMPORTANT]
> The method transfers; the 15 designs are worked examples. Requirements → numbers → data model → happy path → deep dives → failure modes.

### The Five Numbers That Matter

| Anchor | Value | Why it matters |
|---|---:|---|
| Designs | 15 | Three method chapters, four building blocks, eight product designs: the full coverage map of a loop. |
| Scaling stages | 11 | The default evolution from one box to multi-DC; each stage names the bottleneck it removes. |
| Seconds per day | 86,400 | Every QPS figure divides by it: 1M requests/day ≈ 11.6 req/s, so 100M/day ≈ 1,157/s. |
| Short-code space | 62⁷ ≈ 3.5 trillion | Seven base62 characters cover 100M new links/day for about 35,000 days. |
| Snowflake sequence | 4,096 IDs/ms per machine | The 12-bit sequence caps one machine, so 10,000 IDs/ms needs at least three machines. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Ambiguous prompt] -->|clarified by| B[Requirements and scope]
    B -->|sized by| C[Capacity estimation]
    C -->|selects| D[Data model and building block]
    D -->|drawn as| E[High-level design]
    E -->|stress-tested by| F[Two or three deep dives]
    F -->|closed by| G[Failure modes and trade-offs]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B,C write
    class D storage
    class E,F read
    class G risk
```

Blue is the prompt you receive, green is what you produce first, orange is the choice that constrains everything later, purple is the design work, red is the part that earns the senior signal. The arrow back from failure to estimation is the step most candidates skip: a design that cannot survive its own failure mode is not finished.

### Follow One 45-Minute Prompt

| Minute | Step | Output |
|---:|---|---|
| 0:00 | Requirements | Functional scope, non-functional targets, explicit out-of-scope |
| 0:04 | Estimation | QPS, peak QPS, storage per day, five-year storage, bandwidth |
| 0:09 | Storage and data model | Entity sketch, database type, partition key |
| 0:14 | High-level design | Component diagram and the happy path, narrated |
| 0:24 | Deep dives | Two or three hard problems, 10–15 minutes |
| 0:38 | Evaluate | Bottlenecks, failure modes, monitoring |
| 0:43 | Distinctive | One non-obvious insight the interviewer did not ask for |

The RESHADED budget in Chapter 3 allocates 3–5 minutes each to requirements, estimation, storage, APIs, and evaluation, 8–10 to the high-level design, 10–15 to deep dives, and 1–2 to the distinctive insight.

## The 10-Minute Tour

Four clusters, then a reference index that keeps every design, number, and failure mode from the book.

| Chapter | Design | Core mechanism | Number that decides |
|---:|---|---|---|
| 1 | Scale from zero | 11-stage ladder | Each stage removes one bottleneck |
| 2 | Estimation | DAU → QPS → storage | 86,400 s/day |
| 3 | Interview framework | RESHADED, 8 steps | 45 minutes, 10–15 for deep dives |
| 4 | Rate limiter | Token bucket + sliding window counter | < 1 ms overhead, 0.1% error |
| 5 | Consistent hashing | Ring plus virtual nodes | K/N keys remap |
| 6 | Key-value store | Quorum, vector clocks, hinted handoff | N=3, W+R>N |
| 7 | Unique ID | Snowflake bit layout | 4,096 IDs/ms per machine |
| 8 | URL shortener | Base62 of a unique ID | 100:1 reads, 230,000/s peak |
| 9 | Web crawler | Two-tier URL frontier | 400 pages/s, 1 request/domain/10 s |
| 10 | Notification | Kafka per channel, dedup by ID | 5,556 push/s in a 30-minute blast |
| 11 | News feed | Hybrid fan-out | 10,000-follower threshold |
| 12 | Chat | WebSocket gateways, Cassandra | 100,000 messages/s peak, < 100 ms |
| 13 | Autocomplete | Trie with precomputed top-K | < 100 ms, 12,000 req/s |
| 14 | YouTube | Transcode, HLS, CDN | 500 hours uploaded per minute |
| 15 | Google Drive | 4 MB content-addressed chunks | 500 PB, 11 nines durability |

### Cluster 1 — The Method (Chapters 1–3)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Scaling ladder | 11 stages from one box to sharded, multi-DC, monitored | Sizing a greenfield design | Sharding before the cache and the read replica |
| Capacity estimation | Six steps: clarify scale, QPS, peak, storage/day, five-year, bandwidth | Every prompt, first five minutes | Forgetting the 3× replication factor and ~30% metadata |
| RESHADED | Eight steps with explicit minute budgets | Structuring the whole answer | Spending 15 minutes on requirements, leaving no deep dive |
| Cache strategies | Cache-aside, write-through, write-behind | Read-heavy traffic with a staleness budget | Caching data that changes faster than the TTL |

### Cluster 2 — Building Blocks (Chapters 4–7)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Rate limiting | Token bucket at ingress, sliding window counter for billing-accurate limits | Protecting a shared backend | One synchronous Redis check per request with no timeout |
| Consistent hashing | Ring plus 100–200 virtual nodes per server | Cache or storage membership changes | Modulo hashing on a cluster that grows |
| Quorum key-value store | N replicas, W writes, R reads, vector clocks, read repair | Tunable consistency across nodes | Treating W+R>N as conflict-free: concurrent writes still need resolution |
| Snowflake IDs | 1 sign + 41 ms + 5 datacenter + 5 machine + 12 sequence | Sortable 64-bit keys without coordination | Ignoring clock rollback and machine-ID provisioning |

### Cluster 3 — Read-Heavy Systems (Chapters 8–11)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| URL shortener | Base62-encode a Snowflake ID; cache-aside read path | 100:1 read/write redirect traffic | 301 everywhere when click analytics matter |
| Web crawler | Priority front queue plus per-domain politeness queues | Billions of pages per month | A FIFO queue that ignores crawl delay |
| Notification platform | Per-channel Kafka topics, dedup key, separate priority topic | Multi-channel fan-out with transactional latency | Fan-out to a provider without a retry or rate-limit plan |
| News feed | Push below 10,000 followers, pull above, merge at read | Home timelines with celebrity accounts | Fan-out on write for a 50M-follower account |

### Cluster 4 — Real-Time and Media (Chapters 12–15)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Chat | WebSocket gateways, Kafka, Cassandra per channel, Redis presence | 1-on-1 and group messaging | HTTP polling for delivery latency |
| Autocomplete | Trie nodes store precomputed top-K; shard by first two characters | Prefix suggestions under 100 ms | One full trie per node at trillions of queries |
| Video platform | Chunked upload, queue, parallel transcode, HLS, CDN tiers | Adaptive streaming at scale | Serving segments from origin |
| File sync | 4 MB chunks keyed by SHA-256, long-poll delta sync | Multi-device storage and sharing | Re-uploading the whole file on every edit |

The eight product designs are different costumes on four mechanisms: cache-aside reads, partitioned writes, async decoupling, and precomputation. Name the mechanism before the product.

<details>
<summary>Reference index — all 15 designs, with the numbers, tables, and failure modes</summary>

#### 1 — Scale from zero to millions of users (Chapter 1)

| Stage | Architecture | Bottleneck resolved |
|---:|---|---|
| 1 | Single server: web, database, everything on one box | None; this is day 0 |
| 2 | Separate database server | App and database stop competing for CPU and memory |
| 3 | Load balancer plus multiple stateless app servers | Single point of failure in the app tier |
| 4 | Primary for writes, replicas for reads, failover on primary loss | Read throughput; primary single point of failure |
| 5 | Cache layer (Redis or Memcached) between app and database, cache-aside | Read hotspots and repeated queries |
| 6 | CDN for static assets (JS, CSS, images) | Latency for geographically distributed users |
| 7 | Stateless web tier; sessions in a shared cache | Sticky sessions; enables horizontal scaling |
| 8 | Multiple data centers, active-active or active-passive, geo-DNS | Regional outage and distance latency |
| 9 | Message queue: producers publish, consumers process | Tight coupling; slow consumers blocking fast producers |
| 10 | Database scaling: vertical, then horizontal sharding, denormalization | Write ceiling of a single database instance |
| 11 | Monitoring and automation: CI/CD, metrics, alerting, tracing | Operational blindness at scale |

**Cache invalidation.** Cache-aside (lazy loading) checks the cache, fetches on a miss, populates; simplest, with a stampede risk on cold start. Write-through writes cache and database together; consistent but wastes cache on write-heavy workloads. Write-behind flushes asynchronously; low write latency, with data loss if the cache dies before the flush.

**Replication failure modes.** Primary fails: promote a replica and reconfigure the write endpoint. Replica fails: read traffic shifts to other replicas or the primary temporarily. Replication lag: replica reads return stale data, producing read-your-writes inconsistency.

**Stateless versus stateful.** Stateless keeps session data in Redis, so any server handles any request and horizontal scaling is trivial. Stateful uses sticky sessions, so a server crash loses the session; it is an anti-pattern for horizontal scaling.

**PE extensions.** Cross-shard transactions need 2PC or a saga; avoid them by designing shard keys so related data co-locates. A cache adds complexity, a potential single point of failure, and inconsistency windows; do not cache data that changes faster than the TTL. Profile before adding a CDN: the database is often the real bottleneck, not static asset delivery.

#### 2 — Back-of-the-envelope estimation (Chapter 2)

| Unit | Value | Example |
|---|---|---|
| 1 KB | 10³ bytes | A tweet |
| 1 MB | 10⁶ bytes | A photo thumbnail |
| 1 GB | 10⁹ bytes | A 720p video minute |
| 1 TB | 10¹² bytes | 1,000 users × 1 GB each |
| 1 PB | 10¹⁵ bytes | All Facebook photos in 2010 |

| Operation | Latency |
|---|---|
| L1 cache reference | 0.5 ns |
| L2 cache reference | 7 ns |
| Main memory reference | 100 ns |
| SSD random read | 150 µs |
| Network round-trip, same data center | 500 µs |
| HDD seek | 10 ms |
| Network round-trip, cross-continent | 150 ms |

Memory is about 20,000× faster than disk, so hot data belongs in memory. SSD is about 200× faster than HDD, so latency-sensitive storage uses SSD. A cross-datacenter round trip is about 300× slower than an in-datacenter one, so locality is a design constraint.

**Template.** Clarify DAU, request mix, payload sizes, and retention. Derive `QPS = DAU × requests_per_user / 86,400`. Peak `QPS = QPS × 2` as a rule of thumb. Storage per day is `QPS × payload_size × 86,400`, five-year storage is `daily × 365 × 5`, and bandwidth is `peak_QPS × payload_size`.

```text
Worked example — Twitter-scale feed
DAU: 300M users; 0.5 tweets per user per day
Write QPS: 300M × 0.5 / 86,400 ≈ 1,700/s; peak ≈ 3,400/s
Reads: 20 timeline refreshes per user per day
Read QPS: 300M × 20 / 86,400 ≈ 70,000/s; peak ≈ 140,000/s
Read:write ratio ≈ 40:1
Tweet: 280 chars ≈ 280 bytes + metadata ≈ 1 KB
Daily write storage: 1,700 × 1 KB × 86,400 ≈ 150 GB/day
Five-year storage: 150 GB × 365 × 5 ≈ 270 TB (tweets only)
Media: 20% of tweets with one 1 MB image
1,700 × 0.2 × 1 MB × 86,400 ≈ 30 TB/day → 55 PB over five years
```

**Pitfalls.** Forgetting the replication factor (3× for most systems). Ignoring metadata overhead: indexes, timestamps, and user IDs add about 30%. Not separating read QPS from write QPS when systems are read-heavy at 10:1 to 100:1. Using 100,000 seconds/day instead of 86,400, which is an acceptable approximation for estimation.

#### 3 — A framework for system design interviews (Chapter 3)

| Step | What to do | Time in a 45-minute loop |
|---|---|---:|
| R — Requirements | Functional and non-functional; state what is out of scope | 3–5 min |
| E — Estimation | QPS, storage, bandwidth; size each tier | 3–5 min |
| S — Storage and data model | Entities, database type, schema sketch | 3–5 min |
| H — High-level design | Component diagram, data flow, happy path | 8–10 min |
| A — APIs | REST or gRPC contracts for core operations | 3–5 min |
| D — Deep dives | Two or three hard problems | 10–15 min |
| E — Evaluate | Bottlenecks, failure modes, monitoring | 3–5 min |
| D — Distinctive | One non-obvious insight that shows principal-level thinking | 1–2 min |

**What interviewers score.** Problem clarification: three to five good questions, not endless clarification. Communication: explain before drawing. Technical depth: storage engine, consensus, or protocol detail on request. Trade-off reasoning: both sides of every decision. Execution: finishes with time to spare. Scope judgment: knows what to include and defer.

**Anti-patterns.** Jumping to solutions before requirements. Over-specifying early, such as debating PostgreSQL versus MySQL before the data model exists. Ignoring non-functional requirements. Skipping estimation, which leaves decisions undefendable. Single-mode thinking that describes only the happy path.

#### 4 — Rate limiter (Chapter 4)

Requirements: limits per user, IP, endpoint, and global service; HTTP 429 with `Retry-After`; rules configurable without deployment; hard reject, soft throttle, and gradual degradation. Non-functional: under 1 ms added latency, at most 0.1% error, fail open or fail closed by policy, consistent decisions across gateway nodes. Out of scope: IP allowlisting, L3/L4 DDoS protection, per-endpoint billing.

```text
100M DAU × 10 API calls/day → 12,000 req/s average; peak ≈ 25,000 req/s
Each check: read counter + conditional increment in Redis; ~0.5 ms round trip
Overhead per request: < 1 ms
```

| Algorithm | Mechanism | Pro | Con | Best for |
|---|---|---|---|---|
| Token bucket | N tokens, refilled at R/s, one token per request | Smooth bursts up to bucket size; two variables per user | Clock drift in a distributed set; boundary burst | General ingress; Stripe and AWS use it |
| Leaky bucket | Fixed-size queue drained at a fixed rate | Smooths spikes; predictable output | Head-of-line blocking; punishes legitimate bursts | Outgoing request shaping |
| Fixed window counter | Count per time window | Simple and memory-efficient | 2× limit across a window boundary | Simple cases with tolerant SLAs |
| Sliding window log | Timestamp of every request | Exact, no boundary problem | O(max_requests) memory per user | High accuracy at low volume |
| Sliding window counter | Fixed window plus weighted overlap from the previous window | Near-exact at O(1) memory | ~0.003% approximation error | Production default; Cloudflare uses it |

The book recommends token bucket for ingress throttling and sliding window counter for billing-accurate enforcement. The gateway reads rules from a local cache refreshed every 60 seconds, increments atomically with a Lua script (`INCR` plus `EXPIRE`), returns 429 with `Retry-After` when over the limit, and forwards otherwise.

```text
Client → API Gateway (rate limiter middleware) → Backend services
                    ↓
             Redis Cluster (counters)
                    ↓
             Rules Service (rules cache, configurable TTL)
```

**The consistency problem.** Two gateway nodes both read 99/100 and both allow, so the counter reaches 101/100. Options: a Lua script makes check-and-increment atomic, with Redis as a single-node risk; a Redis cluster with consistent hashing on `user_id` sends all of a user's counters to one node, so a shard failure is a partial outage; Lua plus `SET NX` handles window initialization; sticky routing at the load balancer removes the Redis need but breaks when the gateway tier scales. The book's choice is the Redis cluster with consistent hashing on `user_id` plus a Lua script.

**Failure modes.** Redis shard down: the limiter is blind for that partition, so fail open or closed by policy with a circuit breaker. Rules service unreachable: serve cached rules and alert beyond 5 minutes of staleness. Network partition to Redis: timeout under 2 ms and fail open on timeout. Clock drift: use Redis server time, not client time.

**PE extensions.** Multi-tier limits at gateway, service, and resource levels. Always return `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset`. Adaptive limits that tighten when backend latency rises. Exempt internal service-to-service calls with a separate elevated quota.

<details>
<summary>Sliding window counter Lua script</summary>

```lua
local key = KEYS[1]
local window = tonumber(ARGV[1])
local limit = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local prev_window_key = KEYS[2]

local curr = tonumber(redis.call('GET', key) or 0)
local prev = tonumber(redis.call('GET', prev_window_key) or 0)
local elapsed_ratio = (now % window) / window
local weighted = prev * (1 - elapsed_ratio) + curr

if weighted >= limit then
  return 0
end
redis.call('INCR', key)
redis.call('EXPIRE', key, window * 2)
return 1
```

</details>

#### 5 — Consistent hashing (Chapter 5)

The goal: when nodes are added or removed, only K/N keys move, where K is the key count and N the node count. Naive modulo hashing remaps everything. The cache example matters: adding a node with modulo remaps about 50% of cache keys, which sends a thundering herd to the database. Partitioned databases (Cassandra, DynamoDB, Redis Cluster) and load balancers have the same problem.

The ring: hash space `[0, 2³²)` as a circle; hash each server by IP or name onto it; hash a key and walk clockwise to the first server. Removing a node moves only its keys to the next clockwise server; adding one takes over only the arc between it and its predecessor.

Virtual nodes fix two problems: adjacent hash positions concentrate load, and heterogeneous hardware should carry different load. Each physical server maps to V virtual nodes (typically 100–200) spread pseudo-randomly. Benefits: each server owns about 1/N of keys, a stronger server can take 2V, and a failed node's load spreads across all survivors rather than one neighbor. Cost: routing table O(N × V); 1,000 nodes × 200 vnodes = 200,000 entries, which is negligible.

| System | Use |
|---|---|
| Cassandra | Partition tokens; default 256 vnodes |
| DynamoDB | Consistent hashing with preference lists; coordinator selection |
| Akamai CDN | Origin server selection |
| Redis Cluster | 16,384 hash slots across nodes |
| Chord DHT | Foundational peer-to-peer routing |

**PE extensions.** Cassandra replicates each key to the next R clockwise nodes: the preference list. Bounded loads skip a server at capacity (Google, 2017). Jump consistent hashing gives O(ln N) time with no ring memory and is used, as the book reports, in Google Guice when N changes infrequently.

<details>
<summary>Ring implementation sketch (Python)</summary>

```python
import hashlib
import bisect

class ConsistentHashRing:
    def __init__(self, virtual_nodes=150):
        self.ring = {}
        self.sorted_keys = []
        self.virtual_nodes = virtual_nodes

    def add_server(self, server):
        for i in range(self.virtual_nodes):
            key = self._hash(f"{server}#{i}")
            self.ring[key] = server
            bisect.insort(self.sorted_keys, key)

    def remove_server(self, server):
        for i in range(self.virtual_nodes):
            key = self._hash(f"{server}#{i}")
            self.ring.pop(key)
            self.sorted_keys.remove(key)

    def get_server(self, key):
        h = self._hash(key)
        idx = bisect.bisect(self.sorted_keys, h) % len(self.sorted_keys)
        return self.ring[self.sorted_keys[idx]]

    def _hash(self, key):
        return int(hashlib.md5(key.encode()).hexdigest(), 16)
```

</details>

#### 6 — Key-value store (Chapter 6)

Requirements: `put(key, value)` and `get(key)`; opaque keys and values up to 10 KB; tunable quorum of one, quorum, or all. Non-functional: 99.99% availability, p99 under 10 ms for reads and writes, eventual consistency with strong as an option, 10 TB per cluster.

| Component | Responsibility |
|---|---|
| Consistent hash ring | Route requests; absorb membership changes |
| Replication | Each key on N nodes, typically 3 |
| Coordinator | Any node can coordinate; no single leader |
| Quorum | W + R > N guarantees an overlap with the latest version |
| Vector clocks | Causality tracking and concurrent-write detection |
| Gossip | Membership and heartbeat propagation without a central coordinator |
| Merkle trees | Background anti-entropy to find and repair divergence |
| Hinted handoff | A neighbor holds a write for a down node and hands it off on recovery |
| Read repair | The coordinator writes the winning version back to stale replicas |

**Write path.** Client sends to any coordinator; the coordinator hashes the key to the preference list; writes to W nodes in parallel; each node appends to a write-ahead log, writes the memtable, and ACKs; at W ACKs the coordinator responds; memtables flush to SSTables and compaction merges them in the background.

**Read path.** The coordinator queries R nodes in parallel; each returns a value plus a vector clock. Identical values return immediately. Concurrent versions return all conflicting values, and the client resolves (Dynamo's shopping-cart merge) or the system applies last-write-wins. Read repair writes the winner back to stale nodes.

| Configuration (N=3) | W | R | Guarantee |
|---|---:|---:|---|
| Strong consistency | 2 | 2 | W+R > N; read sees the latest acknowledged write |
| Eventual consistency | 1 | 1 | Fastest; may read stale data |
| Write-optimized | 1 | 3 | Fast writes, slow reads |
| Read-optimized | 3 | 1 | Fast reads, slow writes; write blocks until all replicas ACK |

A vector clock such as `{nodeA: 2, nodeB: 1}` means the value was written after two events at A and one at B. Version A dominates B when every counter in A is at least B's; if neither dominates, the versions are concurrent and need resolution. Options: last-write-wins with a wall clock or Lamport timestamp, which is simple and loses data; client-side merge, as Dynamo does for carts; or a CRDT that merges automatically (counters, sets, maps).

**Failure modes.** Node crash: gossip heartbeat timeout, then hinted handoff and replica reads. Partition: without quorum, use a sloppy quorum, writing to any W available nodes and repairing on recovery. Disk failure: checksums on SSTable reads, replication, and Merkle-tree anti-entropy. All replicas for a key down: hinted handoff to non-preference nodes as a last resort.

**PE extensions.** Sloppy quorum preserves availability at the cost of preference-list membership. Merkle trees reduce anti-entropy bandwidth by comparing subtree hashes. Bloom filters skip SSTable reads for missing keys. Tombstones make deletes writes so the deletion propagates before garbage collection.

#### 7 — Unique ID generator (Chapter 7)

Requirements: globally unique across nodes and time; sortable by time; 64 bits to fit `BIGINT`; 10,000 IDs/ms; no coordination between nodes.

| Approach | Unique | Sortable | Coordination | Pro | Con |
|---|---|---|---|---|---|
| UUID v4 | Yes, 128-bit | No | None | Trivial | Not sortable; index fragmentation |
| DB auto-increment | Yes | Yes | Central database | Simple | Single point of failure; write bottleneck |
| Multi-server auto-increment | Yes with step config | Approximate | Minimal | No single point of failure | Gaps; hard to add servers |
| Redis INCR | Yes | Yes | Redis node | Fast and simple | Redis single point of failure |
| Snowflake (book's pick) | Yes | Yes | None, clock-based | 64-bit, time-sortable, no coordination | Clock drift; machine-ID provisioning |
| ULIDs | Yes | Yes | None | 128-bit, base32, sortable | Not 64-bit |

Snowflake layout: 1 sign bit always 0; 41 bits of milliseconds since a custom epoch, about 69 years before overflow; 5 bits of datacenter (32); 5 bits of machine (32 per datacenter); 12 bits of sequence (4,096 per millisecond per machine). One machine therefore reaches 4,096 IDs/ms, or 4.096M/s. At 32 datacenters × 32 machines = 1,024 machines, the cluster ceiling is 4 billion IDs/s.

**Clock drift.** If the clock moves backward, the same millisecond and sequence can repeat, producing duplicates. Mitigations: refuse to generate until the clock catches up, alerting beyond 1 ms of wait; run `ntpd` in slew-only mode so it never steps backward; store the last-used timestamp and reject backward values; or use a hybrid logical clock that tracks the maximum of physical and logical time.

**Machine ID provisioning.** ZooKeeper assigns IDs at startup under `/workers/machine_id`; a database row per machine marks active or inactive; container environments inject the ID as an environment variable.

**PE extensions.** Rebalance the bit layout: more sequence bits for a hot machine, more timestamp bits for a longer epoch, fewer machine bits for a small fleet. Sonyflake uses 39-bit time at 10 ms granularity, 8-bit sequence, and 16-bit machine ID for smaller clusters with longer windows. KSUID is 160-bit sortable: 32-bit seconds plus a 128-bit random payload, rendered in base62.

#### 8 — URL shortener (Chapter 8)

Requirements: `POST /shorten` returns a short URL; `GET /{code}` redirects with 301 or 302; optional custom codes; optional expiry. Numbers: 100:1 read/write; 100M URLs/day is 1,157 writes/s, peak about 2,500/s; 10B redirects/day is 115,000 reads/s, peak about 230,000/s; 99.99% availability; seven characters from `[a-zA-Z0-9]` give 62⁷ ≈ 3.5 trillion codes; 500 bytes per URL gives about 90 TB over five years.

```text
POST /api/v1/urls
Body: { "long_url": "https://...", "custom_code": "optional", "expiry": "2025-12-31" }
Response: { "short_code": "abc1234", "short_url": "https://short.ly/abc1234" }

GET /{short_code}
Response: 301 (permanent) or 302 (temporary) redirect to long_url
```

**301 versus 302.** A 301 lets the browser cache the redirect, so repeat visits never reach the server: less load, no repeat-click analytics. A 302 sends every visit to the server: accurate counting, more load. The principal choice is 302 for analytics-sensitive links and 301 for throughput-optimized ones, with `Cache-Control: max-age=86400` on a 302 as a middle ground.

**Code generation.** MD5 the long URL and take seven characters: collisions are possible and handling them is complex, and the same URL from two users collapses to one code, which breaks per-user customization. The book's approach generates a 64-bit Snowflake ID, base62-encodes it to seven characters, and stores `(short_code, long_url, created_at, expires_at, user_id)`. Base62 is URL-safe without escaping.

```sql
CREATE TABLE url_mappings (
    short_code    VARCHAR(10) PRIMARY KEY,
    long_url      TEXT NOT NULL,
    user_id       BIGINT,
    created_at    TIMESTAMP DEFAULT NOW(),
    expires_at    TIMESTAMP,
    click_count   BIGINT DEFAULT 0
);
CREATE INDEX idx_long_url ON url_mappings(MD5(long_url));
```

```text
Write: Client → LB → Shortener → ID generator (Snowflake) → primary DB
                              → cache invalidation if a custom code changed
Read:  Client → LB → Shortener → Redis (short_code → long_url) → 302
                          ↓ miss
                     read replica → populate cache → redirect
```

Caching is cache-aside with a 24-hour TTL and LRU eviction; about 80% of traffic hits 20% of links.

**Failure modes.** ID generator down: no new links, so run multiple Snowflake instances and queue writes. Primary down: no uncached reads and no writes, so serve reads from replicas and fail over within 30 seconds. Cache down: every redirect hits the database, so size replicas for it and auto-reconnect. Expiry not cleaned: stale links keep redirecting, so run a TTL cleanup job and check expiry on read.

**PE extensions.** Click events to Kafka, Flink aggregation, ClickHouse, and a dashboard. A Bloom filter on the long URL avoids a database lookup on the write path. Validate URLs with an HTTP HEAD check and block phishing through a reputation API. Regional routing lets one code resolve differently by geography for campaigns.

#### 9 — Web crawler (Chapter 9)

Requirements: one billion pages per month; store raw HTML and extracted URLs; respect `robots.txt` and crawl delays; do not re-crawl a URL within a cycle; handle redirects, retry 5xx, skip 404. Numbers: 1B pages/month ÷ 2.6M seconds ≈ 400 pages/s; 500 KB per page gives about 520 TB/month; 400 DNS lookups/s; at most one request per domain every 10 seconds.

| Component | Responsibility |
|---|---|
| Seed set | Authoritative starting URLs |
| URL frontier | Priority queue with politeness delays, persisted |
| DNS resolver | Cached lookups so upstream DNS is not hit at crawl rate |
| HTML downloader | Fetch with timeouts, redirects, auth |
| Content parser | Extract links, normalize URLs |
| URL deduplicator | Bloom filter plus persistent hash set |
| Content deduplicator | SimHash for near-duplicate pages |
| Link extractor | Canonicalize, resolve relative to absolute, filter non-HTML |
| Content store | S3 or GCS for HTML; DynamoDB or Cassandra for URL metadata |

**Two-tier frontier.** The front queue selects by importance: PageRank estimate, incoming link count, freshness signal, update frequency. The back queue keeps one queue per domain and enforces the crawl delay; workers always pick a domain that is ready. At scale, a Kafka topic per priority level with `hash(hostname) % partitions` keeps one worker per domain.

**Deduplication.** A Bloom filter catches most repeats, accepting false positives that skip about 0.1% of new URLs; a persistent hash set in Cassandra or Redis rechecks them. Normalize by lowercasing scheme and host, dropping the default port, sorting query parameters, and removing fragments. SimHash hashes each word and XORs into a 64-bit fingerprint; Hamming distance below a threshold means near-duplicate, stored in an LSH index.

**Dynamic content.** JavaScript-rendered pages need headless Chromium, reserved for high-priority domains because it costs about 10× more CPU per page. Shadow DOM and SPAs may not render; fall back to pre-rendered meta tags.

**Failure modes.** Worker crash loses in-flight URLs, so the frontier is a persistent queue with at-least-once delivery. A crawler trap of infinite URLs fills the frontier, so cap URL depth and detect incrementing parameters. A spider trap of session IDs crawls one page millions of times, so normalize and cap unique URLs per domain. A `robots.txt` fetch failure means unknown restrictions, so fail safe with conservative defaults until it resolves.

**PE extensions.** ZooKeeper assigns URL ranges to workers. Incremental crawling uses `Last-Modified` and `ETag` with conditional GET. Adaptive crawl rate backs off when origin latency rises. Freshness-aware re-crawling gives news sites shorter intervals than static pages.

#### 10 — Notification system (Chapter 10)

Requirements: push (APNs, FCM), email (SendGrid, SES), and SMS (Twilio); marketing, transactional, alert, and social types; per-channel and per-type opt-out; retry and deduplication. Numbers: 10M push, 1M SMS, 5M email per day; transactional under 1 second end to end; marketing batch under 30 minutes; at-least-once with idempotency; per-notification delivery tracking.

```text
16M notifications/day ÷ 86,400 ≈ 185/s average
Marketing blast: 10M push in 30 min ≈ 5,556/s
Email: 5M/day ÷ 86,400 ≈ 58/s
Provider limits: APNs ~20,000/s per HTTP/2 connection
                 FCM ~500/s per project (adjustable with Firebase)
                 SendGrid 500–10,000/s by plan
```

```text
Producers (order, social, fraud) → Notification API → preference DB (opt-out)
                                  → Kafka: push_topic, email_topic, sms_topic
                                  → push worker | email worker | SMS worker
                                  → APNs/FCM | SendGrid/SES | Twilio
                                  → delivery status DB → retry queue and DLQ
```

Device tokens expire on uninstall or device change, so the registry stores `(user_id, device_id, platform, token, updated_at, is_active)` and marks a token inactive immediately when APNs or FCM returns `InvalidToken`.

**Deduplication.** `notification_id = hash(user_id, event_id, channel, notification_type)`, checked with `SET NX notification_id EX 86400`; an existing key means the notification was already sent within 24 hours. The idempotency window is configurable per type.

**Retries.** APNs timeout: exponential backoff at 1, 2, 4, 8, and 16 seconds, five attempts maximum. FCM rate limit: honor `Retry-After` and Firebase's backoff guidance. Email hard bounce: mark the address invalid and remove it. SMS failure: retry three times, then fall back to an alternate number if one exists.

**Priority.** Separate `notification.transactional` and `notification.marketing` topics; workers drain transactional first and process marketing only when it is empty; monitor SLAs per topic.

**Failure modes.** Kafka partition leader loss delays messages briefly; Kafka re-elects in under 10 seconds. APNs rate limiting delays push; back off and batch. Worker crash can lose in-flight notifications unless the consumer commits offsets only after successful delivery. Preference database down risks sending to opted-out users, so cache preferences locally and fail closed.

**PE extensions.** Per-user throttling with a Redis counter to prevent notification fatigue. Bundling five likes into one message. Silent push to confirm the app is still installed. Funnel analytics (sent, delivered, opened, clicked, converted) in ClickHouse for copy A/B tests.

#### 11 — News feed (Chapter 11)

Requirements: create posts with text, images, links; a ranked home feed from followees; follow and unfollow, bidirectional friends and unidirectional followers; cursor pagination. Numbers: 300M DAU × 5 feed views/day = 1.5B reads/day ≈ 17,000 reads/s, peak 50,000/s; 5M posts/day ≈ 58 writes/s, peak 150/s; p99 feed load under 200 ms; event consistency where a post appearing 1–2 seconds late is acceptable.

**The fan-out problem.** On write, a post is pushed to every follower's timeline cache, so reads are instant, but a 50M-follower account issues 50M writes per post. On read, the feed queries every followee at load time, so writes are cheap, but 500 followees mean 500 queries or an expensive join. The hybrid, used by Facebook and Twitter: fan-out on write below 10,000 followers, fan-out on read above, and merge both at read time.

```text
Write: user → post service → DB → fan-out service → worker pool
                                       → follower list from graph DB
                                       → push post_id to each follower's Redis sorted set
Read:  user → feed service → ZREVRANGE timeline:{uid} 0 20
                           + live fetch of celebrity posts
                           → merge and dedupe → ranking → hydrate → return
```

Posts use a Snowflake `post_id` (time-sortable), an index on `(user_id, created_at DESC)`, a `follows` table keyed by `(follower_id, followee_id)`, and a Redis sorted set per user scored by post timestamp.

**Ranking.** The book-level version scores by recency. At principal level, features include relationship strength, content quality, engagement velocity in the first five minutes, and media presence. Light features compute online; heavy features and model scores are precomputed and cached.

**Pagination.** `GET /api/v1/feed?cursor=<timestamp>&limit=20` returns the posts and a `next_cursor`. A cursor on the last seen post ID or timestamp is stable under inserts; offset pagination shifts when new posts arrive.

**PE extensions.** Backfill on follow: writing the followee's last 100 posts into the follower's cache. Deleting a post after it reaches caches requires asynchronous scrubbing and a "post deleted" placeholder. Pipeline `ZREVRANGE` with batch hydration to cut round trips from O(N) to O(1).

#### 12 — Chat system (Chapter 12)

Requirements: 1-on-1 and groups up to 500; sent, delivered, and read receipts; persistent searchable history; online presence; push for offline users. Numbers: 50M DAU × 40 messages/day = 2B/day ≈ 23,000 msg/s, peak 100,000/s; delivery under 100 ms; at-least-once with no loss; history retained indefinitely or per workspace.

| Protocol | Mechanism | Pro | Con |
|---|---|---|---|
| HTTP polling | Poll every N seconds | Simple, universal | High latency, wasted bandwidth |
| Long polling | Hold the request until a message arrives | Better latency | Server holds pending responses |
| WebSocket (choice) | Full-duplex persistent TCP | Lowest latency, server push | Connection management and reconnects |
| SSE | Server push over HTTP | Simple, proxy-friendly | Client-to-server needs a separate request; unidirectional |

```text
Client ↔ WebSocket gateway (chat server)
              ↓
         Presence service → Redis: user_id → last_seen, connected_server
              ↓
         Message service → Kafka (message_stream) → Cassandra
              ↓
         Notification service (offline users) → APNs/FCM
```

Cassandra suits chat: high write throughput, time-range reads per channel, easy horizontal growth. The table is partitioned by `channel_id` and clustered by `message_id DESC`, so `SELECT ... WHERE channel_id = ? AND message_id < ? LIMIT 50` is a range scan inside one partition.

**Presence.** On connect, the gateway writes `SET presence:{user_id} {server_id, timestamp} EX 60`; a heartbeat every 30 seconds refreshes the TTL; expiry means offline. Friend presence needs 500 GETs, so pipeline them. Changes publish to a pub/sub channel that friends' gateway servers subscribe to. 50M online users × 64 bytes ≈ 3.2 GB, which fits in memory.

**Delivery.** The gateway assigns a Snowflake message ID and writes Kafka; a consumer writes Cassandra; the gateway ACKs the sender with the ID; online recipients get a WebSocket push; read receipts carry the message ID; offline recipients get a push notification fed from Kafka. Consumers commit offsets only after the Cassandra write, and clients drop already-seen IDs. On reconnect, the client sends `last_seen_message_id` and the server replays from Cassandra.

**Groups.** Up to 500 members, one Cassandra write with `group_id` as the partition key, and each member's gateway subscribes to the group's pub/sub channel. Above 10,000 members, switch to fan-out on read.

**PE extensions.** End-to-end encryption with the Signal double ratchet, storing ciphertext only. Elasticsearch for opt-in message search. Soft delete with a tombstone propagated to clients. Multi-device sync from `last_seen_message_id`.

#### 13 — Search autocomplete (Chapter 13)

Requirements: top five completions for any prefix under 100 ms; rank by historical frequency; refresh hourly or daily; multiple languages and Unicode. Numbers: 10M DAU × 10 searches/day × 10 characters = 1B requests/day ≈ 12,000 req/s, peak 30,000/s; a 24-hour lag on trending queries is acceptable; reads outnumber writes by millions to one.

A trie stores every query; each node is a character and each root-to-node path is a prefix. Each node also stores the precomputed top five queries for its prefix. Lookup is O(prefix length) to reach the node plus O(1) for top-K. Space is O(total characters): 10M unique queries averaging 20 characters is about 200 MB.

```text
Read:  user types → GET /autocomplete?prefix=appl → cache (prefix → top-K)
                   → miss → trie service (serialized trie from storage) → top 5
Write: search logs → Kafka → Spark aggregation hourly → query frequencies
                   → trie builder → serialize to S3 → push to service nodes
```

A single trie does not fit one machine at trillions of queries, so shard by the first two characters; character distribution is uneven, so monitor and split hot prefixes such as `a` into `aa`, `ab`, `ac`. An alternative stores each prefix's candidates in a Redis sorted set and serves `ZREVRANGEBYSCORE prefix:{prefix} +inf -inf LIMIT 0 5`.

**Content filtering.** Apply a blocklist at serving time, run a toxicity classifier on new trending queries before they enter the trie, and keep a manual review queue for borderline cases.

**PE extensions.** Blend global top-K with personal history. Spell-correct the prefix with Norvig's algorithm or SymSpell before lookup. Apply delta updates when a query crosses a frequency threshold instead of rebuilding hourly. A full copy per node (several GB) reloaded from S3 on a ZooKeeper notification.

#### 14 — YouTube (Chapter 14)

Requirements: upload up to 1 GB; transcode to 360p, 720p, 1080p, and 4K in MP4 and WebM; adaptive bitrate streaming; comments, likes, subscriptions, recommendations. Numbers: 2B DAU; 500 hours uploaded per minute; streaming 99.99% available, under 2 seconds to start, under 1% rebuffering; upload durability 99.999% with processing within 5 minutes; 500 hours/min × 60 × 1 GB/hour = 30 TB of raw uploads per hour; video is over 80% of internet bandwidth for Netflix and YouTube combined.

```text
User → upload service → pre-signed S3 URL (chunked upload)
     → raw bucket → upload-complete event → SQS/Kafka → transcoding workers
     → FFmpeg per resolution in parallel → CDN bucket
     → HLS manifest (.m3u8) → video DB status READY
     → CDN pre-warms the top 1% of uploads; the rest is on demand
```

Chunked upload splits the file into 5 MB chunks uploaded in parallel and reassembled, so an interrupted network resumes. The queue between upload and transcoding decouples upload latency from minutes-long transcoding, absorbs bursts, and lets workers scale independently.

**Adaptive bitrate.** HLS (Apple) or MPEG-DASH (cross-platform) segments video into 2–10 second chunks per quality level. The player measures download speed and switches resolution at a segment boundary, buffering the next few segments.

**CDN.** The top 1% of videos by views are pre-pushed to all points of presence with zero origin fetches; the other 99% are served from the nearest PoP and fetched from S3 on a miss. The cache key is `{video_id}/{resolution}/{segment_number}.ts`. Multiple providers (Akamai, Cloudflare, CloudFront) with geo-DNS and failover between them.

| Tier | Content | Storage | Cost per GB |
|---|---|---|---:|
| Hot | Segments under 30 days old | S3 Standard | $0.023 |
| Warm | 30–365 days | S3-IA | $0.012 |
| Cold | Over 1 year | S3 Glacier | $0.004 |
| Archive | Raw originals, rarely read | S3 Glacier Deep Archive | $0.00099 |

**Metadata.** Read-heavy at 100:1. MySQL with read replicas for title, description, owner, and status; Redis counters flushed periodically for view counts; Cassandra for watch history; Elasticsearch for title, description, and tag search.

**PE extensions.** Two-tower recommendations: candidate retrieval by embedding similarity, then re-ranking with a multi-feature model and diversity injection. Perceptual hashing to detect re-uploads and feed Content ID. Live streaming ingests RTMP, transcodes to under 5 seconds, and outputs HLS/DASH on a separate pipeline. Frame-level classifiers plus human review for hate speech and CSAM.

#### 15 — Google Drive (Chapter 15)

Requirements: upload, download, delete files up to 5 GB; sync across devices; share with view, comment, or edit; version history for 30 days; real-time collaboration as a stretch goal. Numbers: 50M DAU × 10 GB average = 500 PB; sync visible within 5 seconds; 99.9999999% durability (11 nines), equivalent to three or more availability zones; 99.99% availability.

**Chunking.** Files split into 4 MB chunks on the client, each identified by its SHA-256 hash, so identical content is stored once and uploads are content-addressed and idempotent. Chunking buys resumability, 5–10 parallel uploads, delta sync of only changed chunks (Dropbox reports an 85% bandwidth reduction), and deduplication.

```text
Client                      Block service               Object storage
compute chunk hashes    →   check which hashes exist →  S3 or GCS
upload only missing     →   return pre-signed URLs   →  store chunk by hash
```

The metadata schema has four tables: `files` (owner, name, size, SHA-256, timestamps, soft delete), `file_versions` (version ID, ordered chunk hashes), `file_chunks` (hash, size, storage URL), and `sharing` (file, grantee, permission).

**Sync.** Each client holds a long poll to the notification service. A save uploads changed chunks, records a new version, publishes an event, and pushes to the user's other devices; the phone fetches the metadata diff and downloads only changed chunks. Simultaneous offline edits produce a conflict copy such as `document (conflict 2024-01-15).docx`; real-time documents use operational transformation or CRDTs.

**Security.** AES-256 at rest, TLS 1.3 in transit, per-file keys in a key management service. A per-user key loses cross-user deduplication but preserves privacy; sharing re-encrypts for the recipient or uses envelope encryption with ACLs rather than sharing keys.

**Failure modes.** Interrupted chunk upload leaves partial data, but content-addressed chunks make retries idempotent. Metadata database down blocks create and list; serve reads from replicas, queue writes, and use a circuit breaker. A lost sync notification is caught by a five-minute reconciliation of local and server metadata hashes. Storage tier failure is covered by cross-region replication and multi-AZ placement.

**PE extensions.** Reference-count chunks and garbage-collect unreferenced ones older than seven days. Stream large files through pre-signed URLs so application servers never buffer them. Extract text from PDF and DOCX into Elasticsearch with ACL filtering so search returns only accessible files.

#### Cross-cutting patterns

| Pattern | Chapters | What it solves |
|---|---|---|
| Snowflake ID | 7, 8, 11, 12 | Unique, time-sortable IDs without coordination |
| Consistent hashing | 5, 6 | Even distribution with minimal remapping |
| Fan-out on write versus read | 11 | Write amplification against read latency |
| Cache-aside | 1, 8, 13 | Lazy population with the database as source of truth |
| Message queue decoupling | 9, 10, 14 | Absorb bursts; decouple producers from slow consumers |
| Content-addressed storage | 15 | Deduplication and idempotent uploads |
| Chunked, resumable upload | 14, 15 | Large uploads that survive interruption |
| Hybrid fan-out | 11 | Different strategies by follower count |
| Vector clocks plus quorum | 6 | Conflict detection in leaderless replication |
| Bloom filter | 6, 9, 15 | Cheap probabilistic membership tests |
| HLS/DASH segments | 14 | Adaptive bitrate and CDN-cacheable units |
| Sliding window rate limiting | 4 | Near-exact limits at O(1) memory |

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| RESHADED, 8 steps | Any 45-minute HLD loop | The interviewer asks one narrow question | Requirements eat 15 minutes and no deep dive happens |
| Scaling ladder, 11 stages | A greenfield "design X" prompt | The architecture is fixed by the prompt | Sharding before caching; components added without a bottleneck |
| Capacity estimation, 6 steps | Every prompt | The numbers are supplied | Missing 3× replication and ~30% metadata |
| Cache strategy choice | Read-heavy traffic with a staleness budget | Write-heavy data or strict freshness | Cold-start stampede; write-behind data loss |
| Fan-out choice | Social graphs and timelines | Single-writer or small-audience systems | A 50M-follower post becomes 50M writes |
| Consistent hashing with vnodes | Elastic cache or storage membership | A fixed, small node set | Hot ring positions without virtual nodes |

The toolkit is a decision order, not a list. Estimation comes before component choice because the read/write ratio eliminates most options on its own.

## Apply It

### Scenario 1 — The redirect at 230,000 reads/s

> **Predict:** A URL shortener serves 10B redirects/day, peak 230,000/s, with a 100:1 read/write ratio. Where does the first cache miss hurt, and what do you return?

<details>
<summary>Reveal the model answer</summary>

Cache-aside in front of a read replica: 24-hour TTL, LRU eviction, and about 80% of traffic on 20% of links, so a small hot set absorbs the peak. A miss falls through to the replica and repopulates; size the replica fleet for the miss rate, not the average, because a cold cache or a cache restart sends the full peak to the database. Return 302 with `Cache-Control: max-age=86400` when clicks must be counted; return 301 only when throughput matters more than analytics. The write path is unaffected at 2,500/s peak and still depends on the ID generator and the primary.

</details>

### Scenario 2 — The marketing blast

> **Predict:** Marketing wants to push to 10M devices in 30 minutes while transactional notifications stay under one second. Which component saturates first?

<details>
<summary>Reveal the model answer</summary>

The blast averages 5,556 push/s, which is inside APNs' roughly 20,000/s per HTTP/2 connection but far above FCM's roughly 500/s per project, so FCM is the first constraint and needs batching or a quota increase. Protect transactional traffic with a separate Kafka topic and drain it first. Deduplicate with `SET NX notification_id EX 86400` so a retried job does not double-send. Commit consumer offsets only after delivery, and fail closed when the preference store is unreachable so opt-outs are honored.

</details>

### Scenario 3 — The 50M-follower post

> **Predict:** A celebrity with 50M followers posts once. What does fan-out on write cost, and what does the hybrid do instead?

<details>
<summary>Reveal the model answer</summary>

Fan-out on write issues 50M timeline writes for one post: a fan-out storm that saturates the worker pool and the Redis cluster. The hybrid pushes only for accounts below 10,000 followers and leaves celebrity posts to be fetched at read time. The feed load reads the precomputed timeline with `ZREVRANGE`, fetches celebrity posts live, merges, deduplicates, ranks, and hydrates within the 200 ms p99 budget. Deletions still need asynchronous scrubbing of any cached post IDs.

</details>

## The 45-Minute Defense

### Checkpoint 1 — The Math

<details>
<summary>100M new URLs per day at 500 bytes each. Why is five-year storage about 90 TB, and what would make it larger?</summary>

100M × 500 bytes = 50 GB/day; × 365 × 5 = 91.25 TB, which the book rounds to 90 TB. That is raw URL data only. Replication at 3× and metadata overhead of roughly 30% multiply it, and media or click events would add separate pipelines.

</details>

### Checkpoint 2 — Membership

<details>
<summary>With K keys and N nodes, how many keys move when one node joins a consistent-hash ring, and why does that bound matter for a cache?</summary>

About K/N. Every other key stays where it is, so only one node's worth of traffic misses and falls through to the database. Naive modulo hashing remaps a large fraction of keys — the book's cache example is about 50% — which produces a thundering herd against the database at the moment the cluster is already changing.

</details>

### Checkpoint 3 — Quorum

<details>
<summary>N=3, W=2, R=2. What does the quorum guarantee, and what does it leave unresolved?</summary>

W + R = 4 > 3, so the read set and the write set overlap and the read sees the latest acknowledged write. It does not resolve concurrent writes: two coordinators can still produce conflicting versions, which vector clocks detect and the client, last-write-wins, or a CRDT resolves. Under a partition, a sloppy quorum keeps writes available by using nodes outside the preference list, and repair happens later.

</details>

### Checkpoint 4 — Failure Policy

<details>
<summary>The Redis shard holding a user partition is unreachable. What does the gateway do, and what decides the answer?</summary>

The policy decides. Fail open for read and feed traffic so a limiter outage does not become a product outage; fail closed for paths where one unmetered request is expensive, such as login, OTP, payment, or anything with a per-account abuse cost. In both cases the timeout stays under 2 ms, cached rules keep serving, and an alert fires when rules are stale beyond five minutes.

</details>

### Interview Simulator

#### Question 1 — "You have 45 minutes. Walk me through your first ten."

<details>
<summary>Model answer</summary>

I clarify three to five things: who the users are, the core actions, the read/write ratio, the payload sizes, and the latency target. I state what is out of scope. Then I estimate: DAU to QPS by dividing by 86,400, peak at twice average, storage per day as QPS × payload × 86,400, and five-year storage with the replication factor. Those numbers choose the data model and the first component, and I say which number drove which choice.

</details>

**What earns the point:** numbers before boxes, plus an explicit out-of-scope list.

#### Question 2 — "Design a rate limiter accurate to 0.1% that adds under 1 ms."

<details>
<summary>Model answer</summary>

Token bucket at the gateway for ingress, because it allows bursts up to the bucket size with two variables per user. For billing-accurate enforcement, a sliding window counter with weighted overlap from the previous window: near-exact at O(1) memory and about 0.003% error. Counters live in a Redis cluster sharded by `user_id` so every operation for a user is atomic on one node; the check and increment run in one Lua script. Rules cache locally for 60 seconds, 429 responses carry `Retry-After`, and the timeout is under 2 ms with an explicit fail-open or fail-closed policy.

</details>

**What earns the point:** two algorithms for two different accuracy requirements, plus the atomicity mechanism.

#### Question 3 — "A key-value store must stay available during a partition. What do you give up?"

<details>
<summary>Model answer</summary>

Preference-list membership. A sloppy quorum writes to any W available nodes, and hinted handoff transfers those writes to the correct replicas when the partition heals. W + R > N then holds for the nodes that accepted the write, not for the original replica set, so a reader can miss a recent write until repair completes. Vector clocks detect concurrent versions, read repair pushes the winner back, and Merkle trees bound the anti-entropy work.

</details>

**What earns the point:** naming the specific guarantee that weakens, not just saying "availability over consistency".

#### Question 4 — "Snowflake at 10,000 IDs/ms. What breaks first?"

<details>
<summary>Model answer</summary>

The sequence field. Twelve bits give 4,096 IDs/ms per machine, so one machine cannot reach 10,000/ms; I need at least three machines with distinct machine IDs, or a layout with more sequence bits and fewer machine bits. Then the clock: an NTP step backward can repeat a millisecond and a sequence, so I block generation until the clock catches up, run slew-only time sync, or use a hybrid logical clock. Machine IDs come from ZooKeeper, a database row, or the container environment.

</details>

**What earns the point:** doing the bit arithmetic out loud and naming clock rollback as the failure.

#### Question 5 — "A celebrity with 50M followers posts. What happens in the next second?"

<details>
<summary>Model answer</summary>

Nothing fans out. The account is above the 10,000-follower threshold, so the hybrid treats it as pull: the post lands in the post store and the author's own timeline, and followers fetch it at read time. A regular account's post would fan out to each follower's Redis sorted set. Feed loads merge the precomputed timeline with live celebrity posts, deduplicate, rank, and hydrate inside the 200 ms p99 budget.

</details>

**What earns the point:** the threshold and the read-time merge, not a generic "use a queue".

### Decision Fork

> **Choose:** A user's rate-limiter shard is down. Fail open and keep serving, or fail closed and block until Redis recovers?

<details>
<summary>Reveal the recommendation</summary>

Fail open for read and feed traffic: the limiter protects capacity, and blocking every request turns a partial limiter outage into a full product outage. Fail closed for login, OTP, payment, and any endpoint where one unmetered request has a direct abuse cost. Reverse the read-path choice if a single unmetered minute has produced measurable abuse before, or if a regulator or contract requires the cap to hold.

</details>

### Spot the Mistake

> **Scenario:** A candidate shortens URLs by MD5-hashing the long URL, keeping the first seven characters, returning 301, and never expiring rows.

<details>
<summary>Reveal the errors</summary>

1. Seven-character truncation collides; the book base62-encodes a unique ID so uniqueness is inherited rather than hoped for.
2. Hashing the URL collapses two users' identical URLs into one code, which breaks per-user codes and per-user click counts.
3. A 301 lets browsers cache the redirect, so repeat clicks never reach the server and analytics undercount.
4. No expiry job means stale links redirect forever; the design needs TTL cleanup and an expiry check on read.
5. The storage estimate assumes 500 bytes per URL; an MD5 index for deduplication adds to it.

</details>

### Interviewer Interrupt

> **Interviewer:** "You spent eight minutes on estimation. Why not skip it and draw?"

<details>
<summary>Model answer</summary>

Because the numbers are the argument. 100M URLs/day is 1,157 writes/s and 10B redirects/day is 115,000 reads/s, peaking near 230,000, and that 100:1 ratio is why this is a cache-aside read path with replicas rather than a bigger primary. Skipping the estimate would leave me choosing components by habit. I keep it to five minutes and move on.

</details>

### Teach-Back

<details>
<summary>Explain the scaling ladder without naming a product.</summary>

Eleven stages, each removing one bottleneck. Start with one box; split the database so they stop competing for CPU; add a load balancer and stateless app servers to remove the app-tier single point of failure; add read replicas for read throughput; add a cache for repeated reads; add a CDN for distance; move sessions to a shared store so any server can serve any request; add data centers for regional failure; add a queue to decouple producers from slow consumers; shard the database when a single writer saturates; and add monitoring and automation because at that scale nobody can see the system by hand.

</details>

### One-Minute Recall

<details>
<summary>Six numbers, no notes</summary>

15 designs · 11 scaling stages · 8 RESHADED steps in 45 minutes · 86,400 seconds per day · 62⁷ ≈ 3.5 trillion short codes · 4,096 IDs/ms per Snowflake machine.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Cache everything, including values that change faster than the TTL | Stale reads and invalidation bugs; the cache becomes a second source of truth | Cache only data with a stated staleness budget; keep the database authoritative |
| Sticky sessions to scale the web tier | A server crash loses sessions and autoscaling breaks | Move session state to Redis; any node serves any request |
| A synchronous global Redis check on every request | Adds a network hop to every call and a single point of failure | Local rules cache, sharded counters, a timeout under 2 ms, and a stated fail policy |
| Fan-out on write for every account | One 50M-follower post issues 50M writes | Hybrid fan-out: pull above 10,000 followers |
| 301 for every shortened link | Browsers cache and click analytics disappear | 302 plus `Cache-Control` when counting matters |
| Estimation without replication or metadata | Capacity is 3× plus about 30% short | Multiply by the replication factor and add metadata overhead |

## Flashcards

<details>
<summary>1. What are the 11 stages of the scaling ladder?</summary>

Single server; separate database; load balancer with stateless app servers; primary plus read replicas; cache layer; CDN; stateless session tier; multiple data centers; message queue; database sharding; monitoring and automation.

</details>

<details>
<summary>2. What is the QPS formula and the peak rule?</summary>

QPS = DAU × requests per user ÷ 86,400. Peak QPS ≈ 2× average. Storage per day = QPS × payload × 86,400.

</details>

<details>
<summary>3. Why is seven base62 characters enough for a short code?</summary>

62⁷ ≈ 3.5 trillion codes. At 100M new links/day that is roughly 35,000 days of capacity. Base62 is URL-safe without escaping.

</details>

<details>
<summary>4. When does a cache hurt?</summary>

When data changes faster than the TTL, when invalidation dependencies are complex, or when the cache becomes a single point of failure the design cannot tolerate.

</details>

<details>
<summary>5. How many keys move when one node joins a consistent-hash ring?</summary>

About K/N, where K is the key count and N the node count. Only the joining node's arc moves; naive modulo remaps a large fraction, about 50% in the book's cache example.

</details>

<details>
<summary>6. What do virtual nodes fix, and what do they cost?</summary>

Uneven distribution from adjacent hash positions, weighted capacity for stronger servers, and failure spread across all survivors. Cost: an O(N × V) routing table, negligible at 200,000 entries.

</details>

<details>
<summary>7. What does W + R > N guarantee with N=3, W=2, R=2?</summary>

The read set overlaps the latest acknowledged write, so the read sees it. Concurrent writes can still conflict; vector clocks detect that and the client or a CRDT resolves it.

</details>

<details>
<summary>8. Draw the Snowflake bit layout.</summary>

1 sign bit (0) + 41-bit millisecond timestamp + 5-bit datacenter + 5-bit machine + 12-bit sequence: 4,096 IDs/ms per machine, 4.096M/s.

</details>

<details>
<summary>9. Why prefer 302 over 301 for a shortened link?</summary>

A 301 is cached by the browser, so repeat visits never reach the server and clicks are undercounted. A 302 keeps counting; `Cache-Control: max-age=86400` is the middle ground.

</details>

<details>
<summary>10. What do the two tiers of the crawler frontier do?</summary>

The front queue prioritizes by PageRank estimate, incoming links, freshness, and update frequency. The back queue holds one queue per domain and enforces the crawl delay, so workers pick a ready domain.

</details>

<details>
<summary>11. What is the hybrid fan-out threshold and why?</summary>

10,000 followers. Below it, fan-out on write keeps reads instant; above it, fan-out on read avoids a write storm, and the feed merges live celebrity posts at read time.

</details>

<details>
<summary>12. How is chat history stored and queried?</summary>

Cassandra, partitioned by `channel_id` and clustered by `message_id DESC`, so the last 50 messages are a single-partition range scan. Reconnect replays from `last_seen_message_id`.

</details>

<details>
<summary>13. Why is autocomplete a trie with precomputed top-K?</summary>

Lookup is O(prefix length) to the node plus O(1) for the answers. Ten million queries averaging 20 characters is about 200 MB, and the top-K is computed at build time.

</details>

<details>
<summary>14. What makes Google Drive sync fast?</summary>

Files split into 4 MB chunks keyed by SHA-256, so only changed chunks upload. Dropbox reports an 85% bandwidth reduction; content addressing also gives deduplication and idempotent retries.

</details>

## One-Screen Cheat Card

```text
┌────────────────────────────────────────────────────────────────────────┐
│ ALEX XU VOL. 1 — THE METHOD AND THE 15 DESIGNS                         │
├────────────────────────────────────────────────────────────────────────┤
│ METHOD  requirements → estimate → data model → HLD → 2 deep dives     │
│         → failure modes → one distinctive insight     (45 min)         │
│ MATH    QPS = DAU × req ÷ 86,400 · peak ≈ 2× · ×3 replication         │
│         + ~30% metadata · memory 100 ns · SSD 150 µs · RTT 500 µs     │
├────────────────────────────────────────────────────────────────────────┤
│ BUILDING BLOCKS                                                        │
│ Rate limit   token bucket ingress · sliding window counter billing     │
│              <1 ms · 0.1% error · Lua atomic · Redis TIME for windows  │
│ Hashing      ring + 100–200 vnodes · K/N remap · 16,384 Redis slots    │
│ KV store     N=3 · W+R>N · vector clocks · sloppy quorum · Merkle      │
│ IDs          1|41|5|5|12 → 4,096/ms/machine · block on clock rollback  │
├────────────────────────────────────────────────────────────────────────┤
│ THE 15                                                                 │
│ 1 ladder 11   2 estimate   3 RESHADED   4 limiter   5 hashing          │
│ 6 KV          7 Snowflake  8 short URL  9 crawler  10 notify           │
│ 11 feed       12 chat      13 trie     14 video    15 Drive            │
│ Deciding numbers: 100:1 · 230K/s · 400 pages/s · 10K followers ·       │
│ 100K msg/s · 12K req/s · 500 hr/min · 500 PB · 11 nines               │
├────────────────────────────────────────────────────────────────────────┤
│ FAILURE DEFAULTS                                                       │
│ Cache miss storm → size replicas for miss rate, not average            │
│ Redis limiter down → fail open reads, fail closed auth and payment     │
│ Celebrity post → pull above 10K followers, merge at read               │
│ Clock rollback → block, slew NTP, or use a hybrid logical clock        │
 └──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for the HLD loop and need the 15 canonical designs at interview speed | You need storage-engine or consensus depth; use [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You want a repeatable 45-minute structure with minute budgets | You already run design reviews and need only the trade-off tables |
| You need the numbers that decide each design, not just the boxes | You want production tuning parameters for Redis or Kafka |

## Related

| Book or design | Connection |
|---|---|
| [DDIA](designing-data-intensive-applications-kleppmann.md) | The depth behind the quorum, storage, and stream chapters |
| [Alex Xu Vol. 2](alex-xu-system-design-vol2.md) | The harder designs that assume this baseline |
| [Rate limiter design](../../HLD/designs/rate-limiter.md) | The repository's full treatment of Chapter 4 |
| [URL shortener design](../../HLD/designs/url-shortener.md) | Chapter 8 with a full write and read path |
| [News feed design](../../HLD/designs/news-feed.md) | Chapter 11 with the ranking and fan-out drill |
| [Chat system design](../../HLD/designs/chat-system.md) | Chapter 12 with presence and delivery semantics |
| [Notification platform design](../../HLD/designs/notification-platform.md) | Chapter 10 with retries, priorities, and dedup |
| [Video streaming design](../../HLD/designs/video-streaming.md) | Chapter 14 with transcoding and CDN tiers |

## Confidence Check

- [ ] 1 — I recognize the 15 designs and the building blocks
- [ ] 2 — I can explain the RESHADED order and the 45-minute budget
- [ ] 3 — I can draw the scaling ladder and one design end to end
- [ ] 4 — I can defend the estimate, the quorum, and the failure policy
- [ ] 5 — I can handle the follow-ups on fan-out, clock drift, and 10× scale
