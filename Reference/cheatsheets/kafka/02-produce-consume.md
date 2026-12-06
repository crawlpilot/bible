# Kafka — Produce, Consume, and Consumer Groups

---

## Console Producer

```bash
BOOTSTRAP="broker1:9092,broker2:9092,broker3:9092"

# Plain text, one message per line
kafka-console-producer.sh --bootstrap-server $BOOTSTRAP --topic orders.events

# Keys and values separated by ':'
kafka-console-producer.sh --bootstrap-server $BOOTSTRAP --topic orders.events \
  --property parse.key=true --property key.separator=:

# Durability and compression
kafka-console-producer.sh --bootstrap-server $BOOTSTRAP --topic orders.events \
  --producer-property acks=all \
  --producer-property enable.idempotence=true \
  --producer-property compression.type=zstd

# Send a file
kafka-console-producer.sh --bootstrap-server $BOOTSTRAP --topic orders.events < events.jsonl

# Send with a specific partition (bypasses the key partitioner)
kafka-console-producer.sh --bootstrap-server $BOOTSTRAP --topic orders.events \
  --property parse.key=true --property key.separator=: \
  --property partitioner.class=org.apache.kafka.clients.producer.internals.DefaultPartitioner
```

The console producer is for debugging. It does not retry intelligently, does not expose delivery callbacks, and is slow. Use a real client for load.

---

## Console Consumer

```bash
# Read new messages as a group member
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --group debug-orders

# Read from the beginning (new group only)
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --group debug-orders --from-beginning

# Print key, partition, offset, timestamp
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --group debug-orders \
  --property print.key=true \
  --property print.partition=true \
  --property print.offset=true \
  --property print.timestamp=true \
  --property key.separator=' | '

# Read a fixed number and exit
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --group debug-orders --max-messages 100 --timeout-ms 5000

# Read one partition from a specific offset (no group management)
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --partition 3 --offset 150000 --max-messages 20

# Read only committed transactional messages
kafka-console-consumer.sh --bootstrap-server $BOOTSTRAP \
  --topic orders.events --group debug-orders --isolation-level read_committed
```

`--partition` bypasses consumer-group assignment. Do not combine it with `--group` when you expect coordinated consumption.

---

## Keys, Partitioning, and Ordering

```java
// Default partitioner: murmur2(key) % numPartitions
ProducerRecord<String, String> record =
    new ProducerRecord<>("orders.events", orderId, payload);

// Explicit partition: ordering is per partition, not per key
new ProducerRecord<>("orders.events", 3, orderId, payload);
```

| Requirement | Key choice | Trade-off |
|---|---|---|
| All events for an entity in order | `orderId` | Hot entities create hot partitions |
| Even spread | Random / null key | No ordering |
| Per-tenant order | `tenantId` | Large tenants dominate a partition |
| Per-entity order + spread | `tenantId:orderId` | Ordering only within the composite key |

**Hot partition test:** if one key is > 10% of traffic, it can saturate a broker while others idle. Salt the key (`key#0..N`) and accept that ordering is now per salt, or split the entity.

---

## Producer Configuration

```java
Properties props = new Properties();
props.put("bootstrap.servers", "broker1:9092,broker2:9092,broker3:9092");
props.put("key.serializer", "org.apache.kafka.common.serialization.StringSerializer");
props.put("value.serializer", "org.apache.kafka.common.serialization.StringSerializer");

// Durability
props.put("acks", "all");
props.put("enable.idempotence", "true");
props.put("retries", Integer.MAX_VALUE);
props.put("max.in.flight.requests.per.connection", "5");

// Throughput
props.put("linger.ms", "5");
props.put("batch.size", "32768");
props.put("compression.type", "zstd");

// Safety
props.put("delivery.timeout.ms", "120000");
props.put("request.timeout.ms", "30000");

try (Producer<String, String> producer = new KafkaProducer<>(props)) {
    producer.send(new ProducerRecord<>("orders.events", orderId, json), (metadata, ex) -> {
        if (ex != null) {
            log.error("send failed for {}", orderId, ex);
        } else {
            log.debug("partition={} offset={}", metadata.partition(), metadata.offset());
        }
    });
}
```

| Config | Default | Effect | Recommendation |
|---|---|---|---|
| `acks` | `all` (3.0+) | Durability vs latency | `all` |
| `enable.idempotence` | `true` (3.0+) | Dedup retries, ordering | `true` |
| `max.in.flight.requests.per.connection` | 5 | Pipelining | 5 with idempotence; 1 without |
| `linger.ms` | 5 | Batching delay | 5–20 ms for throughput; 0 for latency |
| `batch.size` | 16384 | Max batch bytes | 32–64 KB with compression |
| `compression.type` | `none` | Network/disk cost | `zstd` or `lz4` |
| `delivery.timeout.ms` | 120000 | Total send deadline | Must exceed broker outage tolerance |
| `retries` | 2147483647 | Retry count | Keep high with idempotence |
| `buffer.memory` | 33554432 | Client buffer | Raise for bursty producers, watch heap |

**Idempotence preserves ordering even with 5 in-flight requests** because the broker deduplicates by producer ID and sequence number. Without it, retries can reorder records.

---

## Consumer Configuration and Poll Loop

```java
Properties props = new Properties();
props.put("bootstrap.servers", "broker1:9092,broker2:9092,broker3:9092");
props.put("group.id", "orders-consumer");
props.put("key.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
props.put("value.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");

props.put("enable.auto.commit", "false");
props.put("auto.offset.reset", "earliest");
props.put("isolation.level", "read_committed");
props.put("max.poll.records", "500");
props.put("max.poll.interval.ms", "300000");
props.put("session.timeout.ms", "45000");
props.put("heartbeat.interval.ms", "3000");
props.put("partition.assignment.strategy",
    "org.apache.kafka.clients.consumer.CooperativeStickyAssignor");
props.put("group.instance.id", hostname); // static membership

try (Consumer<String, String> consumer = new KafkaConsumer<>(props)) {
    consumer.subscribe(List.of("orders.events"), new ConsumerRebalanceListener() {
        @Override public void onPartitionsRevoked(Collection<TopicPartition> partitions) {
            consumer.commitSync(); // commit before losing partitions
        }
        @Override public void onPartitionsAssigned(Collection<TopicPartition> partitions) {
            // seek to stored offsets if using an external store
        }
    });

    while (running) {
        ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(500));
        for (ConsumerRecord<String, String> record : records) {
            process(record); // idempotent
        }
        consumer.commitSync(); // at-least-once: process then commit
    }
}
```

| Config | Default | Effect | Recommendation |
|---|---|---|---|
| `enable.auto.commit` | `true` | Commits every 5s in `poll()` | `false` for control |
| `auto.offset.reset` | `latest` | Behavior with no offset | `earliest` for new consumers; `latest` for live-only |
| `max.poll.records` | 500 | Records per poll | Bound by processing time, not count alone |
| `max.poll.interval.ms` | 300000 | Max time between polls | > worst-case batch processing |
| `session.timeout.ms` | 45000 | Liveness detection | 10–45s; lower detects faster, more false positives |
| `heartbeat.interval.ms` | 3000 | Heartbeat cadence | ~1/3 of session timeout |
| `fetch.min.bytes` | 1 | Wait for data | Raise for throughput, adds latency |
| `fetch.max.wait.ms` | 500 | Max wait for `fetch.min.bytes` | 100–500 ms |
| `isolation.level` | `read_uncommitted` | Transaction visibility | `read_committed` for exactly-once |
| `partition.assignment.strategy` | Range+Cooperative | Rebalance behavior | CooperativeSticky |

**Processing time is the constraint.** If a batch takes 6 minutes and `max.poll.interval.ms` is 5 minutes, the consumer is evicted mid-batch, the partition moves, and the work is repeated. Reduce `max.poll.records` or move long work to a worker pool with backpressure.

---

## Offset Management

```bash
# List groups
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP --list

# Describe lag, current offset, log-end offset, members
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --describe --group orders-consumer

# Include member assignments and client IDs
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --describe --group orders-consumer --members --verbose

# Group state: Stable, PreparingRebalance, CompletingRebalance, Empty, Dead
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --describe --group orders-consumer --state

# Reset offsets (group must be inactive)
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --group orders-consumer --topic orders.events \
  --reset-offsets --to-earliest --execute

# Reset to a timestamp
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --group orders-consumer --topic orders.events \
  --reset-offsets --to-datetime 2026-12-01T00:00:00.000 --execute

# Shift by a relative amount
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --group orders-consumer --topic orders.events \
  --reset-offsets --shift-by -10000 --execute

# Delete a group (must be inactive)
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --delete --group orders-consumer

# Delete offsets for one topic (3.0+)
kafka-consumer-groups.sh --bootstrap-server $BOOTSTRAP \
  --delete-offsets --group orders-consumer --topic orders.events
```

### Lag math

```text
lag (messages)      = log-end-offset - committed-offset
catch-up time (s)   = lag / consumer throughput (messages/s)
consumer throughput = partitions assigned × records/s per partition
```

If a consumer handles 2,000 records/s per partition and owns 6 partitions, it drains 12,000 records/s. A 1M record backlog takes ~83 seconds, ignoring new arrivals.

### Delivery semantics

| Semantics | Commit point | Failure result | Implementation |
|---|---|---|---|
| At-most-once | Before processing | Message lost | Commit then process |
| At-least-once | After processing | Duplicate | Process then commit; idempotent consumer |
| Exactly-once (Kafka) | In a transaction | No duplicate in Kafka | Transactional producer + `sendOffsetsToTransaction` |
| Effectively-once | After processing + dedup | No visible duplicate | Unique key + upsert/dedup table |

**At-least-once is the default in practice.** Make the consumer idempotent with a natural key (order ID, event ID) and a dedup store.

---

## Rebalancing

| Cause | Prevention |
|---|---|
| Consumer joins/leaves | Static membership (`group.instance.id`) |
| Deploy restarts all consumers | Rolling restart; cooperative protocol |
| `max.poll.interval.ms` exceeded | Smaller batches, async processing, more consumers |
| Topic partition count changes | Plan partitions up front; accept one rebalance |
| Subscription changes | Keep subscriptions stable across instances |
| Session timeout | Tune timeout/heartbeat; check GC pauses and network |

**Eager vs cooperative:**

- **Eager (RangeAssignor, RoundRobin):** all consumers revoke all partitions, then reassign. Stop-the-world.
- **CooperativeSticky:** revokes only moved partitions; incremental. Can require multiple rebalance rounds.
- **KIP-848 (3.7+):** broker-side group coordinator, incremental reconciliation; faster and less client work.

During a rebalance, commits can fail with `RebalanceInProgressException`. Commit in `onPartitionsRevoked`, retry transient commit failures, and do not commit offsets for partitions you no longer own.

---

## Common Failures

| Symptom | Cause | Fix |
|---|---|---|
| Consumer never gets messages | Wrong group offset, `auto.offset.reset=latest` | `--from-beginning` or reset offsets |
| Lag grows linearly | Consumer throughput < ingress | Add partitions/consumers; optimize processing |
| Lag spikes then recovers | Rebalance or downstream slowdown | Check group state, GC, downstream latency |
| Duplicate processing | Commit after process, crash before commit | Idempotent consumer, dedup key |
| `CommitFailedException` | Rebalance or `max.poll.interval` exceeded | Commit before revoke; reduce batch |
| `OffsetOutOfRangeException` | Offset below log start | Reset to earliest/latest; check retention |
| One partition idle | More consumers than partitions | Add partitions or reduce consumers |
| One partition hot | Key skew | Salt key, composite key, or dedicated topic |

---

## Related

- [Topics and CLI](01-cli-topics.md)
- [Operations and tuning](03-operations-tuning.md)
- [Patterns and reliability](04-patterns-and-reliability.md)
