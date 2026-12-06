# DynamoDB — Production, Research, and Interview Framing

**Scope:** The research behind DynamoDB, who runs it at scale, the operational failures that recur, and how to discuss it at principal level.

---

## 1. Research Lineage

DynamoDB's design lineage runs through **Amazon Dynamo** (2007), the paper that described the distributed key-value store behind Amazon's shopping cart. Dynamo introduced consistent hashing, vector clocks, sloppy quorum, and anti-entropy — ideas that influenced Cassandra, Riak, and Voldemort.

DynamoDB (2012) is **not** the Dynamo codebase. It is a managed service that borrowed the partitioning and availability goals but made different trade-offs: a leader per partition for strong consistency, a simpler key-value API, and a fully managed control plane.

**The definitive paper:**

> *"Amazon DynamoDB: A Scalable, Predictably Performant, and Fully Managed NoSQL Database Service"* — USENIX ATC 2022.  
> <https://www.usenix.org/conference/atc22/presentation/elhemali>

Key claims from the paper:

- Single-digit-millisecond latency at the 99th percentile, at any scale.
- Multi-AZ replication with a leader per partition.
- Adaptive capacity to isolate hot partitions.
- Global tables with last-writer-wins replication.
- Transactions with serializable isolation for up to 100 items.
- Continuous backup and point-in-time recovery.

**Reading list:**

- Dynamo paper (2007): <https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf>
- DynamoDB paper (2022): <https://www.usenix.org/conference/atc22/presentation/elhemali>
- AWS documentation: <https://docs.aws.amazon.com/dynamodb/>
- "The DynamoDB Book" (Alex DeBrie) — data modeling
- AWS re:Invent talks on adaptive capacity and global tables

---

## 2. Companies Using DynamoDB

| Company | Publicly described use | Why DynamoDB fit | Lesson |
|---|---|---|---|
| **Amazon** | Shopping carts, customer preferences, session state, product catalog, best sellers | Extreme scale, multi-AZ availability, predictable latency, no operational burden | The largest internal user validates the key-design discipline |
| **AWS customers (gaming, AdTech, IoT)** | Player state, campaign metadata, device registries | Spiky traffic, global users, managed scale | On-demand capacity is valuable when traffic is unpredictable |
| **Serverless applications** | API backends, idempotency stores, workflow state | Scales to zero, integrates with Lambda/IAM | Cold-start and connection behavior differ from relational DBs |

**What to take from this:** the successful deployments share one property — **the access pattern is known and key-based**. The failures share the opposite: teams treated DynamoDB as a general-purpose database and discovered scans, hot keys, and cost too late.

---

## 3. Operational Lessons

### 3.1 Hot partitions are the default failure mode

A celebrity user, a viral product, or a global config key concentrates traffic on one partition. The table may have thousands of unused RCUs while that partition throttles.

**Symptoms:** `ThrottledRequests`, `ProvisionedThroughputExceededException`, high latency for one key, Contributor Insights showing one partition key.

**Mitigation:** cache the hot item (DAX/Redis), add a shard suffix and fan out reads, or split the item. Adaptive capacity helps but does not remove the single-key ceiling.

### 3.2 Scans are a cost incident waiting to happen

A `Scan` reads every item. On a 1 TB table, a single scan can consume millions of RCUs and take hours. Teams often add a `FilterExpression` and assume it reduces cost; it does not — filters run after the read.

**Mitigation:** design a GSI for the query, export to S3 for analytics, and ban scans in user-facing code paths.

### 3.3 GSI backpressure

A GSI has its own capacity. If the index cannot keep up, the base table write can be throttled. This is surprising: the base table looks healthy, but writes fail because an index is saturated.

**Mitigation:** monitor GSI consumed capacity separately, project fewer attributes, add capacity to the GSI, and avoid hot GSI keys.

### 3.4 Global table conflicts

Global tables replicate asynchronously and resolve conflicts last-writer-wins. Concurrent increments to a counter in two regions lose updates. Concurrent cart updates can drop items.

**Mitigation:** use global tables for idempotent state and LWW-tolerant data. For counters, route writes to a home region or use a CRDT-like design. For inventory, use a single-region authoritative write or a transactional system.

### 3.5 Stream consumer lag and poison pills

Streams retain records for 24 hours. A Lambda consumer that fails on one record retries the batch, blocking the shard; a long outage can exceed retention and lose events.

**Mitigation:** monitor iterator age, configure `bisectBatchOnFunctionError` and a dead-letter queue, make consumers idempotent, and alarm on lag.

### 3.6 On-demand scaling lag

On-demand scales automatically, but not instantly. A migration or launch that jumps from 100 to 10,000 requests/s can throttle for a few minutes while capacity catches up.

**Mitigation:** pre-warm by gradually increasing traffic, temporarily raise provisioned minimums for known events, and use retries with jitter.

### 3.7 Retry storms

SDK retries with backoff are essential, but a misconfigured retry policy (too many attempts, no jitter, retrying non-idempotent writes) amplifies throttling and creates duplicates.

**Mitigation:** use adaptive retry mode, cap attempts, add idempotency keys, and implement a circuit breaker.

### 3.8 Cost surprises

DynamoDB cost is driven by request units, storage, and indexes. Common surprises:

- A scan or report that reads the whole table.
- A GSI with `ALL` projection doubling storage and writes.
- Large items with long attribute names.
- TTL not configured, so cold data accumulates.
- Global tables replicating data that does not need to be global.

**Mitigation:** cost budgets and alarms, item-size reviews, TTL, projection tuning, and regular access-pattern audits.

---

## 4. Failure Pattern Summary

| Failure | Detection | Immediate mitigation | Long-term fix |
|---|---|---|---|
| Hot partition | Contributor Insights, throttling | Cache, shard key | Key redesign, write sharding |
| Scan cost | `ScannedCount` vs `ReturnedItemCount` | Cancel/limit scan | GSI or export to S3 |
| GSI backpressure | GSI consumed capacity, base throttling | Add GSI capacity | Narrow projection, better GSI key |
| Global conflict | Replication metrics, data mismatch | Route to home region | Avoid LWW for invariants |
| Stream lag | Iterator age | Scale consumer, DLQ | Idempotent consumer, alarm |
| On-demand lag | Sudden throttling after spike | Retry with jitter | Pre-warm, provisioned baseline |
| Retry storm | Request rate spike, duplicates | Reduce retries, circuit breaker | Idempotency, adaptive mode |
| Cost spike | Budget alarm, Cost Explorer | Identify scan/GSI/TTL | Design review, budgets |
| Item too large | `ValidationException` | Move blob to S3 | Enforce item-size budget |
| Throttled transaction | `TransactionCanceledException` | Retry with backoff | Reduce conflict scope |

---

## 5. What Principal-Level Candidates Should Emphasize

1. **Schema follows query.** In DynamoDB, the access pattern is the schema. Start with the queries, then choose keys and indexes.
2. **Partition math is capacity planning.** 10 GB, 3,000 RCU / 1,000 WCU per partition; hot keys are the failure mode.
3. **Consistency is per request.** Strong reads on the base table, eventual GSIs, LWW global tables. State which the product needs.
4. **Cost is a design metric.** Scans, GSIs, item size, and capacity mode determine the bill. Model it before launch.
5. **Managed does not mean no operations.** Monitor throttling, GSI backpressure, stream lag, and cost. The operational surface is smaller, not zero.
6. **Know the exit cost.** DynamoDB's API and data model are AWS-specific; migrating away is a rewrite, not a dump/restore.

---

## 6. Interview Questions and Answer Shapes

**Q1: "Design a session store for 100M users. Why DynamoDB?"**
Key by `session_id`, TTL for expiry, on-demand capacity for spiky login traffic, strong read on the base table for auth checks, DAX/Redis for hot sessions. Size: 100M × 2 KB = 200 GB, well within partitioning. Explain why Redis alone is not durable enough and why a relational DB is overkill.

**Q2: "How do you handle a viral post that gets 1M reads/s?"**
The post metadata is a single hot item. Cache it at the edge/DAX/Redis; if writes are the problem, shard the counter and aggregate. Do not rely on DynamoDB adaptive capacity alone for a single key.

**Q3: "How do you implement a leaderboard?"**
Two options: (a) DynamoDB sort key with score + user ID, query top N per partition — limited by partition size and hot writes; (b) stream score updates to Redis sorted sets for rank queries. At high write rates, Redis is the better leaderboard; DynamoDB is the durable record.

**Q4: "How do you migrate from PostgreSQL to DynamoDB?"**
Model the top queries first, not the tables. Dual-write, backfill, shadow-read, compare results, then cut reads and writes. Use Streams or CDC to keep both in sync during the migration. The hard part is not data movement; it is redesigning access patterns and transactions.

**Q5: "What happens if a GSI is throttled?"**
The base table can throttle writes because the index cannot keep up. Monitor GSI capacity separately, add capacity or reduce projection, and fix hot GSI keys. This is a common production surprise.

**Q6: "When would you not use DynamoDB?"**
Ad-hoc queries, joins, analytics, > 100-item transactions, full-text search, multi-cloud/on-prem, and sub-millisecond cache reads. Also when the access pattern is unknown — model it in a relational DB first.

---

## 7. 60-Second Summary

> "DynamoDB is a managed, partitioned key-value store. I design the partition key for distribution and the sort key for the query, add GSIs only for real alternate paths, and keep items small. Each partition is about 10 GB and 3,000 RCU / 1,000 WCU, so hot keys are the main failure mode; adaptive capacity helps but does not remove the ceiling. Reads are eventual by default, strong on the base table, and GSIs are always eventual. Global tables are last-writer-wins, so not for counters. On-demand for spiky traffic, provisioned for steady high utilization. It is excellent for known key access at elastic scale, and the wrong tool for ad-hoc queries, analytics, and large transactions."

---

**Related:** [HLD: Chat system](../../HLD/designs/chat-system.md) for message metadata, [HLD: Notification platform](../../HLD/designs/notification-platform.md) for dedup keys, [HLD: Rate limiter](../../HLD/designs/rate-limiter.md) for atomic counters.
