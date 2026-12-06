# DynamoDB — Tuning Guide

**Scope:** Key design, capacity planning, index strategy, request patterns, retries, monitoring, and the anti-patterns that cause most DynamoDB incidents. In DynamoDB, schema design *is* performance tuning.

---

## 1. Key Design

### Partition key

Choose a key with:

- **High cardinality** — millions of distinct values, not `status` or `country`.
- **Even access distribution** — no single value receives a disproportionate share of traffic.
- **Presence in every hot query** — the key must be known before the request.

| Bad key | Why | Better |
|---|---|---|
| `status` | Few values, one hot partition | `order_id` or `customer_id#status` |
| `created_at` (timestamp) | Monotonic, all writes hit the latest partition | `bucket#timestamp` |
| `country` | Skewed by population | `user_id` |
| `tenant_id` (one huge tenant) | Celebrity tenant | `tenant_id#shard` |

### Sort key

Use the sort key for range queries and ordering:

```text
PK = user_id, SK = order_date#order_id
Query: PK = "user#42" AND SK BETWEEN "2026-01" AND "2026-12"
```

### Composite keys

Encode hierarchy into the sort key:

```text
PK = "tenant#42"
SK = "order#2026-12-06#order_123"
```

This keeps related items in one item collection and supports prefix queries.

### Write sharding for hot keys

If one logical key must absorb high write throughput, split it:

```text
PK = "counter#42#0" ... "counter#42#9"
Write: pick a random shard, UpdateItem ADD 1
Read:  Query all 10 shards and sum
```

Trade-off: reads fan out and consume more capacity. Use it only for genuinely hot keys (counters, viral posts, global flags).

### Time-series buckets

Do not use a raw timestamp as the partition key. Bucket by hour/day:

```text
PK = "sensor#123#2026-12-06"
SK = "2026-12-06T14:03:22Z"
```

This bounds partition size and spreads writes across buckets.

---

## 2. Capacity Planning

### On-demand vs provisioned

| Signal | Choose |
|---|---|
| Traffic is spiky, unknown, or new | On-demand |
| Predictable baseline, high utilization (> 30–40%) | Provisioned + auto scaling |
| Stable long-term baseline | Reserved capacity |
| Unpredictable viral spikes | On-demand (absorbs bursts better) |

**Auto scaling:** target 70% utilization, with a minimum and maximum. Scale-out is not instantaneous; a sudden 10× spike can throttle before capacity catches up. Pre-warm for known events (product launches, migrations) by temporarily raising the minimum.

**Burst capacity:** DynamoDB retains unused capacity for short bursts. It helps with micro-spikes, not sustained growth.

### Per-partition ceiling

A single partition supports roughly **3,000 RCU / 1,000 WCU**. Adaptive capacity can shift unused capacity toward a hot partition, but a single key cannot exceed the partition ceiling. If one key needs more, shard it.

### Capacity math

```
Table: 10M items, 2 KB average, 70% reads / 30% writes
Reads: 5,000/s eventually consistent
  RCU per read = ceil(2/4) × 0.5 = 0.5
  Required RCU = 2,500

Writes: 2,000/s
  WCU per write = ceil(2/1) = 2
  Required WCU = 4,000
```

Add 30–50% headroom for spikes and retries. Monitor `ConsumedReadCapacityUnits` and `ConsumedWriteCapacityUnits` against provisioned capacity.

---

## 3. Index Strategy

### GSI rules

- **Project only needed attributes** (`KEYS_ONLY` or `INCLUDE`), not `ALL`.
- **One GSI per real query pattern**, not per column.
- **Watch write amplification:** every GSI adds a write per base-table write that touches indexed attributes.
- **Design the GSI key for distribution** — a low-cardinality GSI key creates a hot index partition.
- **Monitor GSI backpressure:** if the GSI throttles, base-table writes can throttle.

### LSI rules

- Use only when you need a second sort order on the same partition key and strong consistency.
- Remember the **10 GB item-collection limit**.
- LSIs must be created with the table; plan ahead or use a GSI.

### Sparse indexes

A GSI only contains items that have the index key attribute. Use this to index a small subset:

```text
GSI key = "status#priority", only present on open tickets
```

This keeps the index small and avoids indexing the long tail.

---

## 4. Request Patterns

### Query, not Scan

```text
Good: Query(PK = "user#42", SK BETWEEN ...)
Bad:  Scan(FilterExpression = "user_id = :id")
```

A scan reads every item and consumes capacity proportional to table size. If you need a filter on a non-key attribute, add a GSI.

### Pagination

- Query/Scan return at most **1 MB** per page.
- Use `LastEvaluatedKey` and `ExclusiveStartKey`.
- Do not use `Offset`; it does not exist.
- For large exports, use parallel scan with bounded segments, or export to S3.

### Projection and filters

- `ProjectionExpression` reduces response size, but capacity is based on the item read for the base table.
- `FilterExpression` is applied after the read; filtered items still consume RCU. It reduces response size, not cost.
- Use `Limit` to bound items evaluated per page; it does not guarantee the number returned after filtering.

### Batch operations

| Operation | Limit | Notes |
|---|---|---|
| `BatchGetItem` | 100 items / 16 MB | Handle `UnprocessedKeys` |
| `BatchWriteItem` | 25 items / 16 MB | No conditions; duplicates possible |
| `TransactWriteItems` | 100 items / 4 MB | 2× cost, all-or-nothing |

Batch writes are not atomic and do not support conditions. For idempotency or invariants, use conditional writes or transactions.

---

## 5. Retries, Idempotency, and Backoff

**Throttling is normal at scale.** Handle it explicitly:

```text
retry with exponential backoff + full jitter
cap attempts (5–8)
retry only UnprocessedItems for batch operations
use SDK adaptive retry mode
```

**Idempotency:**

- Use a client-generated idempotency key as the partition key of a dedup table with `attribute_not_exists`.
- For transactions, pass `ClientRequestToken`; retries within 10 minutes are idempotent.
- Never retry a non-idempotent `PutItem`/`UpdateItem` without a condition or key.

**Circuit breaker:** if throttling persists, degrade (serve from cache) or shed load. Retrying harder makes it worse.

---

## 6. Item Size and Storage

| Technique | Effect |
|---|---|
| Short attribute names | Attribute names count toward 400 KB; shorter names reduce size and cost |
| Compress large attributes | Gzip before storing; decompress in the app |
| Store blobs in S3 | Keep items < 10 KB; store a pointer |
| Avoid deep nesting | Large maps are read/written as a whole |
| Use TTL | Remove expired items automatically; no WCU |

**Item size affects cost directly:** a 100 KB item costs 25 RCU per strong read (ceil(100/4)) and 100 WCU per write. Keeping items small is the simplest cost optimization.

---

## 7. DAX and Caching

| Cache | Latency | Consistency | Use |
|---|---|---|---|
| **DAX** | Microseconds | Eventually consistent | Read-heavy, hot-key DynamoDB workloads |
| **Redis/Memcached** | Sub-ms | Application-managed | General cache, rate limits, sessions |
| **Client-side cache** | Nanoseconds | Application-managed | Static config, feature flags |

DAX is write-through and item-aware; it does not accelerate scans well and does not support strongly consistent reads. Use it when the same items are read repeatedly and the application can tolerate eventual consistency.

---

## 8. Monitoring: The Metrics That Matter

| Metric | Healthy | Alert |
|---|---|---|
| `ConsumedReadCapacityUnits` | < 70% of provisioned | > 80% sustained |
| `ConsumedWriteCapacityUnits` | < 70% | > 80% sustained |
| `ThrottledRequests` | 0 | > 0 sustained |
| `ProvisionedThroughputExceededException` | 0 | Any sustained |
| `SuccessfulRequestLatency` p99 | 1–5 ms | > 10 ms |
| `SystemErrors` | 0 | > 0 |
| `UserErrors` | Low | Spike (bad requests) |
| `ReturnedItemCount` / `ScannedCount` | Ratio near 1 for queries | Scan ratio high |
| `OnlineIndexConsumedWriteCapacity` | < 70% of GSI | > 80% |
| `ReplicationLatency` (global tables) | < 1 s | > 5 s |
| `PendingReplicationCount` | Near 0 | Growing |
| `Age of oldest unprocessed stream record` | Seconds | Minutes (consumer lag) |

**Contributor Insights** identifies the top partition keys and items driving throttling. Enable it for hot-key investigations; it is the fastest way to find the celebrity key.

**CloudTrail** records control-plane changes (table, capacity, index). Use it for audit and change correlation.

---

## 9. Anti-Patterns

| Anti-pattern | Why it hurts | Fix |
|---|---|---|
| `Scan` for user-facing queries | Cost grows with table size; slow | Query by key; add a GSI |
| Low-cardinality partition key | Hot partition, throttling | High-cardinality key or shard suffix |
| Monotonic timestamp partition key | All writes hit the latest partition | Bucket by time |
| Unbounded item collections | 10 GB partition limit, hot partition | Bucket the sort key |
| `FilterExpression` to reduce cost | Filters run after reads; capacity already consumed | Model the filter into the key/GSI |
| Too many GSIs | Write amplification, cost, backpressure | One per real query; project narrowly |
| `ALL` projection on every GSI | Storage and write cost | `KEYS_ONLY`/`INCLUDE` |
| 400 KB items | 100 WCU per write; slow | Store blobs in S3 |
| Retrying without backoff | Throttling storm | Exponential backoff + jitter |
| Non-idempotent retries | Duplicate writes | Conditional writes/idempotency key |
| Assuming GSIs are strongly consistent | Missing just-written data | Read base table by key |
| Using global tables for counters | LWW loses increments | Single-region counter or CRDT |
| Ignoring stream consumer lag | 24-hour retention loss | Monitor iterator age; alarm |
| On-demand for steady high load | Higher cost | Provisioned + auto scaling |

---

## 10. Worked Design Example

**Requirement:** chat message metadata — 1M messages/day, read last 50 per conversation, 12-month retention.

```text
PK = conversation_id
SK = message_id (ULID, time-ordered)
Attributes: sender_id, created_at, type, text_ref (S3 pointer)

Query: PK = conv_id, ScanIndexForward=false, Limit=50
```

**Sizing:**

```
1M messages/day × 500 B = 500 MB/day
12 months ≈ 180 GB
Average write rate: 11.6/s; peak 100/s
Average read rate: 50 messages × 10K active conversations/day
  ≈ 5,000 reads/s peak

WCU: 500 B → 1 WCU per write; 100/s peak → 100 WCU
RCU: 500 B → 1 RCU (strong) or 0.5 (eventual); 5,000/s → 2,500 RCU eventual
```

**Design choices:**

- ULID sort key keeps messages ordered and distributes writes by conversation.
- Large message bodies go to S3; the item stays under 1 KB.
- TTL on `expires_at` for retention; archive to S3 before deletion.
- One GSI on `sender_id#created_at` for "messages by user" if that query exists.
- Streams feed search indexing and notifications.

**What not to do:** `PK = created_at` (hot partition), `Scan` for conversation history, or store attachments in the item.

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you design a key for distribution and query?** High cardinality, sort key for ranges, shard suffixes for hot keys.
2. **Can you do the capacity math?** 4 KB read / 1 KB write rounding, eventual vs strong vs transactional.
3. **Do you know index costs?** GSI eventual + write amplification; LSI strong + 10 GB collection limit.
4. **Can you diagnose throttling?** Hot partition, GSI backpressure, on-demand scaling lag, retry storm.
5. **Do you know when not to use it?** Ad-hoc queries, scans, > 100-item transactions, analytics.

**30-second answer:**

> "I design the partition key for even distribution and the sort key for the query, then add a GSI only for a real alternate access path. I size RCU/WCU with 4 KB and 1 KB rounding, keep items small, and avoid scans. Hot partitions are the main risk, so I shard celebrity keys and monitor Contributor Insights. Retries use exponential backoff and idempotency keys. On-demand for spiky traffic, provisioned for steady high utilization."
