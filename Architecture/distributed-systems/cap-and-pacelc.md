# CAP and PACELC: The Decision Table

> **Partitions are rare. Latency is every request.**
>
> Most teams quote CAP once, choose "AP", and never revisit the bill. PACELC is the version you can actually design against, because it prices the choice you make on a normal Tuesday.

**Scale of the worked example:** 3 regions · 80 ms cross-region RTT · 40K reads/s · 6K writes/s<br>
**Target:** Principal / Staff Engineer — multi-region design, storage selection, per-operation consistency<br>
**Decision:** the consistency position per operation, and what the system does during a partition<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Consistency models](consistency-models.md) · [Replication patterns](replication-patterns.md) · [Multi-region distribution](multi-region-distribution.md) · [Quorum mechanics](quorum-mechanics.md)

> [!NOTE]
> **How to read the numbers.** The RTTs, throughputs, and partition frequency are **stated assumptions** for a three-region commerce platform. Latency figures are typical public-cloud inter-region ranges and vary by provider, pair, and time of day. Vendor classifications describe **typical configuration**, not a fixed property of the product.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | State the real CAP choice and the PACELC cost |
| **⏱️ 10 minutes** | [Level 1](#level-1--what-cap-actually-says) + [Level 2](#level-2--the-decision-table) | Place every operation on the map |
| **🧠 45 minutes** | The full page + [the per-operation map](#34-the-per-operation-map) | Defend a mixed-consistency design |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] What CAP actually says
- [ ] PACELC and the latency bill
- [ ] The decision table
- [ ] Per-operation consistency
- [ ] Partition behaviour
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** CAP is quoted as "pick two of three", which is wrong twice over. Partition tolerance is not optional — the network will partition whether you choose it or not — and the choice is not global. A single system can be CP for checkout and AP for the catalog, because the requirement is per operation, not per database.

**Solution.** Use **PACELC**: if there is a **P**artition, choose **A** or **C**; **E**lse, in normal operation, choose **L**atency or **C**onsistency. That second clause is the one that governs 99.99% of requests, because it prices synchronous replication, cross-region quorums, and read-your-writes waits.

**Hardest part.** Admitting what you are buying. A CP design pays latency on every request to be correct during a rare partition. An AP design pays conflict handling on every write to stay available during that same partition. Neither is free, and neither is a default.

**One sentence.** *CAP tells you what happens when the network breaks; PACELC tells you what you paid for it the rest of the year.*

> [!IMPORTANT]
> **P is not a choice.** Every distributed system must tolerate partitions. The only decision is what each operation does when one occurs: refuse the request (CP) or serve a possibly stale or divergent answer (AP). "We chose AP" is not an architecture; it is a promise to handle conflicts.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Cross-region RTT | **80 ms** | The minimum added cost of one synchronous remote write |
| Quorum commit latency | **+80 ms p50** | One RTT to the second-fastest replica, not to all |
| Single-region p99 | **5 ms** | What you give up on the normal path |
| Partition time | **~60 min/year (0.01%)** | The event you are insuring against |
| Cost ratio | **~8,800×** | You pay the latency every request to protect 0.01% of the time |

---

## The Big Picture

```mermaid
flowchart LR
    R[Request] --> P{Partition?}
    P -->|yes| C1{Consistent<br/>or available?}
    C1 -->|consistent| CP[Reject minority<br/>CP]
    C1 -->|available| AP[Serve stale<br/>AP]
    P -->|no| C2{Latency<br/>or consistency?}
    C2 -->|latency| EL[Async, stale reads<br/>EL]
    C2 -->|consistency| EC[Sync quorum<br/>EC]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class R client
    class P,C1,C2 storage
    class CP,EC write
    class AP,EL read
```

**What to notice:** there are two decisions, not one. The right branch — latency versus consistency in normal operation — is taken on almost every request and is the one teams forget to price.

### Follow One Cross-Region Write

| Time | What happens | Where |
|---|---|---|
| **T+0** | Checkout writes an order in `us-east-1` | App |
| **T+1 ms** | Local write applied; row locked | Primary |
| **T+2 ms** | Synchronous replica in `us-west-2` must acknowledge | Replication |
| **T+82 ms** | Acknowledgment returns after one RTT | Replication |
| **T+83 ms** | Commit acknowledged to the client | App |
| **T+84 ms** | Read replica in `eu-west-1` applies the change | Replication |
| **T+120 ms** | A European user's read now sees the order | Read path |

**What to notice:** the client waited 83 ms instead of 2 ms — not because anything failed, but because correctness was purchased. The European read was still 120 ms behind, so "we replicate synchronously" did not make every read current.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **What does "C" mean?** | ACID consistency | Linearizability — a single, real-time order of operations |
| 2 | **Which side serves during a partition?** | "The majority" | The side that can preserve the invariant; the minority rejects writes and says so |
| 3 | **How do you get both?** | "Use a globally consistent database" | Split by operation: CP where the invariant lives, AP with bounded staleness elsewhere |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can name the consistency model **per operation** and describe the partition behaviour in user terms. "We use DynamoDB, so we're AP" fails the follow-up: which operation, with which read mode, and what does the user see during a partition?

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is "pick two of three" a misleading summary of CAP?</summary>

Because partition tolerance is not optional. A distributed system either experiences partitions or is not distributed. The real theorem is conditional: **when** a partition occurs, you cannot guarantee both linearizability and availability for every request. The design choice is which requests to refuse or degrade.

</details>

<details>
<summary>What does PACELC add?</summary>

The "else" clause. When there is no partition — almost all the time — the choice is between latency and consistency. That is where synchronous replication, cross-region quorums, and read-your-writes waits are decided, and it is the cost you actually pay.

</details>

<details>
<summary>What is the one-sentence test for an AP claim?</summary>

Ask what happens when two regions accept conflicting writes. If the answer is not a written conflict-resolution rule, the system is not AP — it is inconsistent by accident.

</details>

---

## Level 1 — What CAP Actually Says

### 1.1 The Precise Statement

In an asynchronous network where messages may be lost or delayed, a distributed data store cannot guarantee all three of:

| Property | Meaning | Common misreading |
|---|---|---|
| **Consistency** | Linearizability: every read sees the latest completed write, in real-time order | "ACID C" — constraints and foreign keys |
| **Availability** | Every request to a non-failing node returns a non-error response in bounded time | "Uptime" or "the service is up" |
| **Partition tolerance** | The system continues to operate despite dropped messages between nodes | "We can choose not to have partitions" |

Two clarifications that matter in interviews:

- **Availability in CAP is not latency.** A system that answers in 30 seconds is "available" if it answers; a system that returns an error to preserve consistency is not.
- **Consistency in CAP is not ACID.** ACID's C is about invariants and constraints within a transaction. CAP's C is about a single-copy illusion across nodes.

### 1.2 The Partition Decision

```text
Partition between region A and region B.

CP:  the minority side rejects writes with an error.
     Reads may also be refused or served stale, depending on the design.
     The invariant survives; some users see failures.

AP:  both sides accept writes.
     The system must reconcile when the partition heals.
     Users see success; some writes are later merged, overwritten, or flagged.
```

Neither branch is "better". The choice is which failure the product can tolerate: a rejected write or a wrong answer.

### 1.3 The Availability Arithmetic

```text
99.99% availability  = 52.6 minutes downtime per year
99.9%  availability  = 8.76 hours downtime per year
Difference           = 8.2 hours per year

Cross-region synchronous dependency:
  one region slow  -> writes block or fail in all regions
  a regional outage becomes a global write outage
```

A single-region primary with an async replica is highly available for reads and fragile for writes. A cross-region synchronous quorum is fragile in a different way: it converts one region's latency into every region's latency.

### 1.4 Why PACELC Is the Useful Version

| Clause | Question | When it applies | What it costs |
|---|---|---|---|
| **P → A or C** | During a partition, refuse or diverge? | Rare | The event itself |
| **E → L or C** | Normally, fast or current? | Every request | Latency on 100% of traffic |

The asymmetry is the whole argument. If a partition consumes roughly 0.01% of the year and a synchronous commit adds 80 ms to every write, you are paying for the rare event on every request. That can be the right trade — for money, it usually is — but it must be a trade, not an accident.

> **The board question:** would you rather fail 1% of writes for an hour a year, or show one customer a stale balance every day? Both are defensible. Only one of them has an owner.

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why does a three-region quorum commit add one RTT rather than two?</summary>

Because the commit only needs a majority, not every replica. With three regions, the leader plus the nearer of the two followers forms a quorum, so the wait is the round trip to the second-fastest replica. The far region acknowledges later, off the critical path. This is why quorum latency tracks the **second**-nearest region, not the farthest.

</details>

<details>
<summary>At 6,000 writes/s, what does an extra 80 ms of commit latency cost in concurrency?</summary>

By Little's Law, in-flight writes = 6,000 × 0.08 = 480 concurrent writes, versus 12 at 2 ms. That is 40× more connections, locks, and memory held per second. The latency number is small; the concurrency and pool implications are not.

</details>

---

## Level 2 — The Decision Table

### 2.1 The Table to Memorise

| Position | Partition behaviour | Normal behaviour | Typical configuration | Use for |
|---|---|---|---|---|
| **PC/EC** | Reject minority writes | Synchronous quorum | Spanner, CockroachDB, etcd, ZooKeeper, Kafka `acks=all` + `min.insync=2` | Money, inventory, locks, metadata |
| **PC/EL** | Reject minority writes | Async replication | PostgreSQL async replica, read-only global reads | Systems that need correctness but tolerate stale reads |
| **PA/EC** | Accept writes, reconcile | Synchronous locally | Rare configuration; regional quorum with global async | Regional isolation with local invariants |
| **PA/EL** | Accept writes, reconcile | Async everywhere | DynamoDB default, Cassandra `ONE`, Redis async | Carts, likes, presence, timelines |

Most real systems are a mix. A single DynamoDB table can be PA/EL for `GetItem` and PC/EL for `ConsistentRead=true`; a Kafka topic can be PA/EL with `acks=1` and PC/EC with `acks=all`.

### 2.2 What the Knobs Actually Do

| System | Knob | Effect on the position |
|---|---|---|
| **PostgreSQL** | `synchronous_commit`, `synchronous_standby_names` | `on` + a named standby → PC/EC; `off` → PC/EL |
| **MySQL** | Group Replication majority, `sync_binlog` | Majority group → PC/EC; async replica → PC/EL |
| **Kafka** | `acks`, `min.insync.replicas` | `all` + `2` on a 3-replica topic → PC/EC; `1` → PA/EL |
| **Cassandra** | `CL=QUORUM` / `SERIAL` | Quorum writes → PC/EC for the row; `ONE` → PA/EL |
| **DynamoDB** | `ConsistentRead` | `true` and across a partition → PC; default → PA/EL |
| **MongoDB** | `writeConcern`, `readConcern` | `majority` + `majority` → PC/EC; `1` → PA/EL |
| **Redis** | Replication, `WAIT` | Async by default → PA/EL; `WAIT` gives bounded lag, not consensus |
| **Spanner** | Fixed | PC/EC with TrueTime commit-wait |

> [!WARNING]
> A knob changes behaviour **per operation**, not for the system. A team that sets `writeConcern=majority` on one collection and leaves the rest at `w:1` has two consistency models and one architecture diagram. The diagram is wrong.

### 2.3 The Latency Budget

```text
User-facing page budget                 = 300 ms p95
Calls per page                          = 10
Per-call budget (parallel)              = 300 ms wall-clock, not 30 ms

Cross-region synchronous calls on page  = 2
Added latency                           = 2 x 80 ms = 160 ms   (sequential)
                                         80 ms                 (parallel)
Remaining budget                        = 140 ms / 220 ms

Cross-region call in a retry chain       = 80 ms x attempts
At 3 attempts                            = 240 ms, before any work
```

The reason to keep cross-region synchronous calls off the request path is not philosophy. It is that one retried dependency can consume the entire page budget.

### 2.4 The Four Ways to Be "Consistent Enough"

| Pattern | What it guarantees | Cost | Use for |
|---|---|---|---|
| **Synchronous quorum** | Linearizable writes | One RTT to the second-nearest replica | Money, stock, locks |
| **Bounded staleness** | Reads are at most N seconds or LSNs behind | A wait on read, not on write | Profiles, catalogs |
| **Read-your-writes token** | A session sees its own write | Token propagation, sticky routing | Forms, checkout confirmation |
| **Async + reconciliation** | Eventual convergence | Conflict handling | Carts, likes, presence |

The middle two are how most products get "consistent enough" without paying PC/EC everywhere.

### Checkpoint 3 — The Design

<details>
<summary>A team sets `acks=all` on Kafka and claims the pipeline is exactly-once. What is missing?</summary>

Consumer-side idempotency or a transactional producer. `acks=all` with `min.insync.replicas=2` prevents the leader from acknowledging a write that is not on a quorum; it does not prevent the consumer from processing the same record twice after a rebalance or a crash. Exactly-once delivery requires producer transactions plus consumer offset management inside the same transaction, or an idempotent consumer.

</details>

<details>
<summary>Why is a read-your-writes token cheaper than a synchronous read quorum?</summary>

Because it only waits when it must. The token records the LSN of the user's last write; a read waits until a replica has caught up to that LSN. Other users' reads do not wait. A read quorum makes every read pay for the few that need freshness.

</details>

---

## Level 3 — The Deep Dives

### 3.1 The Partition in User Terms

| Design | During a partition, the user sees | Support load | Recovery |
|---|---|---|---|
| **CP writes, AP reads** | "We cannot save your order right now" | High; retries | Replay when quorum returns |
| **AP writes, reconcile later** | "Order placed", possible duplicate or lost edit | Medium | Merge, dedupe, or flag conflicts |
| **Queue and accept** | "We will confirm shortly" | Low | Durable queue drains after heal |
| **Read-only mode** | Browsing works, checkout disabled | Medium | Re-enable writes on heal |

The most common production choice is not PA/EL or PC/EC in the abstract. It is **CP for writes, AP for reads, queue for the rest** — because a rejected write is visible and honest, while a stale read is usually indistinguishable from a fast one.

### 3.2 Split Brain and Fencing

An AP design that accepts writes on both sides of a partition must prevent two writers from believing they own the same resource. That is not a CAP problem; it is a fencing problem.

```text
Region A: lock service grants lease L1 to writer W1 (TTL 30 s)
Partition: W1 pauses for 45 s (GC, VM freeze)
Region B: lease expires; grants L2 to W2
Heal: W1 resumes and writes with L1

Without fencing: two writers, one resource.
With fencing: storage rejects any write carrying a token < latest.
```

Fencing tokens turn "the lease expired" into "the old writer cannot corrupt the resource". A lock without a fencing token is an availability mechanism, not a safety mechanism.

### 3.3 The Clock Is Not a Consistency Mechanism

Last-write-wins is the most common AP conflict rule, and it silently discards data when clocks disagree or when two writes share a millisecond.

| Conflict rule | What it preserves | What it loses |
|---|---|---|
| **Last-write-wins** | Availability, simplicity | The losing write, without a trace |
| **Version vector** | Causality; detects concurrency | Requires a merge policy |
| **CRDT** | Convergence with a defined merge | Expressiveness; some operations cannot be modelled |
| **Application merge** | Business meaning | Code complexity and testing surface |

If the product cannot tolerate silent loss, LWW is the wrong rule regardless of how convenient it is.

### 3.4 The Per-Operation Map

The artifact that makes this design reviewable is a table, one row per operation, not one row per system.

| Operation | Consistency needed | Position | Partition behaviour | Normal-case cost |
|---|---|---|---|---|
| **Place order** | Linearizable | PC/EC | Reject writes on minority | +80 ms commit |
| **Reserve stock** | Linearizable | PC/EC | Reject reservation | +80 ms commit |
| **Read order status** | Read-your-writes | Bounded staleness | Serve last known, label it | Wait on LSN |
| **Browse catalog** | Eventual | PA/EL | Serve stale | 0 ms |
| **Update cart** | Eventual, mergeable | PA/EL | Accept, merge on heal | 0 ms |
| **Search** | Eventual | PA/EL | Serve stale index | 0 ms |
| **Fraud decision** | Linearizable enough | PC/EC | Reject or queue | +80 ms |
| **Analytics** | Eventual, minutes | PA/EL | Serve stale | 0 ms |

**The review question:** which row has no owner, and which row is silently using the same database default as its neighbour?

> [!NOTE]
> The most common architecture review finding is not a wrong consistency choice. It is an **undeclared** one: every operation inherits the database default, and nobody knows whether that default is CP or AP under partition.

### 3.5 The Cost of Choosing CP Everywhere

```text
Operations on the checkout path        = 14
Cross-region synchronous calls         = 6
Sequential added latency               = 6 x 80 ms = 480 ms
At p99 with retries                    = over 1 s

Availability during a partition:
  minority regions reject writes       = 1/3 of users cannot check out
  duration                              = 30 min
  affected orders at 6K writes/s        = 30 x 60 x 6,000 = 10.8M writes
```

Choosing CP per operation is how you keep the 480 ms off the path while keeping the invariant. Choosing CP per **system** is how you get a global write outage from a single-region problem.

### Checkpoint 4 — The Deep Dive

<details>
<summary>Why is "CP for writes, AP for reads" often the right default?</summary>

Because a rejected write is honest and recoverable — the user retries or is told to wait — while a stale read is usually invisible and cheap. The asymmetry is in the failure mode, not the theory. It also keeps the synchronous path short: only the mutation pays the cross-region cost.

</details>

<details>
<summary>What does a fencing token protect that a lease TTL does not?</summary>

The TTL only bounds how long a writer *believes* it holds the lease. If the writer pauses longer than the TTL, a second writer can acquire the lease while the first resumes. The fencing token is monotonic and checked by the resource, so the stale writer's write is rejected even though its lease object still looks valid.

</details>

<details>
<summary>How would you prove the per-operation map is real?</summary>

By fault injection: partition a region, run the critical workflows, and compare observed behaviour with the declared row. A map that has never been tested is a hypothesis. The test also produces the user-facing error copy, which is usually missing.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **CP minority outage** | "Cannot save" during a partition | Write error rate by region | Fail over, queue, retry | Per-operation map; queue for non-critical writes |
| **AP conflicting writes** | Duplicate or lost edit | Conflict counters, reconciliation lag | Merge or manual review | Version vectors, CRDTs, merge policy |
| **LWW data loss** | An edit disappears | Audit trail gap | Restore from history if kept | Causality-aware merge |
| **Stale read after write** | "My change did not save" | Session freshness metric | Refresh, wait on LSN | Read-your-writes token |
| **Split brain** | Two writers, corrupted resource | Fencing rejection counters | Reconcile, replay | Fencing tokens |
| **Global write outage** | Checkout down everywhere | Cross-region dependency alert | Fail back to local quorum | Keep sync calls per operation, not global |

**The pattern:** CAP failures are user-visible as either an error or a wrong answer. Pick which one the product can explain.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Cross-region sync calls** (first) | p99 grows with the number of dependencies | Regional cells; keep sync calls inside a cell |
| Quorum latency variance | p99 commit spikes | Quorum in the nearest three zones; hedge reads |
| Conflict rate | Reconciliation backlog grows | Partition by owner so conflicts are rare; CRDTs |
| Metadata consensus | etcd/Spanner hotspot | Shard metadata by tenant or region |
| Clock skew | LWW drops writes | Version vectors; bounded clock error |
| Blast radius | One region's problem becomes global | Cells with independent failure domains |

**The first bottleneck is the number of cross-region synchronous calls per request.** Each one adds an RTT and a failure mode. At 10× traffic, the variance of those RTTs, not their mean, becomes the p99.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| "Pick two of three" | P is not optional | State the behaviour when a partition occurs |
| "We are AP" with no merge rule | Conflicting writes corrupt state | Write the conflict-resolution policy |
| Treating ACID C as CAP C | They are different properties | Name linearizability explicitly |
| One consistency model for the system | The requirement is per operation | Build the per-operation map |
| Assuming replication equals freshness | Async replicas lag | Bounded staleness or read-your-writes |
| Using clocks for ordering | Skew and ties lose writes | Logical clocks or version vectors |
| Testing only the happy partition | The declared behaviour is unverified | Fault injection per critical workflow |

### Spot the Mistake

> A candidate says: "We use Cassandra with QUORUM reads and writes, so the system is CP and we can ignore conflicts." What is wrong?

<details>
<summary>Answer</summary>

Quorum reads and writes give strong consistency for a single row when the quorum intersects, but only if the cluster is healthy and the read/write sets overlap correctly. During a partition, a quorum that cannot be reached fails the request — that part is CP-like — but Cassandra does not give you multi-row transactions or cross-partition invariants, and LWW still resolves concurrent writes to the same cell. The system is not serializable, and conflicts on the same key are still resolved by timestamp. The claim is two claims too strong.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Checkout writes | PC/EC | AP with reconciliation | Duplicate orders become cheaper than rejected ones |
| Catalog reads | PA/EL | Read quorum everywhere | Stale price causes a legal or pricing incident |
| Cart updates | PA/EL with merge | CP per cart write | Merge conflicts exceed 0.1% of carts |
| Partition default | CP writes, AP reads | Uniform model | Product requires offline writes |
| Clock-based ordering | Rejected | LWW | Never for user edits; acceptable for presence |
| Sync scope | Per operation | Per system | The operation count exceeds what the map can maintain |

**The one-way door:** the conflict-resolution rule for user-authored data. Changing it later means revisiting every record that was merged under the old rule.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | List the operations and their consistency needs | A table with 8–12 rows |
| 5–15 | Place each on the PACELC map | PC/EC, PA/EL, or bounded staleness |
| 15–25 | Compute the latency budget for the critical path | One number |
| 25–35 | Write the partition behaviour per operation | User-facing sentence each |
| 35–45 | Pick one AP path and write the merge rule | A rule with a test |

**Rubric:** 1 — defines CAP correctly. 2 — adds PACELC. 3 — builds the per-operation map. 4 — prices the latency and availability. 5 — writes the conflict rule and the reversal condition.

<details>
<summary>Model outline</summary>

Order and stock are PC/EC — synchronous quorum inside the region, cross-region async for disaster recovery, reject writes on the minority side. Catalog, search, cart, and analytics are PA/EL. Order status uses read-your-writes with an LSN token. Checkout path keeps cross-region sync calls at zero; the only cross-region dependency is replication, off the request path. Partition behaviour: checkout returns a retryable error with an ETA; browsing continues. Cart merge: per-line last-writer-wins with a deleted-tombstone, and a conflict counter. Reversal: if rejected checkouts exceed 0.5% during a partition, add a durable queue and accept orders for later confirmation.

</details>

---

## Interview Simulator

### Q1. "Explain CAP in one minute."

<details>
<summary>Model answer</summary>

CAP says that when a network partition occurs, a distributed store cannot guarantee both linearizability and availability for every request. Partition tolerance is not optional, so the real choice is what to do during a partition: refuse some requests to keep a single-copy guarantee, or serve every request and reconcile later. It is a conditional statement about a failure event, not a menu of three properties you pick two from.

</details>

**What earns the point:** the conditional framing and the rejection of "pick two".

### Q2. "Why is PACELC more useful?"

<details>
<summary>Model answer</summary>

Because it prices the normal case. PACELC adds: else, when there is no partition, choose latency or consistency. That is the decision you make on every request — synchronous replication, cross-region quorum, read-your-writes wait. Partitions might be 0.01% of the year; the latency cost is paid 100% of the time, so the normal-case trade is where the architecture actually lives.

</details>

**What earns the point:** the asymmetry and the word "prices".

### Q3. "Your checkout must never oversell. Walk me through the position."

<details>
<summary>Model answer</summary>

Checkout and stock reservation are PC/EC. The stock decrement is a conditional write against a quorum, ideally inside one region with a synchronous replica. During a partition, the minority side rejects the reservation with a retryable error rather than accepting and reconciling, because a duplicate sale is worse than a delayed one. Reads of order status are read-your-writes via an LSN token. Catalog and cart stay PA/EL. The reversal condition is if rejected checkouts during a partition exceed the cost of a compensation flow.

</details>

**What earns the point:** per-operation, the partition behaviour, and the reversal condition.

### Q4. "How do you keep the cross-region latency off the request path?"

<details>
<summary>Model answer</summary>

Three ways. Keep the synchronous quorum inside a region and replicate across regions asynchronously for disaster recovery. Use regional cells so a request only touches one cell. And for the few operations that genuinely need global state — inventory, identity — make the global call the only one, not one of six, and budget it explicitly. A retried cross-region call at 80 ms per attempt can consume the whole page budget.

</details>

**What earns the point:** cells, async cross-region, and an explicit budget.

### Q5. "What would make you abandon AP for the cart?"

<details>
<summary>Model answer</summary>

If merge conflicts become user-visible or common — duplicated lines, lost quantities — or if the cart starts carrying a price guarantee that must be honored. Then I would move the priced line to a CP reservation and keep the browse-and-edit cart AP. The trigger is a measured conflict rate or a business rule that turns a merge into a financial commitment.

</details>

**What earns the point:** a measurable trigger and a split rather than a wholesale flip.

### Interviewer Interrupt

> **Interviewer:** "The network is fine 99.99% of the time. Why not just use one region and skip all this?"

<details>
<summary>Model answer</summary>

One region is a valid choice if the availability target allows it, and it is cheaper and simpler. The question is what the target is: a single-region deployment has a regional blast radius, and 99.99% of the time is not the same as 99.99% availability — a regional control-plane failure can take the whole thing down. I would start single-region with tested backups and a documented RTO, and move to multi-region only when the business loss per hour exceeds the cost of the second region. That is a decision with a number, not a default.

</details>

---

## Flashcards

<details>
<summary>What does CAP's C mean?</summary>

Linearizability — a single, real-time order of operations. It is not ACID consistency, which is about constraints within a transaction.
</details>

<details>
<summary>Why is partition tolerance not optional?</summary>

Because the network will partition. A distributed system either experiences partitions or is not distributed; the design choice is how to behave during one.
</details>

<details>
<summary>What does PACELC add to CAP?</summary>

The else clause: when there is no partition, choose latency or consistency. That is the trade paid on every request.
</details>

<details>
<summary>What does a three-region quorum commit add?</summary>

One RTT to the second-fastest replica, because the leader plus the nearer follower form a quorum.
</details>

<details>
<summary>What is the difference between CP and AP in user terms?</summary>

CP refuses some requests to preserve a single-copy guarantee; AP accepts them and reconciles later. The user sees an error or a possible conflict.
</details>

<details>
<summary>What does `acks=all` plus `min.insync.replicas=2` guarantee?</summary>

A write is acknowledged only when it is on a quorum of replicas. It does not give exactly-once consumption; that needs idempotency or transactions.
</details>

<details>
<summary>What is bounded staleness?</summary>

A read guarantee measured in time or log position, such as "at most 2 seconds behind" or "at least LSN X", instead of a full quorum read.
</details>

<details>
<summary>What is a read-your-writes token?</summary>

The LSN of the user's last write, carried on subsequent reads so the read waits only until a replica has caught up to that point.
</details>

<details>
<summary>Why is last-write-wins dangerous?</summary>

It silently discards the losing write and depends on clocks that can disagree or tie. Use it only where losing a write is acceptable.
</details>

<details>
<summary>What does a fencing token prevent?</summary>

A paused writer resuming after its lease expired and writing alongside the new owner. The resource rejects tokens older than the latest.
</details>

<details>
<summary>What is the first bottleneck at 10× scale in a multi-region design?</summary>

The number of cross-region synchronous calls per request. Each adds an RTT and a failure mode; the variance becomes the p99.
</details>

<details>
<summary>What artifact makes a mixed-consistency design reviewable?</summary>

A per-operation table: operation, consistency needed, PACELC position, partition behaviour, and normal-case cost.
</details>

---

## One-Screen Cheat Card

```text
CAP
  C = linearizability, not ACID C
  A = every non-failing node answers, not latency
  P = not optional
  during partition: refuse (CP) or diverge (AP)

PACELC
  P -> A or C
  E -> L or C      <- the bill you pay every request

NUMBERS
  cross-region RTT            80 ms
  quorum commit               +80 ms p50 (one RTT)
  single-region p99           5 ms
  partition time              ~60 min/year (0.01%)
  pay ratio                   ~8,800x

POSITIONS
  PC/EC  Spanner, CockroachDB, etcd, Kafka acks=all
  PC/EL  Postgres async replica
  PA/EL  DynamoDB default, Cassandra ONE, Redis async

DEFAULT PATTERN
  CP for writes, AP for reads, queue for the rest
  sync inside a region, async across regions
  read-your-writes via LSN token

AP OBLIGATION
  write the merge rule
  or you are inconsistent by accident

ARTIFACT
  one row per operation, not one row per system
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Linearizability** | Every operation appears to take effect atomically at a single point between its invocation and response |
| **CAP** | Consistency, availability, partition tolerance; the conditional trade during a partition |
| **PACELC** | Partition: availability or consistency; Else: latency or consistency |
| **Quorum** | A majority of replicas whose acknowledgement or response is required |
| **Bounded staleness** | A read guarantee expressed as a maximum lag in time or log position |
| **Read-your-writes** | A session guarantee that a user sees their own committed writes |
| **Fencing token** | A monotonically increasing token checked by the resource to reject stale writers |
| **Split brain** | Two nodes or regions believing they own the same resource |
| **LWW** | Last-write-wins; a conflict rule that keeps the write with the highest timestamp |
| **Cell** | An independently failing slice of the system that serves a subset of users |

---

## One-Minute Recall

1. What does CAP's C mean?
2. What does PACELC add?
3. How much latency does a cross-region quorum commit add?
4. What share of the year is a 60-minute partition?
5. What is the default pattern for writes and reads?
6. What obligation does AP create?

<details>
<summary>Answers</summary>

1. Linearizability. 2. The else clause: latency versus consistency in normal operation. 3. One RTT to the second-fastest replica, about 80 ms. 4. About 0.01%. 5. CP for writes, AP for reads, queue for the rest. 6. A written conflict-resolution rule.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why the team cannot make it both consistent and fast.

<details>
<summary>Model answer</summary>

Because consistency across regions means waiting for another region to confirm before answering, and that wait is about 80 milliseconds per round trip. On a page that makes several such calls, the wait becomes visible. If we skip the wait, the system stays fast but two regions can briefly disagree, so we need a rule for merging what they wrote. The choice is not between good and bad; it is between a slower confirmation and a merge rule. For checkout we choose the wait, because two people buying the last item is worse than a short delay. For the catalog we choose the speed, because a price that updates a second late is harmless.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain CAP correctly
- [ ] 3 — I can place operations on the PACELC map
- [ ] 4 — I can defend the latency and availability cost
- [ ] 5 — I can handle the partition and conflict follow-ups

---

## Related

- [Consistency models](consistency-models.md) — the spectrum and the anomaly definitions
- [Replication patterns](replication-patterns.md) — which topology produces which guarantee
- [Quorum mechanics](quorum-mechanics.md) — R + W > N, read repair, hinted handoff
- [Multi-region distribution](multi-region-distribution.md) — topologies, RPO/RTO, residency
- [Partitioning strategies](partitioning-strategies.md) — hot partitions and rebalancing
- [Distributed locking](distributed-locking-and-coordination.md) — leases and fencing
- [CRDTs and conflict resolution](crdts-and-conflict-resolution.md) — the AP merge toolkit
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks these questions

---

*Calibrated to: Principal Engineer multi-region interviews — the conditional truth of CAP, the normal-case bill of PACELC, and one consistency position per operation.*
