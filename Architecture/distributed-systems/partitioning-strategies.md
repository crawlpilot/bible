# Partitioning Strategies

## The Core Problem (Start Here)

Imagine you're running a database for a social network with 1 billion users. A single machine can store maybe 10 million user records comfortably. You need 100 machines. But **which records go on which machine?**

That's partitioning (also called *sharding*). The goal: distribute data across nodes so that:
1. Each node holds a manageable slice
2. You can find the right node quickly for any query
3. No single node becomes a bottleneck (a "hot partition")

Getting this wrong means 95% of traffic hits 5% of your machines while the rest sit idle — the system looks scaled-out but behaves like a single machine.

```
BAD (uneven load):            GOOD (even load):
Node 1: ██████████ 80% load   Node 1: ████ 33% load
Node 2: █ 5% load             Node 2: ████ 33% load
Node 3: █ 5% load             Node 3: ████ 33% load
Node 4: █ 5% load             → each node does equal work
Node 5: █ 5% load
```

---

## Strategy 1: Range Partitioning

### How It Works

Divide the key space into contiguous ranges. Each range is assigned to a node.

```
User IDs: 1–1,000,000      → Node A
          1,000,001–2,000,000 → Node B
          2,000,001–3,000,000 → Node C

OR by name:
  A–F → Node A
  G–M → Node B
  N–Z → Node C
```

### Efficient Range Scans

Range partitioning excels at range queries: "find all orders placed in January 2024" — if partitioned by timestamp, all January records are on adjacent nodes (or a single node).

```sql
-- Routed to a single partition (great!)
SELECT * FROM orders WHERE created_at BETWEEN '2024-01-01' AND '2024-01-31'
```

### The Hot Partition Problem

**Monotonic keys are the enemy of range partitioning.** If you partition by `order_id` and IDs are sequential (1, 2, 3, 4...), **all new writes always go to the last partition**:

```
Time → writes pile into last partition:
Partition A (IDs 1-1M):     ░░░░░░░░ (cold, old data)
Partition B (IDs 1M-2M):    ░░░░░░░░ (cold, old data)
Partition C (IDs 2M-3M):    ████████ (HOT — all new writes here)
```

**Mitigation:** Use UUIDs or reverse-byte-order of sequential IDs as the partition key. CockroachDB uses a 32-bit hash prefix on primary keys by default.

### Production: HBase, CockroachDB, Bigtable

CockroachDB splits ranges at 64MB–512MB; uses Raft per range; auto-rebalances by moving ranges between nodes. Bigtable row keys are sorted; careful key design prevents hotspots.

---

## Strategy 2: Hash Partitioning

### How It Works

Apply a hash function to the key; use the result to pick a node.

```
node = hash(key) % num_nodes

user:alice → hash = 9823742 → 9823742 % 4 = 2 → Node 2
user:bob   → hash = 4729103 → 4729103 % 4 = 3 → Node 3
user:carol → hash = 6294801 → 6294801 % 4 = 1 → Node 1
```

**Uniform distribution:** A good hash function spreads keys uniformly — no hot partition from access patterns (though one key being extremely popular still causes hotspots, covered below).

### The Modulo Problem

`hash(key) % num_nodes` has a catastrophic flaw: **adding or removing a node invalidates almost all partition assignments.**

```
4 nodes:  hash("alice") % 4 = 2 → Node 2
5 nodes:  hash("alice") % 5 = 4 → Node 4  ← different!

When you go from 4 → 5 nodes, ~80% of all keys must move.
```

This is why consistent hashing was invented.

---

## Strategy 3: Consistent Hashing

### The Idea

Place nodes and keys on a **ring** of hash values (0 → 2^32). A key is assigned to the first node encountered going clockwise.

```
          0
        /   \
Key X →  Node A ← hash(A)
    |              |
  Node D         Node B
        \   /
         Node C
          (2^32)

Key X lands between Node D and Node A → assigned to Node A
```

**Adding a node:** Only keys between the new node and its predecessor move. On average, `K/N` keys move (K = total keys, N = nodes). Adding Node E between D and A: only keys in [D, E) move from A to E.

**Removing a node:** Only its keys move (to its successor). No other data moves.

### Virtual Nodes (vnodes)

A single physical node appears at **many points on the ring** (typically 100–200 virtual nodes). This:
- Smooths out load imbalance (without vnodes, ring placement is uneven)
- Allows gradual data migration when a node joins/leaves

```
Without vnodes:        With vnodes (100 per node):
Node A: 0%–25%         Node A: spread across ring at 100 points
Node B: 25%–45%        Node B: spread across ring at 100 points
Node C: 45%–90%  ← Node C holds 45% of data — 3× overloaded
Node D: 90%–100%
```

**Production:** Cassandra (150 vnodes default, configurable), Amazon DynamoDB, Apache Riak.

**Cross-reference:** See [DSA/system-design-ds/](../../DSA/system-design-ds/) for consistent hashing implementation details and the jump hash algorithm.

---

## Strategy 4: Directory-Based Partitioning

### How It Works

A separate **lookup service** maintains the mapping from key → partition → node. Clients query the directory first.

```
Client: "Where is user:alice?"
Directory: "Partition 7, Node C"
Client → Node C: GET user:alice
```

### Trade-offs

| Pros | Cons |
|---|---|
| Maximum flexibility — partition can be moved without changing key | Directory is a single point of failure |
| Support complex resharding policies | Extra network hop per request |
| Easy to implement non-uniform partition sizes | Must cache directory client-side for performance |

**Production use:** Memcached with a consistent-hashing router (mcrouter), ZooKeeper as a shard directory for HBase.

---

## Strategy 5: Geo-Based Partitioning

### How It Works

Partition by geographic region — EU users go to EU nodes, US users to US nodes. Often layered on top of hash or range partitioning within each region.

```
URL: user_id=123, region=EU  → EU cluster
URL: user_id=456, region=US  → US cluster
```

**Geospatial keys:** Use S2 cells (Google's spherical geometry library) or H3 (Uber's hexagonal grid) to convert lat/lon to a sortable cell ID, then range-partition by cell ID. Enables efficient proximity queries.

```
Find all restaurants within 1km of (lat, lon):
  → convert to S2 cell ID
  → range scan S2 cells covering 1km radius
  → much more efficient than full table scan
```

**Data sovereignty:** GDPR requires EU user PII stays in EU. Geo-partitioning is often mandated by compliance, not just performance.

---

## Rebalancing Algorithms

### Why Rebalancing Is Needed

Nodes join (scale out), leave (hardware failure), or become unequal (new data skews to certain partitions). Rebalancing moves partitions between nodes to restore balance.

### CockroachDB Range Rebalancing

1. **Split:** When a range exceeds ~512MB, split it at its median key into two ranges
2. **Rebalance:** Background rebalancer moves ranges to nodes with below-average load
3. **Constraint satisfaction:** Rack awareness, zone constraints (e.g., one replica per AZ)

### Vitess Resharding (MySQL)

1. Define new shard map (e.g., 4 shards → 8 shards)
2. Copy data to new shards (reads from old, writes to both)
3. Cut over: switch routing to new shards
4. Clean up old shards
5. Downtime window: minutes (if careful), or zero-downtime with online schema change

---

## Hot Partition Detection and Mitigation

### Detection

```
Metric: requests_per_second per partition
Alert:  any partition > (avg × 3) for > 60 seconds
```

**Write sharding (random suffix):** For a key like `product:99` that everyone writes to, add a random suffix:

```
key = f"product:99:{random.randint(0, 9)}"  # 10 virtual keys
```

Reads must scatter-gather across all 10 keys and merge. Writes distribute across 10 partitions.

**Use case:** Real-time counters (view counts, like counts), hot product pages during flash sales.

**Adaptive splitting (DynamoDB):** DynamoDB automatically detects hot partitions and splits them, rerouting traffic to new sub-partitions transparently.

---

## Cross-Shard Operations

### Scatter-Gather

```
Query: "Get orders for users A, B, C" (on different shards)

1. Coordinator fans out:  Shard 1 ← user A query
                           Shard 2 ← user B query
                           Shard 3 ← user C query

2. Coordinator collects all results
3. Merge and sort in coordinator memory
4. Return to client

Latency:  max(shard1_latency, shard2_latency, shard3_latency) + merge time
Cost:     fanout = O(N shards), not O(1)
```

### Distributed Joins

Cross-shard joins are expensive. Two strategies:

1. **Broadcast join (for small tables):** Broadcast the small table to all shards; each shard does a local join
2. **Repartition join:** Repartition both tables on the join key so matching rows land on the same shard

Production: Vitess (MySQL sharding) routes queries; BigQuery/Snowflake use MPP (Massively Parallel Processing) with broadcast joins.

---

## Partition Strategy Decision Guide

| Requirement | Best Strategy | Why |
|---|---|---|
| Need efficient range queries (time-series, sorted IDs) | Range partitioning | Contiguous data on same/nearby nodes |
| Uniform write distribution, no range queries | Hash partitioning + consistent hash | Even spread, no hotspots |
| Need to add/remove nodes without mass data movement | Consistent hashing with vnodes | Only K/N keys move |
| Complex resharding policies, metadata-heavy | Directory-based | Full flexibility |
| GDPR / data sovereignty / proximity queries | Geo-based + S2/H3 cells | Compliance + locality |
| Hot key problem (flash sale, trending topic) | Write sharding (random suffix) | Split one logical key across many physical partitions |

---

## Production Examples

| System | Strategy | Notes |
|---|---|---|
| **Amazon DynamoDB** | Consistent hashing + adaptive splits | Auto-detects hot partitions, transparent re-partitioning |
| **Apache Cassandra** | Consistent hashing (Murmur3) + vnodes | 150 vnodes default; partition key in CQL determines placement |
| **Google Bigtable** | Range (sorted row key) | Key design critical; reverse-byte timestamp avoids hotspot |
| **CockroachDB** | Range (sorted keys) + hash prefix option | Ranges split at 512MB; Raft per range |
| **Vitess (MySQL sharding)** | Hash or range, configurable | Explicit resharding workflow; used by YouTube, Slack |
| **Elasticsearch** | Hash by `_id` → fixed shards | Shards fixed at index creation; reindex to change count |
| **MongoDB** | Hash or range, configurable | Chunk-based; balancer moves chunks between shards |

---

## Checkpoint — The Partition Test

<details>
<summary>Why does `hash(key) % N` move almost every key when N changes?</summary>

Because the divisor changes, so every key's remainder changes — even if the hash is unchanged. Going from 4 to 5 nodes, a key keeps its assignment only when `hash % 4 == hash % 5`, which is roughly one key in five. Consistent hashing fixes this by placing keys and nodes on the same ring, so a membership change only affects the arc adjacent to the changed node.

</details>

<details>
<summary>Why do virtual nodes matter?</summary>

Without them, a node's position on the ring is random, so its share of the key space is random. Four nodes can easily land 45%, 25%, 20%, and 10% — one node is 4.5× overloaded. With 100–200 virtual nodes per physical node, the shares concentrate around the mean by the law of large numbers, and a departing node's load is spread across many successors instead of dumped on one.

</details>

<details>
<summary>Why is a hot key not fixed by a better partitioning strategy?</summary>

Because the skew is in the key, not the hash. One celebrity's post or one flash-sale SKU is a single logical key, and every request routes to the same partition no matter how uniform the hash is. The fixes are application-level: split the logical key into N salted keys and merge on read, cache aggressively, or push the read to a fan-out service.

</details>

---

## Interview Simulator

### Q1. "How would you partition a social graph for 1 billion users?"

<details>
<summary>Model answer</summary>

Separate the two workloads. The user record partitions by `user_id` with a hash, giving uniform distribution and a single-partition lookup. The graph edges partition by the owning user, which makes "who does Alice follow" local but "who follows Alice" a scatter-gather. That asymmetry is the core of the design: either duplicate the edge in both directions, which doubles writes, or accept a fan-out read for the reverse direction. I would start with the owner-partitioned edge plus a materialized follower list for the celebrities who make the reverse query hot.

</details>

**What earns the point:** naming the asymmetry and choosing a side.

### Q2. "A URL shortener takes 100K writes/s. How do you shard it?"

<details>
<summary>Model answer</summary>

The key is the short code, and the access pattern is a point lookup, so hash partitioning on the code gives uniform distribution and a single-shard read. The harder problem is generating unique codes without coordination: a range allocator hands each node a block of IDs, or the code is a hash of the URL with a collision check. At 100K writes/s, the ID generator must not be a single global sequence; block allocation amortises the coordination to one call per block.

</details>

**What earns the point:** point-lookup access pattern plus a coordinated ID range.

### Q3. "You see hot partitions in Cassandra. Diagnose and fix."

<details>
<summary>Model answer</summary>

First confirm it is a key problem rather than a node problem: look at per-partition read and write rates, not just per-node CPU. If one partition is above roughly 3× the average for more than a minute, the key is skewed. For a hot write key, salt it into N sub-keys and merge on read. For a hot read key, add a cache in front of it. For a time-series key, add a time bucket to the partition key so the write spreads across periods.

</details>

**What earns the point:** per-partition metrics and the salt-or-cache fix.

### Q4. "What does a scatter-gather cost?"

<details>
<summary>Model answer</summary>

Latency is the slowest shard plus merge time, not the average, so the tail dominates. Cost is O(number of shards) in fan-out and in coordinator memory for the merge. With 20 shards at p99 20 ms each, the probability that at least one shard is at its p99 is `1 − 0.99^20 ≈ 18%`, so the query's p99 is effectively the shard's p99 almost one time in five. The fix is to reduce fan-out, precompute the aggregate, or accept a bounded staleness.

</details>

**What earns the point:** tail latency and the fan-out arithmetic.

### Q5. "What is the one-way door in partitioning?"

<details>
<summary>Model answer</summary>

The partition key. Changing it means rewriting and moving the data, and every query, index, and cache key is built around it. That is why the key is chosen from the access pattern and the cardinality, with the hot-key mitigation designed in from the start. Shard count is changeable with enough operational effort; the key is the decision that is expensive to reverse.

</details>

**What earns the point:** the key as the irreversible decision.

---

## Flashcards

<details>
<summary>What is range partitioning best for?</summary>

Range scans, because contiguous keys live on the same or adjacent partitions.
</details>

<details>
<summary>What is the weakness of range partitioning?</summary>

Monotonic keys send every new write to the last partition.
</details>

<details>
<summary>Why does modulo hashing fail on resizing?</summary>

Changing the node count changes every remainder, so roughly all keys move.
</details>

<details>
<summary>How many keys move when a node joins a consistent-hash ring?</summary>

About K/N, the keys in the arc the new node takes over.
</details>

<details>
<summary>What do virtual nodes fix?</summary>

Uneven key-space shares and lumpy data movement, by giving each physical node many ring positions.
</details>

<details>
<summary>What is a directory-based partition?</summary>

A lookup service maps key to partition to node, at the cost of a hop and a dependency.
</details>

<details>
<summary>What is write sharding?</summary>

Splitting a hot logical key into N salted keys; writes spread, reads scatter-gather and merge.
</details>

<details>
<summary>What is the detection rule for a hot partition?</summary>

A partition above roughly 3× the average request rate for more than 60 seconds.
</details>

<details>
<summary>What does a scatter-gather query cost?</summary>

The slowest shard plus merge time, with fan-out proportional to the number of shards.
</details>

<details>
<summary>What is the irreversible partitioning decision?</summary>

The partition key.
</details>

---

## One-Minute Recall

1. What does 1B users at 10M per node need?
2. What fraction of keys moves when the modulo changes from 4 to 5?
3. How many keys move in consistent hashing?
4. What is the hot-key fix?
5. What dominates scatter-gather latency?

<details>
<summary>Answers</summary>

1. 100 nodes. 2. About 80%. 3. About K/N. 4. Salted sub-keys and read-merge, or a cache. 5. The slowest shard.

</details>

---

## Teach-Back Challenge

Explain to a product manager, without notes, why a celebrity's post can overload the database even though the data is evenly spread.

<details>
<summary>Model answer</summary>

We spread data by a key, usually the user ID. That makes the average load even, but it does not split a single popular item. When a celebrity posts, millions of people read that one post, and every read carries the same key, so every read goes to the same machine. The rest of the cluster is idle while that one machine melts. We fix it by making copies of that one item under several keys and having the readers pick one, or by caching it at the edge so most reads never reach the database. The general lesson is that even distribution and even access are different things.

</details>

### Confidence Check

- [ ] 1 — I recognize the five strategies
- [ ] 2 — I can explain the modulo problem
- [ ] 3 — I can size a cluster and pick a key
- [ ] 4 — I can defend the hot-key mitigations
- [ ] 5 — I can handle resharding and scatter-gather

---

## FAANG Interview Application

**Likely questions:**
- "How would you partition a social graph for 1 billion users?"
- "Design a URL shortener that handles 100K writes/sec. How do you shard the database?"
- "You're seeing hot partition issues in Cassandra. How do you diagnose and fix it?"
- "How does consistent hashing help when you add/remove nodes from a cluster?"

**What interviewers evaluate:**
- Do you know the difference between hash and range partitioning and when to use each?
- Can you explain the resharding problem (modulo fails) and why consistent hashing solves it?
- Do you know how to handle hot keys (write sharding, random suffix)?
- Can you reason about scatter-gather cost for cross-shard queries?

**Principal-level signal:**
> "Partition key selection is an early, hard-to-reverse decision. For a time-series system, range partitioning by time enables efficient range queries but needs hot-partition protection (write sharding or pre-splitting). For a user store, hash + consistent hashing gives uniform write distribution at the cost of range queries. At FAANG scale, the real challenge is often hot keys — a celebrity's post generates millions of writes per second to one logical key. The solution is not a better partitioning strategy; it's application-level fan-out: write to N random shards, read-merge at the application layer."
