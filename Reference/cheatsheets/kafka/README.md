# Apache Kafka — Quick Reference

**Coverage:** Kafka 3.6+ (KRaft production-ready), 4.0 (ZooKeeper removed). Commands use `--bootstrap-server`; ZooKeeper-only flags are omitted.

Kafka is a partitioned, replicated, append-only log. It is not a queue with one consumer per message; it is a durable log where consumers track their own position (offset). That difference drives almost every operational property below.

---

## Core Model

| Concept | Meaning | Practical consequence |
|---|---|---|
| **Topic** | Named log, split into partitions | Unit of retention and config |
| **Partition** | Ordered, immutable sequence of records | Unit of parallelism and ordering |
| **Offset** | Monotonic ID of a record within a partition | Consumer position; replay is possible |
| **Replica** | Copy of a partition on another broker | Durability and failover |
| **Leader** | Replica serving reads/writes | One per partition |
| **ISR** | In-sync replicas | `acks=all` waits for ISR |
| **Consumer group** | Consumers sharing partitions | One partition per consumer within a group |
| **Broker** | Kafka server | Owns partitions and handles I/O |
| **Controller** | Metadata authority | KRaft quorum, not a single ZooKeeper node |

**Ordering guarantee:** per partition only. If two events must be ordered, they need the same key and therefore the same partition.

---

## File Index

| File | Contents |
|---|---|
| [01-cli-topics.md](01-cli-topics.md) | Topic CRUD, partitions, configs, reassignment, leader election, KRaft |
| [02-produce-consume.md](02-produce-consume.md) | Console producer/consumer, keys, consumer groups, offsets, lag, rebalancing |
| [03-operations-tuning.md](03-operations-tuning.md) | Replication, durability, retention, performance, monitoring, capacity |
| [04-patterns-and-reliability.md](04-patterns-and-reliability.md) | Idempotence, transactions, exactly-once, retries, DLQ, outbox, schema, security |

---

## Sizing Cheat Sheet

**Partition count** — the maximum of:

```text
write parallelism  = target write throughput / per-partition write throughput
read parallelism   = target read throughput  / per-partition read throughput
consumer parallelism = max consumers you need in one group
```

Per-partition throughput with batching is commonly **10–50 MB/s** on modern hardware, but latency-sensitive workloads are limited by `linger.ms` and acknowledgment waits. Do not use 1,000 partitions "for scale": each partition costs file handles, replication traffic, controller metadata, and rebalance time.

**Example:** 100K messages/s × 1 KB = 100 MB/s ingress, RF=3 → 300 MB/s cluster write. With 3 brokers, that is 100 MB/s per broker before compaction and consumer reads. 30–60 partitions is a sane starting point; measure before doubling.

| Resource | Rule of thumb |
|---|---|
| Heap | 6–8 GB is typical; leave the rest for page cache |
| Disk | Retention × ingress × RF; keep < 70% utilized |
| Network | Ingress × RF for replication, plus consumer egress |
| Partitions per broker | Low hundreds for most clusters; thousands only with tuning |
| `min.insync.replicas` | 2 with RF=3; tolerates one broker failure |

---

## Key Rules

1. **`acks=all` + `min.insync.replicas=2` + RF=3** is the default durability posture. `acks=1` can lose data when the leader dies before replication.
2. **Never enable `unclean.leader.election.enable`** unless availability is worth data loss. It elects an out-of-sync replica.
3. **Consumer lag is the SLO**, not broker CPU. Lag in messages × message size ÷ consumer throughput = time to catch up.
4. **Rebalances are stop-the-world for a group** under the eager protocol. Use cooperative sticky assignment, static membership, and bounded `max.poll.interval.ms`.
5. **A consumer must call `poll()` within `max.poll.interval.ms`.** Long processing causes the consumer to be evicted and the partition to move.
6. **Keys determine ordering and skew.** A hot key creates a hot partition; salting or composite keys spread load at the cost of ordering.
7. **Retention is a product decision.** Time-based retention for events; log compaction for changelogs and state snapshots.
8. **Exactly-once needs three pieces:** idempotent producer, transactions, and `read_committed` consumers. It does not cover external side effects.
9. **Schema changes need a compatibility mode.** `BACKWARD` is the common default; `FULL` is safer for mixed consumers.
10. **Test failure, not just throughput.** Kill a broker, fill a disk, pause a consumer, and replay a poison message.

---

## Version Notes

| Version | Change that matters |
|---|---|
| 2.8 | KRaft preview |
| 3.0 | KRaft for new clusters; cooperative rebalancing mature |
| 3.3 | KRaft production-ready for new clusters |
| 3.6 | KRaft migration supported; `kafka-metadata-quorum` |
| 3.7 | KIP-848 consumer protocol early access |
| 4.0 | ZooKeeper removed; KRaft only |

---

## Related

- [Kafka deep dive](../../../technologies/kafka/README.md) — architecture, replication, storage, tuning
- [Notification platform HLD](../../../HLD/designs/notification-platform.md) — queue-backed fanout
- [Event-driven architecture](../../../Architecture/microservices/README.md) — patterns and trade-offs
