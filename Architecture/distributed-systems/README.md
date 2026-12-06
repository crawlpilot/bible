# Distributed Systems

> The mechanisms that keep a system correct when nodes fail, messages are delayed, and clocks disagree. Read the foundations first, then use the consensus and coordination files as deep-dive references during design interviews.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [consistency-models.md](consistency-models.md) | Linearizability through eventual consistency, with anomaly examples such as two users booking the last room, and the coordination cost of each guarantee. | Lets you name the guarantee a design actually provides, per operation, instead of saying "strong consistency" for the whole system. |
| [replication-patterns.md](replication-patterns.md) | Single-leader, multi-leader, and leaderless replication; lag anomalies; quorum math for R + W > N. | Replication topology determines which stale-read bugs you will debug in production. |
| [partitioning-strategies.md](partitioning-strategies.md) | Range, hash, and directory partitioning; hot partitions from monotonic keys; rebalancing and secondary indexes. | Sharding mistakes look like capacity problems but are usually key-design problems. |
| [time-and-causality.md](time-and-causality.md) | Clock drift, leap seconds, Lamport clocks, vector clocks, and hybrid or TrueTime-style ordering. | Explains why timestamp ordering fails and when logical clocks are required. |
| [idempotency-and-exactly-once.md](idempotency-and-exactly-once.md) | At-most-once, at-least-once, and exactly-once semantics; Two Generals; idempotency keys and deduplication stores. | Every retry path needs this; payments and messaging interviews probe it directly. |
| [failure-detection-and-recovery.md](failure-detection-and-recovery.md) | Heartbeats, phi-accrual detectors, FLP impossibility, split brain, fencing, and recovery behavior. | Distinguishing a slow node from a dead node is the core partial-failure problem. |
| [raft-consensus.md](raft-consensus.md) | Raft leader election, log replication, safety rules, membership changes, and snapshots, based on the 2014 paper. | The consensus protocol you are most likely to be asked to explain step by step. |
| [paxos-and-consensus-variants.md](paxos-and-consensus-variants.md) | Single- and multi-decree Paxos, proposer/acceptor/learner roles, quorum overlap, ZAB, and Byzantine fault tolerance trade-offs. | Interviewers use Paxos to test whether you understand why consensus is safe, not only how Raft works. |
| [distributed-locking-and-coordination.md](distributed-locking-and-coordination.md) | Lock TTLs versus process pauses, fencing tokens, lease renewal, and the limits of Redlock-style locks. | Prevents the double-write corruption that naive Redis locks allow. |
| [distributed-transactions.md](distributed-transactions.md) | Two-phase commit, three-phase commit, sagas with compensations, transactional outbox, and failure handling. | The choice between 2PC and saga drives service boundaries and consistency design. |
| [multi-region-distribution.md](multi-region-distribution.md) | Active-passive and active-active topologies, RPO/RTO, replication lag, data sovereignty, and multi-region consensus. | The capstone problem: latency, availability, and compliance at the same time. |
| [write-ahead-log-and-storage-internals.md](write-ahead-log-and-storage-internals.md) | WAL record anatomy, LSNs, PostgreSQL and MySQL write paths, checkpoints, group commit, and the log as a replication primitive. | Durability claims are only credible if you can explain fsync and crash recovery. |
| [network-components-deep-dive.md](network-components-deep-dive.md) | OSI-layer taxonomy of forward and reverse proxies, L4/L7 load balancers, Nginx, HAProxy, Envoy, DNS/GSLB, and service-mesh east-west traffic. | The ingress path is where TLS, retries, timeouts, and much of your tail latency actually live. |
| [gossip-protocols-and-epidemic-broadcast.md](gossip-protocols-and-epidemic-broadcast.md) | Epidemic dissemination (SIR model), push/pull gossip, convergence math, SWIM membership, anti-entropy, and gossip versus consensus. | Cluster membership and failure detection at hundreds of nodes are gossip problems. |
| [crdts-and-conflict-resolution.md](crdts-and-conflict-resolution.md) | Last-write-wins, operational transformation, CRDT counters/sets/registers/sequences, and when convergence beats coordination. | The main alternative to consensus for offline and multi-leader writes, with explicit data-loss trade-offs. |
| [failure-scenarios.md](failure-scenarios.md) | Five worked end-to-end failures: duplicate charge on failover, multi-region oversell, poison Kafka message, expired lock, retry storm. Each has a timeline, detection, blast radius, mitigation, recovery, and trade-off. | The synthesis file: ties consistency, idempotency, locking, messaging, and resilience into the answer an interviewer actually wants. |

## Reading Order

1. [consistency-models.md](consistency-models.md) — establishes the vocabulary and the cost of each guarantee.
2. [replication-patterns.md](replication-patterns.md) — shows which topologies produce those guarantees and which anomalies they permit.
3. [partitioning-strategies.md](partitioning-strategies.md) — completes the data-layout picture and explains hot partitions.
4. [time-and-causality.md](time-and-causality.md) — explains why ordering is hard before you rely on timestamps.
5. [idempotency-and-exactly-once.md](idempotency-and-exactly-once.md) — makes every retry path safe.
6. [failure-detection-and-recovery.md](failure-detection-and-recovery.md) — introduces partial failure and split brain.
7. [raft-consensus.md](raft-consensus.md) — the most readable path into consensus.
8. [paxos-and-consensus-variants.md](paxos-and-consensus-variants.md) — the theory and the variants behind it.
9. [distributed-locking-and-coordination.md](distributed-locking-and-coordination.md) — applies consensus to leases and fencing.
10. [distributed-transactions.md](distributed-transactions.md) — apply it across services rather than replicas.
11. [multi-region-distribution.md](multi-region-distribution.md) — combines latency, replication, and compliance.
12. [write-ahead-log-and-storage-internals.md](write-ahead-log-and-storage-internals.md) — grounds durability on a single node.
13. [network-components-deep-dive.md](network-components-deep-dive.md) — follows the request path into the cluster.
14. [gossip-protocols-and-epidemic-broadcast.md](gossip-protocols-and-epidemic-broadcast.md) — scales membership without consensus.
15. [crdts-and-conflict-resolution.md](crdts-and-conflict-resolution.md) — closes with the coordination-free alternative.
16. [failure-scenarios.md](failure-scenarios.md) — synthesizes everything into five end-to-end failure analyses.

## How to Use This Section

- Read consistency, replication, and partitioning before attempting any multi-region design; otherwise the trade-offs become memorized slogans.
- For each design, write one sentence naming the consistency model per operation and the behavior during a partition.
- Drill Raft and Paxos on a whiteboard with three and five nodes; be able to lose a leader mid-reply and explain recovery.
- Produce a one-page decision memo for the system you are designing: consistency choice, replication topology, partition key, failure detection, and recovery owner.
- When an interviewer asks "what if a node dies?", answer with detection time, blast radius, degraded behavior, and recovery time, not just "we have replicas".

## Gap List

- No single file synthesizes CAP and PACELC into one decision table; the position is spread across consistency, replication, and multi-region files.
- Quorum mechanics appear mainly inside replication and consensus; there is no dedicated treatment of quorum reads/writes, read repair, and hinted handoff.
- No treatment of formal verification or linearizability testing (Jepsen-style), which is how these claims are actually validated.
