# Quorum Mechanics

> **`R + W > N` is a sentence, not a design.**
>
> The inequality tells you the read and write sets overlap. It says nothing about what happens when a replica is down, a hint is waiting, or the "quorum" is sloppy — which is most of the time in a real cluster.

**Scale of the worked example:** 5 nodes · replication factor 3 · 10K writes/s · 40K reads/s<br>
**Target:** Principal / Staff Engineer — Dynamo-style stores, Cassandra, DynamoDB, Kafka ISR, consensus quorums<br>
**Decision:** N, R, W per operation, and the repair path when a replica misses a write<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Replication patterns](replication-patterns.md) · [CAP and PACELC](cap-and-pacelc.md) · [Consistency models](consistency-models.md) · [Failure detection](failure-detection-and-recovery.md)

> [!NOTE]
> **How to read the numbers.** The node counts, rates, and availability figures are **stated assumptions** chosen so the arithmetic is checkable. The behaviour described follows the Dynamo paper and Cassandra's documented consistency levels; other stores use different names for the same mechanics.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain what the inequality does and does not buy |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-overlap-argument) + [Level 2](#level-2--the-repair-path) | Choose N, R, W and design the repair |
| **🧠 45 minutes** | The full page + [the sloppy-quorum trap](#33-sloppy-quorum-breaks-the-inequality) | Defend availability, latency, and repair cost |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The overlap argument
- [ ] The availability arithmetic
- [ ] Read repair
- [ ] Hinted handoff
- [ ] Sloppy quorum
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A replicated store must decide how many replicas must acknowledge a write (W) and how many must answer a read (R). The rule `R + W > N` guarantees that the read set and write set share at least one replica, so a read can see the latest write. Teams apply the rule, set `R = W = 2` on `N = 3`, and assume they have strong consistency.

**Solution.** The inequality is necessary but not sufficient. It assumes the read and write sets are drawn from the **same N owners**, that the newest version wins deterministically, and that no repair is pending. Sloppy quorums, hinted handoff, and last-write-wins each break one of those assumptions. Design the repair path — read repair, hinted handoff, anti-entropy — as part of the consistency level, not as an afterthought.

**Hardest part.** Choosing W for availability without silently giving up the overlap. `W = 1` is the most available and the least durable; `W = N` is the most durable and fails when any node is down. The middle is a real trade with a real number.

**One sentence.** *A quorum is a promise about intersection; repair is the promise that the intersection eventually converges.*

> [!IMPORTANT]
> Quorum reads and writes are **not** consensus. They give you a deterministic latest-value read for one key, given strict quorums and a sound conflict rule. They do not give you compare-and-set, multi-key atomicity, or serializability. Those need Paxos, Raft, or a transaction protocol layered on top.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Replicas | **N = 3** | Tolerates one failure without losing the overlap |
| Write quorum | **W = 2** | Acknowledged by a majority; survives one node down |
| Read quorum | **R = 2** | Overlaps the write set: 2 + 2 > 3 |
| Quorum availability at 99% nodes | **99.97%** | Versus 97.03% for `W = 3`, versus 99.9999% for `W = 1` |
| Read latency | **2nd fastest of 3** | The quorum waits for an order statistic, not the slowest replica |

---

## The Big Picture

```mermaid
flowchart LR
    C[Client] -->|write| L[Coordinator]
    L --> R1[(Replica 1)]
    L --> R2[(Replica 2)]
    L --> R3[(Replica 3<br/>DOWN)]
    R1 -->|ack| L
    R2 -->|ack| L
    L -->|hint stored<br/>on R1| H[(Hint)]
    C -->|read R=2| L2[Coordinator]
    L2 --> R1
    L2 --> R3
    R1 -->|newest| L2
    R3 -->|stale| L2
    L2 -->|read repair| R3

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class C client
    class L,R1,R2 write,storage
    class L2,R3 read
    class H storage
```

**What to notice:** the write succeeded on two of three replicas and the third got a **hint**. The read still meets `R = 2`, sees one stale value, and repairs it. The inequality held even though a replica was down — because the coordinator counted the hint as a write, which is exactly where the guarantee gets subtle.

### Follow One Write With One Replica Down

| Time | What happens | Where |
|---|---|---|
| **T+0** | Client writes `cart:42` with `W = 2` | Client |
| **T+2 ms** | Coordinator sends to replicas 1, 2, 3 | Coordinator |
| **T+3 ms** | Replica 3 is unreachable; failure detector marks it down | Replica 3 |
| **T+4 ms** | Coordinator writes a hint for replica 3 on replica 1 | Replica 1 |
| **T+6 ms** | Replicas 1 and 2 acknowledge; write returns success | Coordinator |
| **T+8 ms** | Read with `R = 2` hits replicas 1 and 3 | Coordinator |
| **T+12 ms** | Replica 1 returns the new value, replica 3 the stale one | Readers |
| **T+13 ms** | Coordinator returns the newest and schedules a repair to replica 3 | Read path |
| **T+3 h** | Replica 3 returns; the hint is replayed | Hinted handoff |

**What to notice:** the write was acknowledged without replica 3, the read still succeeded, and the stale value was repaired on the read path. Every one of those steps is a design decision with a failure mode.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Availability vs durability** | `W = 2` because "majority" | Compute the availability of each W; choose per operation |
| 2 | **Stale replicas** | "Anti-entropy will fix it" | Read repair on the hot path, anti-entropy for cold data |
| 3 | **Sloppy quorum** | "We stayed available" | The overlap guarantee is suspended; reconcile before claiming consistency |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you know that `R + W > N` is an *intersection* argument, and that intersection only holds for strict quorums over the same replica set with a deterministic conflict rule. Say those three preconditions or the answer is incomplete.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why does R + W > N guarantee an overlap?</summary>

The read set has R members and the write set has W, both drawn from N replicas. If R + W > N, the two sets cannot be disjoint — by the pigeonhole principle, they share at least one replica. That shared replica has the write, so the read can see it.

</details>

<details>
<summary>What does the inequality not guarantee?</summary>

That the shared replica has the **newest** value. It might have an older value than another replica in the read set; the coordinator must pick the newest deterministically, which requires versions, timestamps, or vector clocks. It also assumes strict quorums over the same owners and no pending repair.

</details>

<details>
<summary>What is the one-sentence test?</summary>

Ask which replica is guaranteed to hold the newest write and how the coordinator knows it is the newest. If the answer is "the one with the latest timestamp", ask what happens when two clocks disagree.

</details>

---

## Level 1 — The Overlap Argument

### 1.1 The Inequality and Its Three Preconditions

```text
R + W > N   ->   the read set and the write set intersect

Preconditions:
  1. strict quorum    - reads and writes go to the N owners of the key
  2. deterministic    - the coordinator can order versions, not just timestamps
  3. no pending gap   - a write counted as acknowledged is readable, including hints
```

Drop any one and the inequality still holds arithmetically while the guarantee does not.

### 1.2 Choosing R and W

| Configuration | Overlap | Write availability | Read availability | Use for |
|---|---|---|---|---|
| `R=1, W=1` | No | Highest | Highest | Session state, caches, presence |
| `R=2, W=2` | Yes | High | High | The default for "consistent enough" |
| `R=3, W=1` | Yes | Highest | Lowest | Read-latency-tolerant, write-heavy |
| `R=1, W=3` | Yes | Lowest | Highest | Durable writes, fast reads |
| `R=2, W=3` | Yes | Lowest | High | Audit, ledgers, small data |
| `R=3, W=3` | Yes | Lowest | Lowest | Configuration where correctness dominates |

**The common choice is `R = 2, W = 2` on `N = 3`.** It survives one node failure for both reads and writes, and it is the cheapest configuration that still overlaps.

### 1.3 The Availability Arithmetic

Assume each node is available 99% of the time, independently.

```text
W = 1:  P(at least 1 of 3 up)  = 1 - 0.01^3            = 99.9999%
W = 2:  P(at least 2 of 3 up)  = 0.99^3 + 3 x 0.99^2 x 0.01
                                = 0.970299 + 0.029403   = 99.9702%
W = 3:  P(all 3 up)            = 0.99^3                = 97.0299%
```

| W | Availability | Durability | Latency |
|---|---:|---|---|
| 1 | 99.9999% | One copy | Fastest node |
| 2 | 99.9702% | Two copies | Second-fastest node |
| 3 | 97.0299% | Three copies | Slowest node |

The jump from `W = 2` to `W = 3` costs **2.94 percentage points of availability** — about 10.7 days a year at 99% nodes — to gain one replica copy. That is the trade the phrase "write to all replicas" hides.

> [!WARNING]
> The calculation assumes independent failures. Correlated failures — a rack, an AZ, a network partition, a bad deploy — make the real availability lower than the product of per-node probabilities. Model the failure domain, not the node.

### 1.4 Quorum Is Not Consensus

| Property | Quorum read/write | Consensus (Raft, Paxos) |
|---|---|---|
| Latest-value read for one key | Yes, with strict quorum | Yes |
| Compare-and-set | No (needs Paxos or LWT) | Yes |
| Multi-key atomicity | No | Yes, with a transaction layer |
| Leader election | No | Yes |
| Cost | R or W responses | Two round trips plus a commit |
| Failure with a minority | Depends on level | Rejects writes, keeps safety |

Cassandra's lightweight transactions use Paxos underneath precisely because a quorum read/write cannot do compare-and-set. When an interviewer asks for "a lock", a quorum is not the answer.

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why is a quorum write latency the W-th fastest replica rather than the slowest?</summary>

Because the coordinator only needs W acknowledgements. It can return as soon as the W-th fastest responds; the remaining replicas continue in the background. With `W = 2` on `N = 3`, the latency is the second order statistic, which is lower and less variable than the maximum.

</details>

<details>
<summary>At 10K writes/s and 40K reads/s, what does R = W = 2 cost in replica operations?</summary>

Writes: 10,000 × 2 = 20,000 replica writes/s. Reads: 40,000 × 2 = 80,000 replica reads/s. Total 100,000 replica operations/s, before repair. If a node handles 30,000 operations/s, that is 3.3 nodes of capacity — so a 3-node cluster at RF 3 is already near its limit, and read repair adds more.

</details>

---

## Level 2 — The Repair Path

### 2.1 Read Repair

When a read returns multiple versions, the coordinator returns the newest and repairs the stale replicas.

| Mode | How it works | Cost | When |
|---|---|---|---|
| **Blocking** | Repair before returning to the client | Adds a write round trip to the read | Strong read guarantees |
| **Async** | Return immediately, repair in the background | No read latency; a window of staleness | The default |
| **Digest read** | Compare hashes first, fetch full data only on mismatch | Saves bandwidth; one extra round trip | Large values |

```text
Read R = 2 from replicas 1 and 3:
  R1 -> version 7, value A
  R3 -> version 5, value B
  coordinator returns version 7
  coordinator writes version 7 to R3

If the client had read R = 1 and hit R3:
  it would have returned version 5, and no repair would have run.
```

**The limitation:** read repair only repairs what is read. A row that is never read stays stale until anti-entropy or hinted handoff fixes it. Hot data converges quickly; cold data can stay divergent for days.

### 2.2 Hinted Handoff

When a replica is down, the coordinator stores a hint and replays it when the replica returns.

| Parameter | Meaning | Failure mode |
|---|---|---|
| **Hint window** | How long hints are kept (for example 3 hours) | Beyond it, the write is lost until anti-entropy |
| **Hint storage** | Local disk on the coordinator | Coordinator loss loses the hint |
| **Replay rate** | Throttled to avoid a storm | Slow convergence; a stale replica serves reads for hours |
| **Tombstone interaction** | Deletes become tombstones | Replaying old hints can resurrect deleted data if ordering is wrong |

```text
Node 3 down for 3 hours at 10K writes/s
Hints stored = 10,800 s x 10,000 = 108,000,000 operations
At 200 B average = 21.6 GB of hints on peers
Replay at 5,000 ops/s = 21,600 s = 6 hours to catch up
```

That is the number teams miss. A three-hour outage produces six hours of replay, during which the cluster is doing extra work and the repaired replica is behind. Hint replay is a **capacity event**, not a background detail.

### 2.3 Anti-Entropy

Merkle trees compare replica hashes and repair the differences.

| Property | Read repair | Hinted handoff | Anti-entropy |
|---|---|---|---|
| Trigger | A read | A write to a down replica | A scheduled scan |
| Scope | The rows read | The writes missed | The whole keyspace |
| Latency | On the read path | Background | Background, expensive |
| Covers cold data | No | Partially | Yes |
| Cost | Proportional to reads | Proportional to outage | Proportional to data size |

The three are complementary. Read repair handles the hot path cheaply; hinted handoff handles short outages precisely; anti-entropy is the backstop that guarantees eventual convergence.

### 2.4 The Consistency-Level Names

| Name | Meaning | Trap |
|---|---|---|
| **ONE** | One replica | No overlap with `W = 1`; stale reads common |
| **QUORUM** | Majority of all replicas | Cross-region latency if replicas span regions |
| **LOCAL_QUORUM** | Majority in the local datacenter | Does not overlap with a remote write |
| **EACH_QUORUM** | Majority in every datacenter | Writes fail if any datacenter lacks a majority |
| **ALL** | Every replica | Fails during any single-node outage |
| **SERIAL** | Paxos round for compare-and-set | Four round trips; contention causes aborts |

`LOCAL_QUORUM` is the most commonly misused. It is fast, and it is **not** globally consistent: a write in `us-east` and a read in `eu-west` are quorums over different replica sets, so there is no guaranteed overlap.

### Checkpoint 3 — The Design

<details>
<summary>Why does LOCAL_QUORUM not satisfy R + W > N globally?</summary>

Because N is the full replica set across datacenters, while LOCAL_QUORUM counts only the local datacenter's replicas. A local quorum in one region and a local quorum in another can be disjoint when the replication factor per region is less than a global majority. The inequality is evaluated against different sets, so the pigeonhole argument does not apply.

</details>

<details>
<summary>What happens to a read that hits a replica with a pending hint?</summary>

It returns the value it has, which may be stale, because the hint has not been applied yet. The coordinator may return a newer value from another replica in the read set and repair this one, or it may not, depending on R. This is why hinted handoff preserves availability but not freshness for reads that do not overlap the write set.

</details>

---

## Level 3 — The Deep Dives

### 3.1 The Order Statistics of Quorum Latency

A quorum does not wait for the slowest replica; it waits for the W-th or R-th fastest.

```text
N = 3, single-replica latency: p50 = 2 ms, p99 = 20 ms

W = 1: latency = min of 3   -> p50 ~ 1.5 ms, p99 well below 20 ms
W = 2: latency = 2nd of 3   -> p50 ~ 2 ms,   p99 below the max
W = 3: latency = max of 3   -> p99 at or above 20 ms, plus the slowest tail

The tail of a quorum is the tail of an order statistic, not of one node.
```

This is why "quorum writes are slow" is only half true. `W = 2` is usually close to the median, and `W = 3` is where the tail lives. The surprising part is the **variance**: with three replicas, the chance that at least one is slow is high, so `W = 3` inherits the worst tail of three independent draws.

### 3.2 Read Repair in Practice

A production read path usually does a **digest read** first:

```text
1. Send digest request to R replicas (hash of the row, not the row)
2. Collect R digests
3. If all equal -> return the value from one replica
4. If they differ -> fetch the full row from the replicas that differ
5. Return the newest; asynchronously write it to the stale replicas
```

| Decision | Option | Consequence |
|---|---|---|
| Repair timing | Blocking | Strong read, higher latency |
| | Async | Lower latency, a window of staleness |
| Digest granularity | Row | One round trip for large rows |
| | Column family | More precise repair, more requests |
| Repair scope | Read set only | Hot data converges; cold data waits |
| | Full scan | Expensive; use anti-entropy instead |

**The rule:** if a read must be fresh, make the repair blocking and use a quorum that overlaps. If it may be stale, say so in the API contract rather than hoping.

### 3.3 Sloppy Quorum Breaks the Inequality

A sloppy quorum writes to the first N healthy nodes, which may not be the N owners of the key. That is how Dynamo-style systems stay available during a partition. It is also why `R + W > N` no longer guarantees overlap.

```text
Owners of key K:   nodes 1, 2, 3
Partition:         nodes 1 and 2 unreachable
Sloppy write:      nodes 4, 5, 6 accept the write, with hints for 1, 2
Read with R = 2:   coordinator asks 1, 2, 3 -> gets stale values or failures
                   the write is invisible until the hints are replayed
```

The system chose availability. The price is that a read can miss a recent write, and the API must expose that possibility — a "read with consistency" parameter, a read-your-writes token, or a client-side retry after the partition heals.

> [!WARNING]
> If a product requirement says "never lose a write", sloppy quorum plus last-write-wins is the wrong combination. The write is not lost in the sense of disappearing, but it can be overwritten by a concurrent write with a later timestamp before the hint is replayed. Availability was preserved; the data was not.

### 3.4 Sizing a Quorum for a Real Cluster

```text
Inputs:
  writes/s                 = 10,000
  reads/s                  = 40,000
  N                        = 3
  R = 2, W = 2
  node capacity            = 30,000 ops/s
  headroom                 = 40%

Replica ops/s:
  writes  10,000 x 2       = 20,000
  reads   40,000 x 2       = 80,000
  repair  ~10% of reads    =  8,000
  total                     = 108,000 ops/s

Nodes needed = 108,000 / (30,000 x 0.6) = 6 nodes
With RF 3, that is two replicas of the keyspace, not one.
```

The arithmetic is the reason RF 3 on a 3-node cluster is a lab configuration, not a production one. You need enough nodes that a quorum survives a failure **and** has headroom for repair.

### 3.5 Multi-Region Quorums

| Strategy | Write latency | Read latency | Consistency | Failure behaviour |
|---|---|---|---|---|
| **Global QUORUM** | Cross-region RTT | Cross-region RTT | Global overlap | Minority region fails |
| **LOCAL_QUORUM** | Local | Local | Per-region only | Region isolation, divergent reads |
| **EACH_QUORUM** | Slowest region | Local | Per-region majorities | Any region without a majority blocks writes |
| **Local write + async global** | Local | Local | Eventual across regions | Best availability, weakest guarantee |

The pattern that usually wins: **LOCAL_QUORUM for reads, LOCAL_QUORUM for writes, async replication across regions, and a read-your-writes token for users who cross regions.** It keeps the latency local and makes the cross-region window explicit instead of pretending it does not exist.

### Checkpoint 4 — The Deep Dive

<details>
<summary>A team moves from QUORUM to LOCAL_QUORUM to cut latency. What must they add?</summary>

A way to handle cross-region staleness: a read-your-writes token so a user who writes in one region and reads in another waits for the replication LSN; a staleness SLO on cross-region replication; and a documented behaviour for a region that is isolated. They must also stop claiming global strong consistency, because the overlap no longer holds across regions.

</details>

<details>
<summary>Why can a hint replay resurrect deleted data?</summary>

Because a delete is a tombstone with a timestamp. If an old write hint is replayed after the delete, and the conflict rule is last-write-wins by timestamp, the older timestamp loses and the delete wins. If the hint carries a later timestamp because it was created later, it can win over the delete. The ordering must be by the original write time, and tombstones must outlive the hint window — which is why `gc_grace_seconds` must exceed the longest expected outage.

</details>

<details>
<summary>What is the difference between a quorum and a consensus commit?</summary>

A quorum is a set of replicas that must respond. A consensus commit is a protocol that orders operations and survives leader failure, typically requiring two round trips and a majority. Quorum read/write gives you a latest-value read; consensus gives you agreement on an ordered log. Confusing them is how teams end up with a "lock" that two clients can hold.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Stale read at QUORUM** | Old value after a successful write | Read-your-writes violations | Retry with higher consistency | Strict quorum + repair |
| **Sloppy quorum hides a write** | "My change disappeared" | Divergence counter | Replay hints, anti-entropy | Expose consistency level |
| **Hint replay storm** | Latency spike after an outage | Replay queue depth, CPU | Throttle replay | Cap hint window; rate limit |
| **Tombstone buildup** | Reads time out; disk grows | Tombstone count per read | Force compaction | TTLs; `gc_grace` sizing |
| **Quorum unavailable** | Writes fail during a partition | Error rate by consistency level | Fail over, degrade to ONE | RF and AZ spread |
| **LWW data loss** | An edit vanished | Audit gap | Restore from history | Version vectors |
| **LOCAL_QUORUM cross-region** | A user sees their old profile | Cross-region staleness metric | Token wait | Read-your-writes token |

**The pattern:** quorum failures look like freshness bugs, not availability bugs. The user rarely sees "the cluster lost quorum"; they see yesterday's value.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Replica operations** (first) | CPU saturation on all nodes | Reduce R or W for non-critical reads; add nodes |
| Repair amplification | Repair traffic competes with serving | Digest reads; sampling; off-peak anti-entropy |
| Hint volume | Disk and replay backlog | Shorter hint window; faster failure detection |
| Cross-region quorum | p99 tracks the far region | LOCAL_QUORUM plus tokens |
| Tombstones | Read latency grows with deleted data | TTLs, compaction strategy |
| Coordinator fan-out | Connection and queue limits | Request coalescing; client-side caching |

**The first bottleneck is replica operations per second.** At 10× traffic, `R = 2` and `W = 2` turn 50K client operations into 500K replica operations. The fix is not a bigger cluster; it is a lower consistency level on the operations that do not need it.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Applying `R + W > N` with sloppy quorum | The sets are not the same owners | Strict quorum or expose staleness |
| Using clocks as versions | Skew and ties pick the wrong value | Version vectors or server-assigned versions |
| Assuming LOCAL_QUORUM is global | Different replica sets | Tokens or global quorum |
| Setting `W = N` for "durability" | Any node down blocks writes | `W = majority` plus repair |
| Forgetting read repair cost | Reads silently become writes | Digest reads; account for repair in capacity |
| Hint window shorter than the outage | Writes are lost until anti-entropy | Window > expected outage; `gc_grace` larger still |
| Calling a quorum a lock | Two clients can both "win" | Paxos/LWT for compare-and-set |

### Spot the Mistake

> A candidate designs a payment ledger with `N = 3`, `R = 2`, `W = 2`, a last-write-wins conflict rule, and a 3-hour hint window. What are the bugs?

<details>
<summary>Answer</summary>

Three. First, LWW on money is unsafe: two concurrent debits with skewed clocks can drop one silently. It needs version vectors or a ledger with unique entries, not a mutable balance. Second, the hint window is shorter than a plausible regional outage, so a write can be lost until anti-entropy — and anti-entropy may not run before the next read. Third, `R = 2, W = 2` gives a latest-value read, not a transaction; a transfer that debits one key and credits another has no atomicity. The ledger needs a single-key transaction or a consensus-backed store.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Replication factor | 3 | 5 | Cross-region durability requires 5 |
| Default read/write | `R = 2, W = 2` | `R = 1, W = 1` | Staleness becomes user-visible |
| Repair mode | Async read repair + anti-entropy | Blocking repair on every read | A read SLO requires freshness |
| Cross-region | LOCAL_QUORUM + token | Global QUORUM | A global invariant requires overlap |
| Conflict rule | Version vectors for user data | LWW | Presence or metrics where loss is acceptable |
| Hint window | 6 hours | 1 hour | Outages exceed 6 hours; then lengthen and add disk |

**The one-way door:** the conflict rule. Changing it later means reconciling every record written under the old rule.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | List the keys and their consistency needs | A table |
| 5–15 | Choose N, R, W per class | Three configurations |
| 15–25 | Compute availability and replica ops/s | Two numbers |
| 25–35 | Design the repair path | Read repair, hints, anti-entropy |
| 35–45 | Write the failure story for a lost write | Six sentences |

**Rubric:** 1 — states the inequality. 2 — names the preconditions. 3 — sizes the cluster. 4 — designs repair and the hint window. 5 — handles sloppy quorum and the conflict rule.

<details>
<summary>Model outline</summary>

Cart: N = 3, R = 2, W = 2, version vectors, async read repair, 6-hour hints. Catalog: N = 3, R = 1, W = 1, LWW acceptable. Ledger: N = 3, R = 2, W = 2 plus a consensus-backed transaction or single-key entries; no LWW. Replica ops at peak: 108K/s, six nodes with 40% headroom. Failure story: a 4-hour partition, 60 GB of hints, replay throttled, a user sees an old cart, a read-repair writes the newer value, and the systemic fix is a longer hint window plus a staleness SLO.

</details>

---

## Interview Simulator

### Q1. "What does R + W > N actually guarantee?"

<details>
<summary>Model answer</summary>

It guarantees that the read set and write set intersect, so at least one replica in the read set has seen the write. It does not guarantee that replica has the newest value, and it assumes strict quorums over the same owners and a deterministic conflict rule. With sloppy quorums or last-write-wins, the intersection can exist and still return the wrong value.

</details>

**What earns the point:** the three preconditions, not just the inequality.

### Q2. "Why not set W = N for durability?"

<details>
<summary>Model answer</summary>

Because availability collapses. At 99% per node, `W = 3` of `N = 3` is 97.03% available, versus 99.97% for `W = 2`. That is roughly 10.7 days a year where a single node failure blocks writes. Durability comes from replication plus repair, not from requiring every replica on the write path.

</details>

**What earns the point:** the availability arithmetic and repair as the durability mechanism.

### Q3. "How does read repair work, and when does it fail?"

<details>
<summary>Model answer</summary>

The coordinator reads R replicas, compares versions, returns the newest, and writes it back to the stale ones — blocking or async. It fails for data that is not read: a cold row stays stale until anti-entropy. It also adds write amplification to the read path, so it has to be in the capacity model.

</details>

**What earns the point:** the cold-data limitation and the cost.

### Q4. "A region is isolated for four hours. Walk me through what happens."

<details>
<summary>Model answer</summary>

With strict quorum and RF 3 spread across regions, the minority region cannot form a quorum, so writes fail there and reads may serve stale or fail depending on the level. With sloppy quorum, writes land on healthy nodes with hints and reads can miss them until replay. When the region returns, hints replay at a throttled rate; four hours at 10K writes/s is 144M operations, tens of gigabytes, and hours of replay. During that window the cluster runs hot and the repaired replicas are behind, so I would raise the hint window above the expected outage and monitor replay lag as an SLO.

</details>

**What earns the point:** both quorum modes, the hint volume, and the replay window.

### Q5. "How would you implement compare-and-set?"

<details>
<summary>Model answer</summary>

Not with a quorum read plus a quorum write — two clients can both read the old value and both write. I would use a consensus-backed compare-and-set: Paxos via Cassandra LWT with `SERIAL`, a Raft-backed store such as etcd, or a database with a conditional update. The cost is at least one extra round trip and contention aborts, which is why it belongs on the operations that actually need mutual exclusion.

</details>

**What earns the point:** naming the protocol and rejecting the quorum shortcut.

### Interviewer Interrupt

> **Interviewer:** "Our Cassandra cluster uses QUORUM everywhere and we still saw a stale read. How?"

<details>
<summary>Model answer</summary>

Several ways. QUORUM is a majority of the **replicas for that partition**, and if the cluster spans regions with an RF that does not put a majority in one place, the sets can behave unexpectedly. More often: the read hit a replica with a pending hint, or the write used a lower consistency level on a different code path, or the conflict rule was LWW and the "newer" value had a skewed timestamp. I would check the consistency level actually used per request, the pending-hint metric, and the clock sync before blaming the level itself.

</details>

---

## Flashcards

<details>
<summary>What does R + W > N guarantee?</summary>

That the read set and write set intersect, so a read can see the latest write — given strict quorums, the same owners, and a deterministic conflict rule.
</details>

<details>
<summary>What are the three preconditions of the overlap guarantee?</summary>

Strict quorum over the N owners, a deterministic way to order versions, and no pending gap such as an unreplayed hint.
</details>

<details>
<summary>What is the availability of W = 2 of N = 3 at 99% per node?</summary>

99.97%. W = 3 is 97.03%, and W = 1 is 99.9999%.
</details>

<details>
<summary>Why is quorum latency the W-th fastest replica?</summary>

The coordinator only needs W acknowledgements, so it returns when the W-th fastest responds and lets the rest finish in the background.
</details>

<details>
<summary>What does read repair do?</summary>

Compares versions across the read set, returns the newest, and writes it back to stale replicas — blocking or asynchronously.
</details>

<details>
<summary>What is the limitation of read repair?</summary>

It only repairs data that is read. Cold rows stay stale until anti-entropy.
</details>

<details>
<summary>What is hinted handoff?</summary>

A write intended for a down replica is stored as a hint on another node and replayed when the replica returns.
</details>

<details>
<summary>Why does sloppy quorum break R + W > N?</summary>

Because the write lands on non-owner nodes, so a read quorum of owners can be disjoint from the write set until hints are replayed.
</details>

<details>
<summary>What does LOCAL_QUORUM not guarantee?</summary>

Global overlap. A local quorum in one region and another in a different region can be disjoint.
</details>

<details>
<summary>Why is a quorum not a lock?</summary>

Two clients can both read the old value and both write. Compare-and-set needs Paxos, Raft, or a conditional write.
</details>

<details>
<summary>How large is the hint backlog after a 3-hour outage at 10K writes/s?</summary>

108 million operations, roughly 21.6 GB at 200 bytes each, and hours of throttled replay.
</details>

<details>
<summary>Why must gc_grace exceed the hint window?</summary>

Otherwise tombstones can be purged before old hints replay, and the replay can resurrect deleted data.
</details>

---

## One-Screen Cheat Card

```text
OVERLAP
  R + W > N
  requires strict quorum + same owners + deterministic version order

CHOOSE
  R=2 W=2 N=3   default, survives one node down
  R=1 W=1       fastest, no overlap
  R=1 W=3       durable write, fragile
  R=3 W=3       correctness, lowest availability

AVAILABILITY at 99%/node
  W=1  99.9999%
  W=2  99.9702%   <- sweet spot
  W=3  97.0299%

LATENCY
  quorum waits for the W-th / R-th fastest, not the max
  W=3 inherits the worst tail of three draws

REPAIR
  read repair   hot data, cost on the read path
  hints         short outages, replay is a capacity event
  anti-entropy  cold data, Merkle trees, expensive

TRAP
  sloppy quorum -> overlap suspended
  LOCAL_QUORUM  -> no global overlap
  LWW           -> silent loss on clock skew
  quorum != consensus

NUMBERS
  3h outage @ 10K/s = 108M hints ~ 21.6 GB
  replay at 5K/s = 6 hours
  R=W=2 doubles every client operation
```

---

## Glossary

| Term | Meaning |
|---|---|
| **N** | Replication factor; the number of replicas that own a key |
| **R** | Number of replicas a read must hear from |
| **W** | Number of replicas a write must be acknowledged by |
| **Strict quorum** | Reads and writes go only to the N owners of the key |
| **Sloppy quorum** | Writes go to the first N healthy nodes, not necessarily the owners |
| **Read repair** | Writing the newest version back to stale replicas during a read |
| **Hinted handoff** | Storing a write for a down replica and replaying it on return |
| **Anti-entropy** | Background comparison and repair using Merkle trees |
| **Tombstone** | A delete marker that must outlive the repair window |
| **Order statistic** | The k-th smallest of a set; quorum latency is one of these |
| **LWT** | Lightweight transaction; Cassandra's Paxos-based compare-and-set |

---

## One-Minute Recall

1. What is the inequality?
2. What are its three preconditions?
3. What is the availability of W = 2 of 3 at 99%?
4. What does read repair not fix?
5. How many hints does a 3-hour outage at 10K writes/s create?
6. What does LOCAL_QUORUM not give you?

<details>
<summary>Answers</summary>

1. R + W > N. 2. Strict quorum, deterministic version order, no pending gap. 3. 99.97%. 4. Data that is never read. 5. 108 million, about 21.6 GB. 6. Global overlap across regions.

</details>

### Teach-Back Challenge

Explain to a new engineer, without notes, why `R = 2, W = 2, N = 3` can still return a stale value.

<details>
<summary>Model answer</summary>

The inequality guarantees that the read set and write set share a replica, not that the shared replica has the newest value. If the newest write is on replica 1 and the read hears from replicas 2 and 3, the overlap replica 2 may be one version behind, and the coordinator picks the newest of what it sees — which is still stale. The guarantee only becomes a latest-value read when the coordinator can order versions and when every acknowledged write is actually readable, including hints. With sloppy quorum or an unreplayed hint, even the overlap can be missing.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the overlap
- [ ] 3 — I can choose N, R, W
- [ ] 4 — I can defend the availability and repair cost
- [ ] 5 — I can handle the sloppy-quorum follow-up

---

## Related

- [Replication patterns](replication-patterns.md) — where quorums sit among topologies
- [CAP and PACELC](cap-and-pacelc.md) — the partition and latency trade
- [Consistency models](consistency-models.md) — what a latest-value read is and is not
- [Raft consensus](raft-consensus.md) — majority quorums with an ordered log
- [Paxos and consensus variants](paxos-and-consensus-variants.md) — the protocol behind LWT
- [Failure detection](failure-detection-and-recovery.md) — how a node becomes "down"
- [CRDTs](crdts-and-conflict-resolution.md) — the alternative to LWW repair
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for these numbers

---

*Calibrated to: Principal Engineer storage interviews — the overlap and its preconditions, the availability arithmetic, and the repair path that makes the promise true.*
