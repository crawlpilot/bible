# Kafka — Reliability Patterns and Exactly-Once

---

## Delivery Guarantees

| Guarantee | Producer | Consumer | Result |
|---|---|---|---|
| At-most-once | No retries | Commit before process | Loss possible |
| At-least-once | Retries + idempotence | Process then commit | Duplicates possible |
| Exactly-once (Kafka) | Transactions | `read_committed` | No duplicates in Kafka |
| Effectively-once | Idempotent producer | Dedup/upsert | No visible duplicates |

**Exactly-once is a scope, not a property.** Kafka transactions make Kafka reads and writes atomic. They do not make an HTTP call, a database write, or an email send exactly-once. For external side effects, use idempotency keys and an outbox.

---

## Idempotent Producer

```properties
enable.idempotence=true
acks=all
retries=2147483647
max.in.flight.requests.per.connection=5
```

How it works:

1. Producer obtains a **producer ID (PID)** from the broker.
2. Each record gets a monotonically increasing **sequence number** per partition.
3. Broker tracks the last sequence per `(PID, partition)` and rejects duplicates.
4. On retry after a timeout, the broker recognizes the sequence and returns the original offset instead of appending again.
5. `max.in.flight=5` is safe because the broker reorders by sequence; ordering is preserved.

**Limits:** idempotence is per producer session. A process restart gets a new PID, so a retry after restart can duplicate unless the consumer deduplicates.

---

## Transactions

```java
Properties props = new Properties();
props.put("bootstrap.servers", BOOTSTRAP);
props.put("transactional.id", "orders-transformer-1"); // stable, unique per instance
props.put("enable.idempotence", "true");
props.put("key.serializer", StringSerializer.class.getName());
props.put("value.serializer", StringSerializer.class.getName());

Producer<String, String> producer = new KafkaProducer<>(props);
producer.initTransactions(); // fences previous instance with the same transactional.id

try {
    producer.beginTransaction();

    for (ConsumerRecord<String, String> record : records) {
        String result = transform(record.value());
        producer.send(new ProducerRecord<>("orders.enriched", record.key(), result));
    }

    // Commit consumer offsets as part of the same transaction
    producer.sendOffsetsToTransaction(currentOffsets, consumer.groupMetadata());
    producer.commitTransaction();
} catch (Exception e) {
    producer.abortTransaction();
    throw e;
}
```

```properties
# Consumer side
isolation.level=read_committed
```

| Concept | Meaning |
|---|---|
| `transactional.id` | Stable identity; a new instance with the same ID fences the old one |
| `initTransactions()` | Obtains PID and epoch; aborts stale transactions |
| `sendOffsetsToTransaction()` | Makes output + offset commit atomic |
| `read_committed` | Hides records from aborted transactions |
| `transaction.timeout.ms` | Client-side transaction deadline (default 60s) |
| `transaction.max.timeout.ms` | Broker cap (default 15 min) |

**Fencing is the point.** If a zombie producer with an old epoch tries to write, the broker rejects it with `ProducerFencedException`. This prevents two instances from both committing.

**Transaction cost:** each transaction adds control records and broker-side coordination. Do not wrap every message in its own transaction; batch a poll's worth of work.

---

## Exactly-Once Consume-Transform-Produce

```text
Read input (read_committed)
  → transform
  → produce output
  → sendOffsetsToTransaction
  → commitTransaction

Crash before commit: transaction aborts; input offsets not committed; retry.
Crash after commit: output visible; offsets committed; no reprocessing.
```

This works when **input and output are both Kafka topics in the same cluster**. For cross-cluster or external sinks, use the outbox pattern or an idempotent sink.

---

## Outbox Pattern (database + Kafka)

The dual-write problem: writing to a database and publishing to Kafka are two separate operations. One can succeed while the other fails.

```text
┌─────────────┐   1. BEGIN
│  Service    │   2. INSERT order
│             │   3. INSERT outbox(event)
│             │   4. COMMIT
└──────┬──────┘
       │
       ▼
┌─────────────┐   5. poll unpublished rows
│  CDC /      │   6. publish to Kafka
│  Relay      │   7. mark published (or rely on Kafka offset)
└─────────────┘
```

```sql
CREATE TABLE outbox (
    id           BIGSERIAL PRIMARY KEY,
    aggregate_id TEXT NOT NULL,
    event_type   TEXT NOT NULL,
    payload      JSONB NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ
);

CREATE INDEX outbox_unpublished ON outbox (id) WHERE published_at IS NULL;
```

**Relay options:**

| Option | How | Trade-off |
|---|---|---|
| Polling publisher | `SELECT ... FOR UPDATE SKIP LOCKED` then publish | Simple; polling latency and DB load |
| CDC (Debezium) | Tail the WAL/binlog | Low latency; operational complexity |
| Transactional outbox + Kafka transaction | Publish and mark in one Kafka transaction | Only works if the "mark" is also Kafka |

**Idempotency:** the relay may publish twice. Consumers must deduplicate on `event_id` or use an upsert keyed by aggregate version.

---

## Retry Topics and Dead Letters

Blocking retries in the consumer stall the partition and cause rebalance storms. Use **non-blocking retries** with delay topics.

```text
orders.events
   │ failure
   ▼
orders.retry.5s ──► orders.retry.1m ──► orders.retry.10m ──► orders.dlq
```

```java
// Producer side: attach attempt metadata
record.headers().add("x-attempt", ByteBuffer.wrap(String.valueOf(attempt).getBytes()));
record.headers().add("x-first-seen", ByteBuffer.wrap(firstSeen.toString().getBytes()));
record.headers().add("x-error", ByteBuffer.wrap(error.getClass().getSimpleName().getBytes()));
```

| Rule | Why |
|---|---|
| Classify errors: transient vs permanent | Retrying a schema error wastes hours |
| Cap attempts (e.g., 5) | Prevents infinite loops |
| Preserve original topic/partition/offset in headers | Enables replay and debugging |
| DLQ has an owner and an alert | Otherwise it is a graveyard |
| Replay is a first-class tool | Fix the bug, then re-drive the DLQ |
| Add jitter to delay | Avoid thundering herds |

**Poison pill:** a message that always fails. Detect repeated failures for the same key/offset, move it to the DLQ, and continue. Never let one record block a partition forever.

---

## Idempotent Consumer

```sql
-- Dedup table keyed by event ID
CREATE TABLE processed_events (
    event_id     UUID PRIMARY KEY,
    consumer     TEXT NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

BEGIN;
INSERT INTO processed_events (event_id, consumer) VALUES ($1, 'orders') ON CONFLICT DO NOTHING;
-- if inserted, apply the side effect
UPDATE orders SET status = 'paid' WHERE order_id = $2 AND status = 'pending';
COMMIT;
```

| Approach | Duplicate window | Notes |
|---|---|---|
| Natural-key upsert | None for the same key | Requires an idempotent state transition |
| Dedup table | Until TTL cleanup | Store event IDs for at least the retry window |
| Version/sequence check | None if monotonic | Reject older versions |
| Redis `SETNX` | TTL-bound | Fast; not durable across Redis loss |

**Dedup TTL must exceed the maximum replay window.** If you keep event IDs for 7 days but replay 30 days of data, duplicates slip through.

---

## Event Sourcing and Saga

### Event sourcing

```text
Command → validate → append event(s) → project state
```

| Benefit | Cost |
|---|---|
| Full audit trail | Event schema evolution is hard |
| Replay to rebuild state | Storage grows without compaction/snapshots |
| Temporal queries | Read models are eventually consistent |
| Debuggable history | Deletion/GDPR requires crypto-shredding |

Use compacted topics for snapshots and a separate event topic for history. Do not rely on one topic for both.

### Saga (distributed transaction)

```text
Order created → Reserve inventory → Charge payment → Ship
                    │ fail              │ fail
                    ▼                   ▼
              Release inventory     Refund payment
```

| Orchestration | Choreography |
|---|---|
| Central coordinator | Events between services |
| Easier to reason about | Looser coupling |
| Single point of failure | Harder to trace |
| Explicit compensations | Emergent workflow |

Kafka is the transport, not the transaction manager. Every step needs an idempotency key and a compensating action.

---

## Schema Management

```properties
# Schema Registry compatibility modes
BACKWARD        # new schema can read old data (default)
FORWARD         # old schema can read new data
FULL            # both
NONE            # no checks
```

| Change | Backward compatible? | Notes |
|---|---|---|
| Add optional field with default | Yes | Most common |
| Remove optional field | Yes | Consumers must tolerate absence |
| Rename field | No | Use a new field + migration |
| Change type (int → string) | No | New field or versioned topic |
| Add required field | No | Breaks old data |

**Rules:**

1. Every topic has a schema (Avro, Protobuf, or JSON Schema) in a registry.
2. Producers and consumers pin schema IDs, not raw classes.
3. CI checks compatibility before deploy.
4. Tombstones and nulls are explicit in the schema.

---

## Security

```properties
# Broker: SASL/SSL listener
listeners=SASL_SSL://0.0.0.0:9093
security.inter.broker.protocol=SASL_SSL
sasl.enabled.mechanisms=SCRAM-SHA-512
ssl.keystore.location=/etc/kafka/server.keystore.jks
ssl.truststore.location=/etc/kafka/server.truststore.jks

# Client
security.protocol=SASL_SSL
sasl.mechanism=SCRAM-SHA-512
sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required \
  username="svc-orders" password="${KAFKA_PASSWORD}";
```

| Control | Purpose |
|---|---|
| TLS | Encryption in transit, broker authentication |
| SASL/SCRAM or OAuth | Client authentication |
| ACLs | Per-topic/group authorization |
| Quotas | Protect the cluster from one client |
| Audit logs | Who accessed what |
| Secret manager | No passwords in config files |

**Do not use `PLAINTEXT` across a network boundary.** Even inside a VPC, a compromised host can read all traffic.

---

## Testing

| Test | What it catches |
|---|---|
| Embedded Kafka / Testcontainers | Serialization, topic config, consumer loop |
| Contract test against schema registry | Incompatible schema changes |
| Failure injection (broker kill, network partition) | Retry, rebalance, DLQ behavior |
| Duplicate delivery test | Idempotency gaps |
| Replay test | Retention and offset reset assumptions |
| Load test at 2× peak | Partition count, consumer throughput, disk |
| Poison message test | DLQ routing and alerting |

```java
// Testcontainers sketch
@Container
static KafkaContainer kafka = new KafkaContainer(DockerImageName.parse("confluentinc/cp-kafka:7.6.0"));

@Test
void duplicateDeliveryIsIdempotent() {
    producer.send(new ProducerRecord<>("orders.events", "order-1", payload));
    producer.send(new ProducerRecord<>("orders.events", "order-1", payload));
    await().until(() -> orderRepository.findById("order-1").isPresent());
    assertThat(orderRepository.count()).isEqualTo(1);
}
```

---

## Anti-Patterns

| Anti-pattern | Why it fails | Better |
|---|---|---|
| Kafka as a database | No queries, no transactions across keys, retention deletes data | Use a DB; Kafka for the log |
| One topic per message type with no key | No ordering, random partitions | Key by entity |
| Blocking retries in the consumer | Partition stalls, rebalance storms | Retry topics + DLQ |
| `auto.commit=true` with async processing | Offsets commit before work completes | Manual commit after processing |
| Exactly-once claims across HTTP/DB | Kafka cannot make external systems atomic | Idempotency keys + outbox |
| Unbounded `max.poll.records` | Processing exceeds poll interval | Bound batch size |
| 1,000 partitions per topic "for scale" | Rebalance and metadata cost | Size from throughput |
| No schema registry | Silent breaking changes | Registry + compatibility CI |
| DLQ with no owner | Failures disappear | Alert, dashboard, replay runbook |
| Reusing `transactional.id` across instances | Fencing storms | One stable ID per instance |

---

## Related

- [Topics and CLI](01-cli-topics.md)
- [Produce and consume](02-produce-consume.md)
- [Operations and tuning](03-operations-tuning.md)
- [Kafka deep dive](../../../technologies/kafka/README.md)
- [Notification platform HLD](../../../HLD/designs/notification-platform.md)
