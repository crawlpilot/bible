# Linearizability Testing and Formal Methods

> **Your consistency claim has never been executed.**
>
> A design review reads the protocol. A linearizability test runs it, breaks the network, and checks every response against the guarantee you wrote in the document.

**Scale of the worked example:** 5 nodes · 10K ops/s · 60-minute run · 4 fault classes<br>
**Target:** Principal / Staff Engineer — storage, consensus, replication, and the "how do you know?" follow-up<br>
**Decision:** what to model-check, what to test, and what to monitor in production<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Consistency models](consistency-models.md) · [Replication patterns](replication-patterns.md) · [Raft consensus](raft-consensus.md) · [Failure detection](failure-detection-and-recovery.md)

> [!NOTE]
> **How to read the numbers.** The rates and run lengths are **stated assumptions** for a mid-size cluster. Jepsen's design, Elle's anomaly checking, and TLA+ model checking are described at the level needed to choose between them; read the primary sources before running a campaign against a system you depend on.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain what a linearizability test proves |
| **⏱️ 10 minutes** | [Level 1](#level-1--what-the-checker-does) + [Level 2](#level-2--running-a-campaign) | Design a history, a fault schedule, and a checker |
| **🧠 45 minutes** | The full page + [model checking](#33-model-checking-the-protocol) | Choose between testing, model checking, and monitoring |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] What the checker does
- [ ] Histories and unknown outcomes
- [ ] Fault injection
- [ ] The anomaly families
- [ ] Model checking
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Every distributed system makes a consistency claim: linearizable, serializable, read-your-writes. The claim is tested by unit tests against a single node, by integration tests on a healthy cluster, and by a design review. None of those executes the claim under the failures it is supposed to survive.

**Solution.** Record a **history** of concurrent operations with their real-time intervals and outcomes, inject faults while recording, then ask a checker whether some sequential order could explain every response. If no order exists, the system violated its guarantee. For transactions, check for dependency cycles instead of searching the order space.

**Hardest part.** Modelling the unknown. A timeout is not a failure — the operation may or may not have taken effect — so the checker must consider both worlds. Getting that wrong produces false positives, and false positives are why teams stop running the test.

**One sentence.** *A linearizability test is an execution of the guarantee, not a proof of the implementation.*

> [!IMPORTANT]
> Model checking and linearizability testing answer different questions. TLA+ finds bugs in the **protocol design** before code exists. Jepsen finds bugs in the **implementation** under real faults. Neither replaces the other, and neither replaces production monitoring.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Nodes | **5 (majority 3)** | Enough to lose two and still test the quorum boundary |
| Throughput | **10K ops/s** | Realistic pressure; exposes races that slow tests miss |
| Run length | **60 min** | 36M operations per campaign |
| Fault classes | **4** | Kill, pause, partition, clock skew |
| Rare-bug rate | **1 in 36M** | At this rate the bug fires every hour, and no dashboard sees it |

---

## The Big Picture

```mermaid
flowchart LR
    G[Generator<br/>concurrent clients] --> S[(System<br/>under test)]
    N[Nemesis<br/>fault injection] --> S
    S --> H[(History<br/>invoke / ok / fail / info)]
    H --> C{Checker}
    C -->|legal order exists| P[Pass]
    C -->|no order exists| F[Violation<br/>with the minimal history]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class G client
    class S,N write
    class H,C storage
    class P read
    class F risk
```

**What to notice:** the generator and the nemesis run **at the same time**. A test that injects faults and then checks a quiet system tests recovery, not consistency. The interesting histories are the ones where a client's operation overlaps a fault.

### Follow One Lost Write

| Time | What happens | Where |
|---|---|---|
| **T+0** | Client A invokes `write(x, 1)` | Generator |
| **T+8 ms** | Leader applies the write, replicates to one follower | Cluster |
| **T+10 ms** | Client A receives `ok` | Client |
| **T+12 ms** | Nemesis pauses the leader with `SIGSTOP` | Fault |
| **T+20 ms** | A new leader is elected without the write | Cluster |
| **T+30 ms** | Client B invokes `read(x)` | Generator |
| **T+34 ms** | Client B receives `nil` | Client |
| **T+5 min** | Checker finds no legal order: the write completed before the read began | Checker |

**What to notice:** the write was acknowledged, then disappeared. Every node was healthy by its own metrics, the leader election was correct by the Raft paper, and the violation is only visible when you compare the client's real-time history with the guarantee.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Unknown outcomes** | Treat a timeout as a failure | Record it as `info` and check both worlds |
| 2 | **Search cost** | Check every permutation | Prune by real-time order; use Elle for transactions |
| 3 | **Fault realism** | Kill one node | Kill, pause, partition, skew the clock, fill the disk |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can distinguish **safety** (nothing bad happens) from **liveness** (something good eventually happens). Linearizability is a safety property; a checker can falsify it with one history. Liveness needs a different argument, usually a timeout plus a liveness monitor.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>What makes a history non-linearizable?</summary>

When no sequential order of the operations is consistent with both the real-time precedence (if A completed before B started, A must come first) and each operation's semantics (a read returns the most recent write in that order). One counterexample history is enough to falsify the claim.

</details>

<details>
<summary>Why is a timeout recorded as `info` rather than `fail`?</summary>

Because the operation may have committed before the response was lost. Treating it as a failure lets the checker assume it did not happen, which can hide a real violation. `info` means "either outcome is possible", so the checker must find an order that works for at least one assignment.

</details>

<details>
<summary>What is the one-sentence distinction between testing and model checking?</summary>

Testing executes the implementation and observes violations; model checking explores the protocol's state space and finds violations before the implementation exists.

</details>

---

## Level 1 — What the Checker Does

### 1.1 The History

```text
Op   Process   Type          Value   Invoke   OK/Info/Fail
W1   c1        write 1       1       0        10
R1   c2        read          ?       20       30   -> nil
```

Each operation has an invocation time, a completion time, and an outcome. The checker's job is to find a total order of the operations such that:

1. The order respects real-time precedence: if op A completed before op B was invoked, A precedes B.
2. Each read returns the value of the most recent write before it in that order.
3. Every `ok` operation is included; every `fail` operation had no effect; every `info` operation may or may not have had an effect.

If such an order exists, the history is linearizable. If not, the system violated the guarantee.

### 1.2 Three Worked Histories

**Violation 1 — stale read after a completed write.**

```text
W1: invoke 0,  ok 10,  x = 1
R1: invoke 20, ok 30,  returns nil
```

`W1` completed at 10, `R1` started at 20, so `W1` must precede `R1`. A read after a completed write of 1 cannot return nil. Not linearizable.

**Violation 2 — non-monotonic read.**

```text
W1: invoke 0,  ok 10,  x = 1
R1: invoke 20, ok 30,  returns 1
R2: invoke 40, ok 50,  returns nil
```

Once `R1` observed 1, the register cannot go back to nil, because the only write is 1. Any order that explains `R1` also forces `R2` to see 1. Not linearizable.

**Legal — a concurrent write can be ordered either way.**

```text
W1: invoke 0,   ok 100, x = 1
W2: invoke 10,  ok 20,  x = 2
R1: invoke 30,  ok 40,  returns 2
R2: invoke 50,  ok 60,  returns 1
```

`W2` completed before `R1`, so `R1` seeing 2 is correct. `W1` overlaps both reads, so it can be ordered between them: `W2, R1, W1, R2`. This history is linearizable even though the second read looks "older".

> **The lesson:** the checker is not checking whether values look monotonic to you. It is checking whether **some** legal order explains all of them.

### 1.3 The Arithmetic of a Campaign

```text
Throughput                  = 10,000 ops/s
Run length                  = 3,600 s
Operations                  = 36,000,000
History size at ~100 B/op   = 3.6 GB
Fault events                = 40 (a mix of kill, pause, partition)
Operations per fault        = 900,000
```

At this rate, a bug that occurs once in 36 million operations happens **every hour** of the campaign. That is the argument for running at production-like throughput: rare bugs are not rare at scale, they are rare per operation.

### 1.4 Checking Is Not Free

| Checker | What it checks | Complexity | When |
|---|---|---|---|
| **Knossos** | Linearizability of registers, sets, queues | Search with pruning; NP-hard in general | Small histories, precise diagnosis |
| **Elle** | Transactional anomalies via dependency graphs | Cycle detection; far faster | Large transactional histories |
| **Hercules** | History visualisation and anomaly explanation | Post-processing | Understanding a found violation |
| **Custom invariant** | A business rule, such as money conserved | Depends on the rule | Domain-specific checks |

Knossos searches for a legal order. Elle does not search orders; it builds a graph of write-read, read-write, and write-write dependencies and looks for cycles that no serial order can explain. That is why Elle scales to millions of transactions while Knossos struggles above a few hundred thousand operations.

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why is a 36M-operation history only 3.6 GB, and why does that matter?</summary>

At roughly 100 bytes per operation, 36M operations is 3.6 GB — small enough to keep on one machine and analyse offline. That matters because it makes a full campaign reproducible: the history is an artifact you can re-check with a better checker, share with the vendor, and minimize to the smallest failing subsequence.

</details>

<details>
<summary>Why does Elle scale better than a linearizability checker?</summary>

Because it never enumerates orders. It derives a dependency graph from the history and looks for cycles; the graph is linear in the number of operations. A linearizability checker has to search the space of possible orders, which is exponential in the worst case and needs aggressive pruning.

</details>

---

## Level 2 — Running a Campaign

### 2.1 The Generator

The generator must produce operations that can expose the guarantee you claim.

| Workload | What it exercises | Why |
|---|---|---|
| **Register** | Read/write consistency | The simplest linearizability claim |
| **Set** | Add/read/remove | Tombstones and resurrection |
| **Bank transfer** | Multi-key atomicity | Money conservation, write skew |
| **Queue** | Enqueue/dequeue | Exactly-once and ordering |
| **Compare-and-set** | Mutual exclusion | Lost updates and split brain |
| **Monotonic counter** | Convergence | Lost increments |

A register test proves the register is linearizable. It says nothing about a transfer, which needs a transactional history and a different checker.

### 2.2 The Nemesis

| Fault | Mechanism | What it exposes |
|---|---|---|
| **Kill** | `SIGKILL` the process | Crash recovery, log truncation, lost acknowledgements |
| **Pause** | `SIGSTOP` / `SIGCONT` | Lease expiry, fencing, stale leaders |
| **Partition** | `iptables` drop between nodes | Split brain, quorum loss, stale reads |
| **Clock skew** | Change the system clock | Lease and timestamp assumptions |
| **Slow disk / network** | `tc` latency, `fsync` delay | Timeout handling, unknown outcomes |
| **Disk full** | Fill the volume | Write failure handling, corruption |

The **pause** fault is the one teams skip, and it finds the most bugs. A paused process is not dead: it resumes with its old view of the world. Every lease-based design must survive it.

### 2.3 The Fault Schedule

```text
Minute 0-10    healthy baseline
Minute 10-20   kill one follower, restart
Minute 20-30   pause the leader for 45 s (longer than the lease)
Minute 30-40   partition two nodes from the majority
Minute 40-50   skew the clock on one node by 5 minutes
Minute 50-60   heal everything, verify convergence
```

A campaign that only kills nodes tests crash recovery. A campaign that pauses, partitions, and skews tests the assumptions that cause silent inconsistency.

### 2.4 Minimising a Failure

A failing history of 36M operations is not a bug report. The workflow is:

1. **Shrink** the history to the smallest prefix that still fails.
2. **Reduce** the concurrency to the fewest processes that reproduce it.
3. **Name** the anomaly in the language of the guarantee.
4. **Write** the regression test with the reduced history.

```text
Before: 36,000,000 operations, 40 faults
After:  3 operations, 1 pause
Report: "write acknowledged at T+10, leader paused at T+12,
         new leader elected at T+20, read at T+30 returns nil"
```

The reduced history is the artifact that gets fixed. The full campaign is the evidence that it mattered.

### 2.5 What the Campaign Cannot Tell You

| Question | Can a linearizability test answer it? | What can |
|---|---|---|
| Is the protocol design correct? | No; it tests one implementation | TLA+ model checking |
| Does it stay available? | No; it measures safety | Liveness monitors, chaos |
| Is the business logic right? | No; it checks the storage contract | Domain tests, invariants |
| Will it perform under load? | No | Load tests |
| Does it recover? | Partially; convergence is observable | Soak tests, reconciliation checks |

### Checkpoint 3 — The Design

<details>
<summary>Why is pausing a node more revealing than killing it?</summary>

A killed node stops acting. A paused node keeps its state, its leases, and its belief that it is the leader, then resumes after the rest of the cluster has moved on. That is exactly the scenario fencing tokens and lease expiry exist for, and it is invisible to a kill-only test.

</details>

<details>
<summary>What does a linearizability test say about availability during the same run?</summary>

Nothing directly. If the checker finds a legal order, the system was consistent; it may also have rejected every request during the run and still passed. Availability needs a separate measure: success rate, latency, and error budget under the same fault schedule.

</details>

---

## Level 3 — The Deep Dives

### 3.1 The Anomaly Families

For transactional systems, the checker reasons about anomalies rather than single-register orders.

| Family | Name | What it means | Example |
|---|---|---|---|
| **G0** | Write cycle | Writes form a cycle; dirty write | Two transactions overwrite each other's uncommitted data |
| **G1a** | Aborted read | Reading data from an aborted transaction | A rollback is visible |
| **G1b** | Intermediate read | Reading an uncommitted intermediate state | A transfer seen between debit and credit |
| **G1c** | Circular information flow | Dirty read cycle | A reads B's uncommitted write, B reads A's |
| **G2** | Anti-dependency cycle | No serial order explains the result | Write skew, lost update |

The practical value is that each family maps to an isolation level. Serializable forbids G1 and G2; snapshot isolation forbids G1 but permits G2; read committed permits G1c. If the checker reports a G2 cycle, the fix is a stronger isolation level or a materialized conflict, not a retry.

### 3.2 The Unknown-Outcome Problem

```text
W1: invoke 0,    info at 5,000   (timeout, may have committed)
R1: invoke 5,000, ok at 5,100    -> nil
```

Two worlds:

| World | W1 outcome | Is the history legal? |
|---|---|---|
| A | W1 did not commit | Yes; the read correctly sees nil |
| B | W1 committed | No; a read after a completed write cannot see nil |

A correct checker reports **indeterminate**, not a violation, because world A exists. A naive checker that treats `info` as `fail` reports a pass and hides world B; one that treats it as `ok` reports a false violation. Both destroy trust in the tool.

> [!WARNING]
> Never "fix" a flaky linearizability test by retrying it. A flaky consistency test is either a bug in the checker's model or a real intermittent violation. Retrying hides both and converts a correctness signal into noise.

### 3.3 Model Checking the Protocol

TLA+ describes the protocol as a state machine and a set of invariants; a model checker explores every interleaving up to a bound.

```tla
---- MODULE LeaderElection ----
VARIABLES term, votedFor, log

Invariant == \A i, j \in Nodes :
               (role[i] = Leader /\ role[j] = Leader) => (i = j)

Next == \/ Election
        \/ AppendEntries
        \/ FailStop

Spec == Init /\ [][Next]_vars /\ Fairness
====
```

The model checker reports a trace: a sequence of states leading to two leaders in one term. That trace is the bug report, and it exists before a line of production code is written.

| Property | Model checker | Linearizability test |
|---|---|---|
| Finds design bugs | Yes | No |
| Finds implementation bugs | No | Yes |
| Runs before code exists | Yes | No |
| Handles unbounded state | No; bounded | N/A |
| Cost | Days of specification | Hours of campaign plus a cluster |
| Best for | Consensus, replication, transactions | Storage engines, databases, queues |

AWS has published accounts of using TLA+ on S3 and DynamoDB; the value was finding subtle interaction bugs that testing had not reached. The cost is real: a specification takes days and needs review by someone who has written one before.

### 3.4 When to Do Which

| Situation | Do this | Why |
|---|---|---|
| Designing a consensus or replication protocol | TLA+ or P, before code | The bugs are in the interleavings, not the code |
| Adopting a database or queue | Read or run a Jepsen report | Someone else has already found the sharp edges |
| Building a storage engine | Linearizability campaign in CI | Your implementation has bugs the paper does not |
| Building on a managed service | Test your **usage**, not the service | The provider's guarantee is not your workflow's guarantee |
| Any production system | Monitor the invariants | The test covers the model; production covers reality |

**The layered answer:** model-check the design, linearizability-test the implementation, and monitor the invariant in production. Each layer catches what the previous one cannot see.

### 3.5 The Production Version

You cannot run Jepsen in production, but you can run its logic continuously in a smaller form:

| Technique | What it does | Cost |
|---|---|---|
| **Shadow reads** | Read two replicas, compare versions, alert on divergence | Double read load |
| **Invariant monitors** | Continuously assert "money conserved", "stock ≥ 0" | Query cost |
| **Canary with fault injection** | Run the campaign against a staging cluster with production traffic shape | Environment cost |
| **Audit log replay** | Replay a day of operations through the checker offline | Storage and compute |
| **Chaos in staging** | Kill, pause, partition on a schedule | Operational maturity |

The audit-log replay is the underused one: production already records the history. Running a checker over yesterday's log finds violations that happened without a user complaint.

### Checkpoint 4 — The Deep Dive

<details>
<summary>A team says "we use a proven database, so we do not need this." What is the gap?</summary>

The database's guarantee applies to its API contract, not to the team's usage of it. A read from a replica, a retry with a new idempotency key, a cache in front of the store, or a transaction that spans two calls can each break the guarantee without the database being wrong. The test target is the **system**, including the client's retry and caching logic.

</details>

<details>
<summary>What is the smallest useful campaign for a team with one week?</summary>

One workload that matches the riskiest invariant — for example a bank transfer or a compare-and-set — one nemesis (pause the leader), a 10-minute run, and Elle or Knossos on the resulting history. That finds lease and fencing bugs, which are the most common and the most damaging.

</details>

<details>
<summary>Why does a passing campaign not prove correctness?</summary>

Because it tests a finite set of histories under a finite set of faults. It can falsify a claim, not prove one. That is why the layers combine: a model checker reasons about all interleavings up to a bound, a campaign tests the implementation under realistic faults, and production monitors the invariant the model assumes.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Acknowledged write lost** | "My change disappeared" | Divergence monitor | Restore from log | Fencing, quorum commit |
| **Stale read after write** | Old profile, old balance | Read-your-writes check | Refresh, token wait | Session consistency |
| **Split brain** | Two conflicting updates | Fencing rejections | Reconcile | Lease plus fencing token |
| **Torn transaction** | Debit without credit | Invariant monitor | Compensate | Atomic transaction |
| **Resurrected delete** | Deleted item returns | Tombstone audit | Re-delete, repair | `gc_grace` > hint window |
| **False-positive test** | Team ignores the checker | Flake rate | Fix the model | Correct `info` handling |
| **Check campaign too slow** | Test removed from CI | Runtime trend | Shrink history, use Elle | Tiered campaigns |

**The pattern:** the bugs this finds are invisible to dashboards because the system reports success. The user sees a wrong answer, not an error.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **History size** (first) | Checker runs for hours | Sample, shrink, or switch to Elle |
| Fault realism | Tests pass, production fails | Add pause, clock skew, disk faults |
| Cluster setup | Campaigns are manual | Ephemeral clusters in CI |
| Checker expertise | One person can run it | Encode workloads; use maintained checkers |
| CI time | Campaign blocks merges | Nightly full campaign; reduced smoke per PR |
| Model drift | TLA+ spec diverges from code | Regenerate or review the spec with the protocol change |

**The first bottleneck is history size.** At 10× throughput, a 60-minute run is 360M operations and tens of gigabytes. The fix is not a bigger machine; it is a sampling strategy and a checker that scales.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Treating timeouts as failures | Hides real violations | Record `info`, check both worlds |
| Testing only healthy clusters | The guarantee is about faults | Inject faults during the run |
| Killing nodes only | Misses pause and lease bugs | Add `SIGSTOP`, clock skew, partitions |
| Checking a register and claiming transactions | Different guarantees | Match the workload to the claim |
| Retrying a flaky test | Converts signal into noise | Fix the model or the bug |
| Writing TLA+ after the code | The design is already fixed | Model first, or model the next protocol |
| No production invariant monitor | The test covers the model, not reality | Monitor the invariant continuously |

### Spot the Mistake

> A candidate runs a 10-minute Jepsen campaign against a 3-node cluster, kills one node, sees no violations, and concludes the system is linearizable. What is wrong?

<details>
<summary>Answer</summary>

Four things. Killing a node tests crash recovery, not the lease and partition behaviour that causes most linearizability violations. Three nodes with one killed never tests the quorum boundary under a partition. Ten minutes at low throughput may not reach the rare interleaving. And a passing campaign falsifies nothing; it does not prove linearizability. The conclusion is "this workload did not break this cluster under this fault", which is much narrower than the claim.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Protocol design | TLA+ before implementation | Test-only | The protocol is a proven standard implementation, unchanged |
| Implementation check | Elle for transactions, Knossos for registers | One checker for everything | Workload is simple and small |
| Fault set | Kill, pause, partition, clock | Kill only | Never; pause finds the worst bugs |
| Campaign frequency | Nightly full, smoke per PR | Full per PR | CI time exceeds 30 minutes |
| Unknown outcomes | `info` with both-world checking | Treat as failure | Never; false positives kill trust |
| Production | Invariant monitors plus log replay | None | The invariant is cheap to compute |

**The one-way door:** the guarantee you claim. Once it is in an API contract, a passing test that later fails is a regression against a promise, not a bug triage decision.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | Name the guarantee and the operation | One sentence |
| 5–15 | Write the workload and the invariant | A generator sketch |
| 15–25 | Choose the fault schedule | Four faults with timings |
| 25–35 | Run or reason through one history | Pass or violation |
| 35–45 | Write the production monitor | One query |

**Rubric:** 1 — names the guarantee. 2 — writes a history. 3 — handles `info`. 4 — designs the fault schedule. 5 — connects the test to a production invariant.

<details>
<summary>Model outline</summary>

Guarantee: linearizable compare-and-set on a lease key. Workload: five clients attempt to acquire the same lease; one must win. Fault: pause the holder for longer than the TTL, then resume. Expected violation without fencing: the old holder writes after the new holder acquires. History: `acquire(holder=A) ok`, pause A 45 s, `acquire(holder=B) ok`, resume A, `write(A) ok` — two writers. Production monitor: count writes whose fencing token is below the latest token; alert on any. Fix: fencing token checked at the storage layer.

</details>

---

## Interview Simulator

### Q1. "How do you know your replication is correct?"

<details>
<summary>Model answer</summary>

Three layers. I model-check the protocol — leader election, log matching, commit rules — in TLA+ to find design bugs before code. I run a linearizability campaign against the implementation with kill, pause, partition, and clock faults, and check the history with Elle or Knossos. In production I monitor the invariant the model assumes, such as "no two leaders in a term" or "committed writes are never lost", because the test covers the model and production covers reality.

</details>

**What earns the point:** three distinct layers and what each can and cannot see.

### Q2. "What is the difference between linearizability and serializability?"

<details>
<summary>Model answer</summary>

Linearizability is a real-time property of single operations: each operation appears to take effect atomically at a point between its invocation and response, and the order respects real time. Serializability is a property of transactions: the result is equivalent to some serial order, with no real-time constraint. Strict serializability combines both. A system can be serializable without being linearizable, which is why a transaction checker and a register checker answer different questions.

</details>

**What earns the point:** real-time order versus serial order, and the combination.

### Q3. "Why record a timeout as info instead of fail?"

<details>
<summary>Model answer</summary>

Because the operation may have committed before the response was lost. If I record it as a failure, the checker assumes it had no effect and can miss a violation. If I record it as success, the checker reports violations that did not happen. `info` forces the checker to consider both worlds and report indeterminate when one world is legal.

</details>

**What earns the point:** the two worlds and the false-positive consequence.

### Q4. "When would you use TLA+ rather than a Jepsen campaign?"

<details>
<summary>Model answer</summary>

When the risk is in the protocol design and the code does not exist yet: a new consensus variant, a replication scheme, a transaction protocol. TLA+ explores interleavings that a campaign may never hit, and it produces a trace before the implementation exists. I would not use it for application business logic, where the state space is dominated by product rules, and I would not skip the campaign after the model, because the implementation can still diverge.

</details>

**What earns the point:** design-time versus implementation-time, and keeping both.

### Q5. "What is the most common bug these campaigns find?"

<details>
<summary>Model answer</summary>

Lease and fencing bugs. A process pauses longer than its lease TTL, resumes believing it still holds the lease, and writes alongside the new owner. The fix is a fencing token checked by the resource, not a longer TTL. The second most common is the lost acknowledged write during a leader change — the new leader does not have the entry the old leader acknowledged.

</details>

**What earns the point:** the pause scenario and the fencing fix.

### Interviewer Interrupt

> **Interviewer:** "We do not have time for formal methods. What is the cheapest thing that would help?"

<details>
<summary>Model answer</summary>

A production invariant monitor plus a paused-leader test in staging. The monitor checks the property you actually care about — money conserved, one lease holder, no committed write lost — and it runs continuously on real traffic. The paused-leader test is one fault, one workload, and ten minutes, and it finds the lease bugs that cause the worst incidents. Neither is a proof, but both are cheap and they cover the failure mode most likely to hurt you.

</details>

---

## Flashcards

<details>
<summary>What does a linearizability checker do?</summary>

It searches for a sequential order of the recorded operations that respects real-time precedence and each operation's semantics. If none exists, the history is a violation.
</details>

<details>
<summary>What are the four operation outcomes in a history?</summary>

Invoke, ok, fail, and info. Info means the operation may or may not have taken effect.
</details>

<details>
<summary>Why is a timeout recorded as info?</summary>

Because the operation may have committed before the response was lost. Both worlds must be considered.
</details>

<details>
<summary>What is the difference between Knossos and Elle?</summary>

Knossos searches for a legal order; Elle builds a dependency graph and looks for cycles. Elle scales to far larger transactional histories.
</details>

<details>
<summary>What anomaly family is write skew?</summary>

G2, an anti-dependency cycle that no serial order explains. Snapshot isolation permits it; serializable forbids it.
</details>

<details>
<summary>Why is pausing a node more revealing than killing it?</summary>

A paused node resumes with its old view and its old lease, so it can act as a second leader. A killed node stops.
</details>

<details>
<summary>What does TLA+ find that a campaign cannot?</summary>

Design bugs in the protocol, before implementation, by exploring interleavings up to a bound.
</details>

<details>
<summary>What does a passing campaign prove?</summary>

Nothing. It fails to falsify the claim for the histories and faults tested. It is evidence, not proof.
</details>

<details>
<summary>What is the first bottleneck at 10× scale?</summary>

History size and checking time. The fix is sampling, shrinking, or switching to Elle.
</details>

<details>
<summary>What is the production version of a linearizability test?</summary>

Invariant monitors on live traffic plus offline replay of the audit log through a checker.
</details>

<details>
<summary>Why does "we use a proven database" not close the gap?</summary>

The guarantee applies to the database's API, not to your caching, retries, replica reads, or multi-call workflows.
</details>

<details>
<summary>What should you do with a flaky consistency test?</summary>

Fix the checker's model or the bug. Never retry it; a flaky consistency test is a real signal.
</details>

---

## One-Screen Cheat Card

```text
CLAIM -> HISTORY -> CHECKER

HISTORY
  invoke, ok, fail, info
  info = may or may not have happened -> check both worlds

VIOLATIONS
  write ok t=10, read t=20 -> nil        stale read
  read 1, later read nil                 non-monotonic
  two writers after a pause              split brain

CHECKERS
  Knossos  search orders, small histories
  Elle     dependency cycles, large transactional histories
  Hercules visualise a violation

FAULTS
  kill, pause (SIGSTOP), partition, clock skew, slow disk, disk full

NUMBERS
  5 nodes, majority 3
  10K ops/s x 3,600 s = 36M ops
  ~100 B/op = 3.6 GB history
  1 in 36M = once per hour at this rate

MODEL CHECKING
  TLA+ / P: protocol design, before code
  bounded state space, produces a trace

LAYERS
  model check design
  linearizability test implementation
  monitor invariant in production
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Linearizability** | Each operation appears atomic at a point between invocation and response, respecting real time |
| **History** | The recorded operations with intervals and outcomes |
| **Info** | An operation whose outcome is unknown; may or may not have taken effect |
| **Knossos** | A checker that searches for a legal sequential order |
| **Elle** | A checker that finds transactional anomalies via dependency cycles |
| **Nemesis** | The fault injector in a Jepsen campaign |
| **G0/G1/G2** | Anomaly families: write cycle, dirty read families, anti-dependency cycle |
| **Fencing token** | A monotonic token the resource checks to reject stale writers |
| **TLA+** | A specification language with a model checker for concurrent and distributed systems |
| **Bounded model checking** | Exploring all interleavings up to a configured bound |
| **Indeterminate** | A history that is legal in one world and illegal in another |

---

## One-Minute Recall

1. What are the four outcomes in a history?
2. Why is a timeout `info`?
3. What does Knossos search for?
4. What does Elle search for?
5. Why is pause worse than kill?
6. What three layers answer "how do you know?"

<details>
<summary>Answers</summary>

1. Invoke, ok, fail, info. 2. The operation may have committed. 3. A legal sequential order. 4. A dependency cycle. 5. The process resumes with a stale lease and can act as a second leader. 6. Model checking, linearizability testing, production invariant monitoring.

</details>

### Teach-Back Challenge

Explain to a product manager, without notes, why a system can report success and still lose a customer's change.

<details>
<summary>Model answer</summary>

The success the customer sees is the server acknowledging the write, not the write being durable across every copy. If the server that acknowledged it fails before the other copies have it, a new server can take over without it, and the customer's next read shows the old value. The system was never wrong by its own health checks: every node was up, and the failover followed the rules. The loss only appears when you compare what the customer was told with what the system later returns. That is why we record the order of every operation and check it against the promise, and why we run that check while breaking the network on purpose.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain what the checker does
- [ ] 3 — I can design a workload and fault schedule
- [ ] 4 — I can defend the unknown-outcome handling
- [ ] 5 — I can choose between testing and model checking

---

## Related

- [Consistency models](consistency-models.md) — the guarantees this page tests
- [CAP and PACELC](cap-and-pacelc.md) — the trade the guarantee implies
- [Quorum mechanics](quorum-mechanics.md) — what a quorum does and does not promise
- [Raft consensus](raft-consensus.md) — the protocol most often model-checked
- [Paxos and consensus variants](paxos-and-consensus-variants.md) — the family behind LWT
- [Failure detection](failure-detection-and-recovery.md) — timeouts, leases, and false suspicion
- [Failure scenarios](failure-scenarios.md) — what these bugs look like end to end
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks "how do you know?"

---

*Calibrated to: Principal Engineer correctness interviews — the history, the unknown outcome, the fault schedule, and the three layers that answer "how do you know?"*
