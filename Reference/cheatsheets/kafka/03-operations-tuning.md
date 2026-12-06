# Kafka — Operations, Durability, and Tuning

---

## Replication Model

```text
Producer ──► Leader (partition 0, broker 1)
                │  append to log
                ├──► Follower (broker 2) fetch
                └──► Follower (broker 3) fetch

High watermark (HW) = min(leader LEO, follower LEOs in ISR)
Consumers can read only up to HW (unless read_uncommitted).
```

| Term | Meaning |
|---|---|
| **LEO** | Log end offset — next offset to be written |
| **HW** | High watermark — last offset replicated to all ISR |
| **ISR** | Replicas within `replica.lag.time.max.ms` of the leader |
| **Leader epoch** | Version of leadership; prevents stale truncation |
| **Preferred leader** | First replica in the assignment list |

### Durability settings

```properties
# Broker defaults
default.replication.factor=3
min.insync.replicas=2
unclean.leader.election.enable=false
replica.lag.time.max.ms=30000
```

```properties
# Producer
acks=all
enable.idempotence=true
```

With RF=3 and `min.insync.replicas=2`:

- One broker down → writes continue.
- Two brokers down → `acks=all` writes fail with `NotEnoughReplicasException`; this is intentional. Availability is sacrificed to avoid silent data loss.
- `acks=1` keeps accepting writes with two brokers down but can lose acknowledged data.

**Do not lower `min.insync.replicas` to restore writes during an outage.** Fix the broker or accept the write outage; lowering it converts a durability guarantee into a best effort.

---

## Retention and Compaction

```properties
# Time and size retention (both can apply; earliest wins)
log.retention.hours=168
log.retention.bytes=107374182400   # 100 GB per partition
log.segment.bytes=1073741824       # 1 GB
log.retention.check.interval.ms=300000

# Compaction for changelogs and state
log.cleanup.policy=compact
min.cleanable.dirty.ratio=0.5
delete.retention.ms=86400000
```

| Policy | Keeps | Use for |
|---|---|---|
| `delete` | Records within time/size window | Event streams, metrics, logs |
| `compact` | Last value per key (plus tombstones) | CDC, state snapshots, config topics |
| `compact,delete` | Compacted within a time window | Bounded state history |

**Compaction is asynchronous and never guarantees a bound on disk.** A topic with high key churn can grow until the cleaner catches up. Monitor `kafka.log:type=LogCleanerManager` and cleanable/dirty ratios.

**Tombstones:** a null value deletes a key during compaction. The tombstone itself is retained for `delete.retention.ms`; consumers that are down longer than that can miss deletes.

---

## Broker Configuration

```properties
# Identity and roles
broker.id=1
process.roles=broker
controller.quorum.voters=1@controller1:9093,2@controller2:9093,3@controller3:9093

# Logs
log.dirs=/data1/kafka-logs,/data2/kafka-logs
num.partitions=12
default.replication.factor=3
min.insync.replicas=2

# Network
listeners=PLAINTEXT://0.0.0.0:9092,CONTROLLER://0.0.0.0:9093
advertised.listeners=PLAINTEXT://broker1.example.com:9092
num.network.threads=8
num.io.threads=16
queued.max.requests=500

# Replication
num.replica.fetchers=4
replica.fetch.max.bytes=1048576
replica.fetch.wait.max.ms=500

# Retention
log.retention.hours=168
log.segment.bytes=1073741824

# Group coordination
group.initial.rebalance.delay.ms=3000
offsets.topic.replication.factor=3
transaction.state.log.replication.factor=3
transaction.state.log.min.isr=2
```

| Config | Guidance |
|---|---|
| `num.network.threads` | 8–16; handles request parsing and responses |
| `num.io.threads` | 16–32; handles disk I/O; match disk parallelism |
| `num.replica.fetchers` | 4–8 per broker; more for high partition counts |
| `log.dirs` | One directory per physical disk; Kafka spreads partitions |
| `group.initial.rebalance.delay.ms` | 3,000 ms reduces rebalance storms during deploys |
| `auto.create.topics.enable` | `false` in production; prevents typo topics |
| `delete.topic.enable` | `true`; deletion is asynchronous |
| `log.flush.interval.messages` | Leave default; rely on replication, not fsync |

**Do not tune `log.flush.*` for durability.** Kafka's durability comes from replication. fsync-per-message destroys throughput and is not a substitute for `acks=all`.

---

## JVM and OS

```bash
# JVM (KAFKA_HEAP_OPTS)
-Xms8g -Xmx8g
-XX:+UseG1GC
-XX:MaxGCPauseMillis=20
-XX:InitiatingHeapOccupancyPercent=35
-XX:+ExplicitGCInvokesConcurrent
-XX:MetaspaceSize=96m
```

| Setting | Recommendation | Why |
|---|---|---|
| Heap | 6–8 GB | Leave remaining RAM for page cache |
| GC | G1GC | Predictable pauses at heap sizes |
| `vm.swappiness` | 1 | Avoid swapping the page cache |
| `vm.dirty_background_ratio` | 5 | Smooth background flush |
| `vm.dirty_ratio` | 60–80 | Bound dirty page stalls |
| `ulimit -n` | 100,000+ | File handles per partition segment |
| Filesystem | XFS or ext4, `noatime` | Throughput and stable metadata |
| Mount | JBOD per disk, not RAID 5 | Kafka handles disk failure; RAID adds write cost |
| Transparent huge pages | `madvise` or disable | Avoid latency spikes |

**Page cache is the performance model.** Producers write to the leader's page cache; consumers read from it; the OS flushes asynchronously. If the working set exceeds RAM, reads hit disk and latency rises.

---

## Monitoring

### Broker health

| Metric | Warning threshold | Meaning |
|---|---|---|
| `UnderReplicatedPartitions` | > 0 for 5 min | Replication falling behind |
| `OfflinePartitionsCount` | > 0 | No leader; unavailable |
| `ActiveControllerCount` | exactly 1 | Split-brain or no controller |
| `IsrShrinksPerSec` | sustained > 0 | Brokers failing to keep up |
| `UncleanLeaderElectionsPerSec` | > 0 | Data loss risk realized |
| `RequestHandlerAvgIdlePercent` | < 0.3 | I/O threads saturated |
| `NetworkProcessorAvgIdlePercent` | < 0.3 | Network threads saturated |
| Disk used | > 70% | Retention/compaction cannot keep up |
| `LeaderElectionRateAndTimeMs` | p99 > 1s | Failover instability |

### Client health

| Metric | Meaning |
|---|---|
| Consumer lag (`log-end - committed`) | Backlog in messages |
| `records-lag-max` | Worst partition lag |
| `commit-latency-avg/max` | Offset commit pressure |
| `rebalance-rate-per-hour` | Group instability |
| `request-latency-avg/p99` | Broker or network saturation |
| `record-queue-time-max` | Producer backpressure |
| `buffer-exhausted-rate` | Producer buffer too small |

### Useful commands

```bash
# Under-replicated partitions
kafka-topics.sh --bootstrap-server $BOOTSTRAP --describe --under-replicated-partitions

# Consumer lag for every group
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP --all-groups --describe

# Broker metrics via JMX (example with jmxterm)
echo 'get -b kafka.server:type=ReplicaManager,name=UnderReplicatedPartitions' | \
  java -jar jmxterm.jar -l localhost:9999

# Log dirs and disk usage
du -sh /data*/kafka-logs
```

**Alert on symptoms, not just causes:** consumer lag SLO, produce p99 latency, under-replicated partitions, and disk forecast. A broker CPU alert without lag context creates noise.

---

## Capacity Planning

```text
Ingress bytes/s      = messages/s × average record size
Replication bytes/s  = ingress × (RF - 1)
Total network out    = replication + consumer egress
Disk per day         = ingress × 86,400 × RF
Retained disk        = min(retention time, retention bytes) × partitions
```

**Worked example:**

- 50K messages/s × 2 KB = 100 MB/s ingress.
- RF=3 → 200 MB/s replication traffic.
- 3 brokers → ~67 MB/s replication per broker, plus client traffic.
- 7-day retention: 100 MB/s × 86,400 × 7 ≈ 60 TB raw; ×3 replicas ≈ 181 TB.
- With 12 TB disks and 70% usable, ~22 disks across the cluster; 8 disks per broker is a reasonable start.

**Partition count:** start with `max(ingress / 20 MB/s, consumer parallelism)` and round up. 24–48 partitions per high-volume topic is common. More partitions increase controller work, file handles, and rebalance time.

---

## Rolling Restart Procedure

```text
1. Verify RF=3, minISR=2, all partitions in-sync.
2. Disable automated deploys and alerts for the window.
3. Restart one broker at a time.
4. After each restart, wait for:
   - broker rejoins ISR
   - UnderReplicatedPartitions returns to 0
   - no offline partitions
5. Move to the next broker (different rack if possible).
6. Run a produce/consume smoke test.
7. Re-enable alerts and verify lag is stable.
```

Never restart a second broker while the first is still catching up. With RF=3 and minISR=2, two simultaneous restarts can block writes.

---

## Failure Scenarios

| Failure | Behavior | Response |
|---|---|---|
| **One broker down** | Partitions re-elect leaders; producers continue with `acks=all` | Replace/restart; watch ISR catch-up |
| **Two brokers down (RF=3)** | `minISR=2` blocks writes for affected partitions | Restore a broker; do not lower minISR |
| **Disk full** | Broker goes offline or log dir fails | Free space, move partitions, expand disk |
| **Controller failure** | KRaft elects a new controller; metadata operations pause | Verify quorum; no data loss |
| **Network partition** | ISR shrinks; minority brokers cannot replicate | Restore network; avoid unclean election |
| **ZooKeeper-era split brain** | Not applicable in KRaft | Migrate to KRaft |
| **Poison message** | Consumer crashes repeatedly on one record | DLQ, skip with logging, fix producer |
| **Hot partition** | One broker saturated, others idle | Salt key, repartition, dedicated topic |
| **Reassignment saturation** | ISR shrinks, latency spikes | Throttle reassignment; pause and resume |

### Rack awareness

```properties
broker.rack=us-east-1a
```

Kafka places replicas across racks when `broker.rack` is set. With RF=3 across three AZs, a single AZ failure leaves two replicas and preserves `minISR=2`. Without rack awareness, all three replicas can land in one AZ.

---

## Tiered Storage (3.6+)

```properties
remote.log.storage.system.enable=true
remote.log.storage.manager.class.name=org.apache.kafka.server.log.remote.storage.RemoteLogStorageManager
```

Tiered storage moves closed log segments to object storage (S3/GCS), keeping only recent data on brokers. It reduces local disk and speeds scaling, at the cost of:

- Higher read latency for historical data.
- A new dependency (object store) and its failure modes.
- More complex restore and consistency testing.

Use it for long retention with rare replay, not for latency-sensitive tail reads.

---

## Common Operational Mistakes

1. **RF=1 in production.** A broker restart loses data and availability.
2. **`min.insync.replicas=1` with `acks=all`.** `acks=all` then means "the leader wrote it," which is not durable.
3. **Unclean leader election enabled "for availability."** It silently truncates data.
4. **Unbounded consumer processing.** `max.poll.interval.ms` eviction causes duplicate work.
5. **Too many partitions.** Rebalance time and metadata cost grow; 10,000 partitions per broker is not free.
6. **No consumer lag alert.** Disk and CPU look fine while the product is hours behind.
7. **Compaction assumed to bound disk.** It does not; monitor cleaner backlog.
8. **Restarting brokers together.** Two simultaneous failures can block writes.
9. **Ignoring rack placement.** RF=3 in one AZ is RF=1 against an AZ failure.
10. **No replay plan.** Retention is only useful if consumers can actually reprocess.

---

## Related

- [Topics and CLI](01-cli-topics.md)
- [Produce and consume](02-produce-consume.md)
- [Patterns and reliability](04-patterns-and-reliability.md)
- [Kafka deep dive](../../../technologies/kafka/README.md)
