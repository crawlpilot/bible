# Distributed Systems

> **Correctness under failure is not a feature you add. It is a property you can name, test, and lose.**
>
> This folder covers the mechanisms that keep a system correct when nodes fail, messages are delayed, and clocks disagree — and the evidence that the claim is true.

**Reading time:** 60 seconds for the map, 10 minutes for one mechanism, 45 minutes for the full path.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The four questions](#the-four-questions) | What every design must answer |
| **⏱️ 10 minutes** | [CAP and PACELC](cap-and-pacelc.md) + [Quorum mechanics](quorum-mechanics.md) | The guarantee per operation and what replication actually promises |
| **🧠 45 minutes** | [The reading order](#reading-order) | Consistency, consensus, repair, and the evidence |

### 🧭 Your Progress

- [ ] Name the guarantee per operation
- [ ] Explain the quorum overlap and its preconditions
- [ ] Describe the partition behaviour in user terms
- [ ] Trace a write through replication
- [ ] Explain consensus and why it is not a quorum
- [ ] Test the claim
- [ ] Recover from a failure scenario

---

## The Four Questions

Every document here should let you answer these for a specific operation:

1. **What is the guarantee**, named precisely — linearizable, serializable, read-your-writes, eventual?
2. **What happens during a partition**, in terms the user can understand?
3. **How is a stale or lost write repaired**, and how long does the repair take?
4. **How do you know** — what test, model, or monitor would falsify the claim?

A design that cannot answer all four has a slogan, not a consistency model.

---

## Foundations

| File | What it covers | Why it matters |
|---|---|---|
| [consistency-models.md](consistency-models.md) | Linearizability through eventual consistency, with anomaly examples and the coordination cost of each guarantee | Name the guarantee a design provides, per operation |
| [cap-and-pacelc.md](cap-and-pacelc.md) | The precise CAP statement, PACELC's normal-case trade, the four positions, and a per-operation decision table | The one page that replaces a hundred "pick two" slides |
| [replication-patterns.md](replication-patterns.md) | Single-leader, multi-leader, and leaderless replication; lag anomalies; quorum math | Replication topology determines which stale-read bugs you debug |
| [quorum-mechanics.md](quorum-mechanics.md) | `R + W > N`, availability arithmetic, read repair, hinted handoff, sloppy quorum, and the repair path | The overlap guarantee and the four ways it fails |
| [partitioning-strategies.md](partitioning-strategies.md) | Range, hash, and directory partitioning; hot partitions; rebalancing; secondary indexes | Sharding mistakes look like capacity problems but are key-design problems |
| [time-and-causality.md](time-and-causality.md) | Clock drift, Lamport clocks, vector clocks, hybrid and TrueTime-style ordering | Why timestamp ordering fails and when logical clocks are required |
| [idempotency-and-exactly-once.md](idempotency-and-exactly-once.md) | At-most-once, at-least-once, exactly-once; idempotency keys; deduplication stores | Every retry path needs this; payments probe it directly |
| [write-ahead-log-and-storage-internals.md](write-ahead-log-and-storage-internals.md) | WAL anatomy, LSNs, PostgreSQL and MySQL write paths, checkpoints, group commit | Durability claims are only credible if you can explain fsync |

## Consensus and Coordination

| File | What it covers | Why it matters |
|---|---|---|
| [failure-detection-and-recovery.md](failure-detection-and-recovery.md) | Heartbeats, phi-accrual detectors, FLP, split brain, fencing, recovery | Distinguishing a slow node from a dead node is the core partial-failure problem |
| [raft-consensus.md](raft-consensus.md) | Leader election, log replication, safety, membership changes, snapshots | The consensus protocol you are most likely to explain step by step |
| [paxos-and-consensus-variants.md](paxos-and-consensus-variants.md) | Single- and multi-decree Paxos, quorum overlap, ZAB, Byzantine trade-offs | Why consensus is safe, not only how Raft works |
| [distributed-locking-and-coordination.md](distributed-locking-and-coordination.md) | Lock TTLs vs process pauses, fencing tokens, leases, Redlock's limits | Prevents the double-write corruption that naive Redis locks allow |
| [distributed-transactions.md](distributed-transactions.md) | 2PC, 3PC, sagas, the outbox, failure handling | The choice between 2PC and saga drives service boundaries |
| [network-components-deep-dive.md](network-components-deep-dive.md) | Proxies, L4/L7 load balancers, Nginx, HAProxy, Envoy, DNS, service mesh | The ingress path is where retries, timeouts, and tail latency live |
| [gossip-protocols-and-epidemic-broadcast.md](gossip-protocols-and-epidemic-broadcast.md) | SIR dissemination, push/pull gossip, convergence, SWIM, anti-entropy | Membership at hundreds of nodes is a gossip problem |

## Failure and Verification

| File | What it covers | Why it matters |
|---|---|---|
| [linearizability-testing.md](linearizability-testing.md) | Histories, unknown outcomes, fault injection, Elle and Knossos, TLA+ | The only artifact that answers "how do you know?" |
| [failure-scenarios.md](failure-scenarios.md) | Five end-to-end failures: duplicate charge, multi-region oversell, poison message, expired lock, retry storm | The synthesis file: consistency, idempotency, locking, and resilience in one answer |
| [crdts-and-conflict-resolution.md](crdts-and-conflict-resolution.md) | LWW, OT, CRDT counters/sets/registers/sequences | The coordination-free alternative, with explicit data-loss trade-offs |
| [multi-region-distribution.md](multi-region-distribution.md) | Active-passive, active-active, RPO/RTO, consensus, residency, service topology | The capstone: latency, availability, and compliance at once |

---

## Reading Order

1. [Consistency models](consistency-models.md) — the vocabulary and the cost of each guarantee.
2. [CAP and PACELC](cap-and-pacelc.md) — the decision table for a partition and for normal operation.
3. [Replication patterns](replication-patterns.md) — which topologies produce which guarantees.
4. [Quorum mechanics](quorum-mechanics.md) — the overlap, the repair path, and the sloppy-quorum trap.
5. [Partitioning strategies](partitioning-strategies.md) — the data layout and hot partitions.
6. [Time and causality](time-and-causality.md) — why ordering is hard before you rely on timestamps.
7. [Idempotency and exactly-once](idempotency-and-exactly-once.md) — making every retry safe.
8. [Failure detection](failure-detection-and-recovery.md) — partial failure and split brain.
9. [Raft](raft-consensus.md) — the most readable path into consensus.
10. [Paxos](paxos-and-consensus-variants.md) — the theory and the variants.
11. [Distributed locking](distributed-locking-and-coordination.md) — leases, fencing, and their limits.
12. [Distributed transactions](distributed-transactions.md) — 2PC, sagas, and the outbox across services.
13. [Multi-region distribution](multi-region-distribution.md) — latency, replication, residency, and cells.
14. [Write-ahead log](write-ahead-log-and-storage-internals.md) — durability on a single node.
15. [Network components](network-components-deep-dive.md) — the request path into the cluster.
16. [Gossip](gossip-protocols-and-epidemic-broadcast.md) — membership without consensus.
17. [CRDTs](crdts-and-conflict-resolution.md) — the coordination-free alternative.
18. [Linearizability testing](linearizability-testing.md) — how the claims are validated.
19. [Failure scenarios](failure-scenarios.md) — everything applied end to end.

---

## How to Use This Section

- Read consistency, replication, quorum, and partitioning before any multi-region design; otherwise the trade-offs become memorized slogans.
- For each design, write one sentence naming the consistency model per operation and the behaviour during a partition.
- Compute the availability of the quorum you chose, not the availability of a node.
- Drill Raft and Paxos on a whiteboard with three and five nodes; lose a leader mid-reply and explain recovery.
- Name the repair path: read repair, hints, anti-entropy, and which data it does not cover.
- When an interviewer asks "what if a node dies?", answer with detection time, blast radius, degraded behaviour, and recovery time.
- When an interviewer asks "how do you know?", answer with the history, the fault schedule, and the checker.

---

## Gap Status

| Gap | Status | Where it now lives |
|---|---|---|
| CAP and PACELC in one decision table | Closed | [CAP and PACELC](cap-and-pacelc.md) |
| Quorum reads/writes, read repair, hinted handoff | Closed | [Quorum mechanics](quorum-mechanics.md) |
| Formal verification and linearizability testing | Closed | [Linearizability testing](linearizability-testing.md) |
| Multi-region service topology and data residency | Closed | [Multi-region distribution](multi-region-distribution.md#service-topology-and-data-residency) |

### What Is Still Open

| Gap | Why it matters | Next step |
|---|---|---|
| Real-world consensus comparison | Raft and Paxos are covered; etcd, ZooKeeper, and Spanner are references | Add a comparison with failure traces and operational trade-offs |
| Clock-bound transactions in practice | TrueTime is explained; CockroachDB and Spanner commit paths are not compared | Add a worked commit-wait and uncertainty comparison |
| Message ordering and delivery semantics | Kafka is covered elsewhere; queue semantics are spread across docs | A single producer/consumer semantics decision table |
| Failure-detection tuning | Phi-accrual is described; no worked thresholds | Add a detector tuning guide with false-positive math |

---

## Cross-References

- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks these questions
- [Microservices: sagas](../microservices/saga-orchestration-vs-choreography.md) — workflows across services
- [Database design: isolation](../db-design/isolation-levels-and-write-skew.md) — the single-node version of these anomalies
- [Multi-region distribution](multi-region-distribution.md) — the capstone
- [Reference: Kafka](../../Reference/cheatsheets/README.md) — delivery semantics in practice

---

### Confidence Check

- [ ] 1 — I can name the guarantee per operation
- [ ] 2 — I can explain the quorum overlap and its preconditions
- [ ] 3 — I can trace a write through replication and repair
- [ ] 4 — I can explain why consensus is not a quorum
- [ ] 5 — I can design a test that would falsify the claim

---

*Calibrated to: Principal Engineer distributed-systems interviews — a guarantee per operation, a quorum that survives a failure, a repair path, and a test that could falsify the claim.*
