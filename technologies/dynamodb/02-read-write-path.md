# DynamoDB — Read/Write Path and Internals

**Scope:** The lifecycle of a request, capacity-unit math, conditional writes, transactions, index updates, stream propagation, and throttling behavior.

---

## 1. Request Lifecycle

```text
SDK → HTTPS endpoint → request router
                         │
                         ├─ SigV4 authentication + IAM authorization
                         ├─ request validation (size, key schema, expressions)
                         ├─ partition metadata lookup (key hash → partition)
                         ├─ admission control / token bucket (capacity)
                         └─ route to partition leader or replica
                                      │
                                      ├─ read: leader (strong) or replica (eventual)
                                      └─ write: leader → quorum → acknowledge
```

**What the router does not do:** parse SQL, join across partitions, or coordinate a scan. A `Query` with a single partition key is routed to one partition; a `Scan` fan-outs across all partitions and merges pages.

**Retries:** the SDK retries throttling and transient errors with exponential backoff and jitter. Adaptive retry mode adjusts the rate based on observed throttling. Application-level retries must be idempotent.

---

## 2. Read Path

### GetItem

```text
GetItem(table, Key={pk, sk}, ConsistentRead=false)
  → hash(pk) → partition → replica
  → read item (up to 400 KB)
  → return or ItemNotFound
```

- The fastest read: one partition, one item.
- Eventually consistent by default; `ConsistentRead=true` routes to the leader.
- RCU cost is based on item size rounded up to 4 KB.

### Query

```text
Query(
  TableName,
  KeyConditionExpression = "pk = :pk AND sk BETWEEN :a AND :b",
  FilterExpression = "status = :active",
  Limit = 100
)
```

- Requires the full partition key and an optional sort-key condition.
- Returns items in sort-key order.
- **1 MB page limit**; use `LastEvaluatedKey` to paginate.
- `FilterExpression` is applied **after** the read: filtered items still consume RCU. It reduces response size, not cost.
- `ProjectionExpression` reduces network payload, but capacity is based on the item size read (not the projected size) for the base table.

### Scan

- Reads every item in the table, in partition order.
- Consumes capacity proportional to table size.
- `ParallelScan` with `Segment`/`TotalSegments` speeds it up but increases consumed capacity.
- Acceptable for exports, backfills, and analytics on small tables; not for user-facing queries.

### BatchGetItem

- Up to **100 items** or **16 MB** per request.
- Items can span partitions; the service fans out and merges.
- Each item is charged individually; unprocessed keys are returned for retry.

### RCU math

```
Item size: 10 KB, strongly consistent read:
  ceil(10 / 4) = 3 RCU per read
  100 reads/s → 300 RCU

Eventually consistent:
  3 / 2 = 1.5 RCU per read
  100 reads/s → 150 RCU

Transactional read:
  3 × 2 = 6 RCU per read
```

---

## 3. Write Path

### PutItem

- Replaces the entire item (all attributes not specified are removed).
- Conditional expressions can make it create-only or compare-and-swap.
- WCU cost is based on item size rounded up to 1 KB.

### UpdateItem

- Modifies specific attributes: `SET`, `REMOVE`, `ADD`, `DELETE`.
- Atomic counters: `SET count = count + :inc`.
- Conditional updates: `SET version = :new WHERE version = :old`.
- Creates the item if it does not exist (unless `attribute_not_exists` is used).

### DeleteItem

- Deletes by full primary key.
- Conditional delete is supported.
- Idempotent: deleting a missing item succeeds.

### WCU math

```
Item size: 3.5 KB, write:
  ceil(3.5 / 1) = 4 WCU per write
  1,000 writes/s → 4,000 WCU

Transactional write:
  4 × 2 = 8 WCU per write
```

### Conditional writes

The core primitive for correctness without transactions:

```text
PutItem(
  Item={pk: "user#42", version: 7, ...},
  ConditionExpression="attribute_not_exists(pk) OR version = :expected"
)
```

- `attribute_not_exists(pk)` = create-only (idempotency).
- `version = :expected` = optimistic locking (lost-update prevention).
- A failed condition returns `ConditionalCheckFailedException` and consumes WCU (the write was attempted).

**Idempotency pattern:** use a client-generated idempotency key as the partition key of a separate table, with `attribute_not_exists`. The first request writes the key and proceeds; retries see the existing key and return the stored result.

---

## 4. Transactions

```text
TransactWriteItems({
  TransactItems: [
    { Put: { TableName: "orders", Item: {...}, ConditionExpression: "..." } },
    { Update: { TableName: "inventory", Key: {...}, UpdateExpression: "..." } },
    { ConditionCheck: { TableName: "accounts", Key: {...}, ConditionExpression: "..." } }
  ],
  ClientRequestToken: "idempotency-key"
})
```

| Property | Value |
|---|---|
| Items per transaction | 100 |
| Payload | 4 MB |
| Isolation | Serializable |
| Cost | 2× RCU/WCU |
| Idempotency | `ClientRequestToken` (10-minute window) |
| Cross-region | Not supported (single region; global tables replicate after) |

**Failure semantics:** all items succeed or all fail. A condition failure returns `TransactionCanceledException` with per-item reasons. Retries with the same client token are idempotent.

**When not to use transactions:** high-volume multi-item writes. The 2× cost and 100-item cap make them suitable for order placement, inventory reservation, and account transfers — not for bulk ingestion.

---

## 5. Index Update Path

### GSI

```text
Base table write (leader)
  → commit to base partition
  → enqueue GSI update
  → apply to GSI partition (asynchronous)
  → GSI is eventually consistent
```

- The base write can succeed before the GSI reflects it.
- If the GSI cannot keep up, the base table can be throttled (GSI backpressure).
- Each GSI has its own capacity; a hot GSI key throttles independently.
- A GSI write is charged to the GSI's WCU, in addition to the base table WCU.

### LSI

- Updated synchronously with the base item in the same partition.
- Strongly consistent reads are possible.
- Shares the base table's capacity.
- Limited to 10 GB per item collection.

**Design consequence:** every GSI doubles (or more) the write cost and adds a consistency window. Add indexes for real query patterns, not "just in case."

---

## 6. Streams

```text
Write commits → stream record appended to the partition's stream shard
  → consumer (Lambda / KCL) reads in order
  → at-least-once delivery
```

- Stream records are ordered per item, not globally.
- A Lambda trigger batches records; failures retry the batch, and a poison pill can block the shard.
- Consumers must be idempotent and checkpoint their position (KCL does this; Lambda manages it).
- Stream retention is 24 hours; a consumer that falls behind loses data.

**Use cases:** CDC to a warehouse, search index updates, cache invalidation, audit logs, and downstream workflows. Do not use Streams as a durable event bus for long-running consumers; export to Kafka/Kinesis if you need replay beyond 24 hours.

---

## 7. Throttling and Retries

| Throttle type | Cause | Signal |
|---|---|---|
| **Partition-level** | Hot key or partition exceeds 3,000 RCU / 1,000 WCU | `ProvisionedThroughputExceededException` |
| **Table-level** | Provisioned capacity exhausted | Same exception, table metrics |
| **GSI-level** | GSI capacity exhausted; backpressure to base | Base write throttling |
| **On-demand burst** | Sudden spike exceeds instantaneous capacity | Throttling until scaling catches up |
| **Account-level** | Service quota for the account/region | Request rate limits |

**Retry strategy:**

```text
attempt = 0
loop:
  try request
  on throttling:
    sleep = min(cap, base × 2^attempt) + random_jitter
    attempt++
    retry
```

- Use the SDK's adaptive retry mode for most workloads.
- Cap retries (e.g., 5–8) and fail fast to protect the caller.
- For batch operations, retry only `UnprocessedKeys`/`UnprocessedItems`.
- Never retry a non-idempotent write without an idempotency key.

**Circuit breaker:** if throttling persists, shed load or degrade (serve from cache) rather than retrying into a wall.

---

## 8. End-to-End Latency Budget

| Stage | Typical (same region) |
|---|---:|
| Network RTT | 0.5–1 ms |
| Auth + routing | 0.2–0.5 ms |
| Partition read (leader) | 0.5–1 ms |
| Quorum write | 1–3 ms |
| GSI propagation | 10 ms–seconds (async) |
| **GetItem p99** | **2–5 ms** |
| **Query p99 (1 MB page)** | **5–15 ms** |
| **TransactWrite p99** | **10–30 ms** |

Global tables add cross-region replication latency (typically < 1 s) but do not block the local write.

---

## 9. FAANG Interview Callout

**Likely questions and answer shapes:**

1. **"How do you model a one-to-many relationship?"** Partition key = parent ID, sort key = child ID or timestamp. Query the collection in one request; paginate with `LastEvaluatedKey`.
2. **"How do you handle a hot key?"** Add a shard suffix to the partition key, write to N shards, and fan-in on read; or cache in DAX/Redis; or use a queue to smooth writes.
3. **"How do you implement optimistic locking?"** A `version` attribute and `ConditionExpression="version = :expected"`; retry on `ConditionalCheckFailedException`.
4. **"Why is my scan expensive?"** It reads every item; capacity is proportional to table size. Use a GSI or redesign the key.
5. **"How do you do a transaction across services?"** DynamoDB transactions are single-region and 100 items. For cross-service workflows, use the saga/outbox pattern with idempotent steps and compensating actions.
6. **"What does eventual consistency mean for a GSI?"** A query can miss a just-written item for a short window; if the product requires read-your-writes, read the base table by key or use an LSI/strong read.
