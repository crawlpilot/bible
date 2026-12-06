# Amazon DynamoDB — Overview & Decision Guide

**Type**: Managed NoSQL key-value / document database  
**CAP Position**: AP by default; strongly consistent reads available on the base table (CP-like per item)  
**Consistency Model**: Eventually consistent reads by default; strongly consistent reads; ACID transactions for up to 100 items  
**Data Model**: Tables → items (≤ 400 KB) → attributes; partition key + optional sort key  
**Scale Unit**: Partition; ~10 GB and ~3,000 RCU / 1,000 WCU per partition (adaptive)  
**Origin**: AWS, launched 2012; design lineage from Amazon Dynamo (2007)

---

## What Is DynamoDB?

DynamoDB is a fully managed, horizontally partitioned key-value store designed for predictable single-digit-millisecond latency at any scale. There are no servers to provision, no indexes to rebuild offline, and no replication to configure: you create a table, choose a capacity mode, and AWS handles partitioning, replication across three Availability Zones, and failover.

The design is intentionally narrow:

- **Access by key.** Every efficient query starts with a partition key. Scans exist but are expensive and scale poorly.
- **Predictable latency.** The system targets single-digit milliseconds at the 99th percentile, not microsecond cache latency.
- **Managed operations.** No vacuum, no connection pools, no failover scripts. The trade-off is less control and a pricing model that rewards good access-pattern design.
- **Item-level atomicity.** A single item write is atomic; multi-item transactions are available but cost 2× and are capped at 100 items.

DynamoDB is not a relational database and should not be treated as one. The schema is designed around queries, not entities.

---

## Quick-Reference Card

| Property | Value |
|---|---|
| Item size limit | 400 KB (including attribute names) |
| Primary key | Partition key, or partition + sort key |
| Query page limit | 1 MB per request |
| Partition limits | ~10 GB, ~3,000 RCU, ~1,000 WCU |
| Read consistency | Eventually consistent (default), strongly consistent (base table) |
| Transactions | Up to 100 items / 4 MB; 2× capacity cost |
| Indexes | GSI (eventually consistent, own capacity), LSI (strongly consistent, shared capacity) |
| Streams | Ordered per item, 24-hour retention |
| TTL | Background deletion within ~48 hours, no WCU |
| Cache | DAX (microsecond reads, write-through) |
| Global tables | Multi-region active-active, last-writer-wins |
| Capacity modes | On-demand or provisioned + auto scaling |
| Typical latency | 1–5 ms p99 (single-digit target) |
| Availability | 99.99% SLA (multi-AZ by default) |

---

## Decision Drivers: When to Choose DynamoDB

**Choose DynamoDB when most of the following are true:**

1. **The access pattern is known and key-based.** "Get user by ID", "list orders for a customer by date", "get session by token". If you need ad-hoc joins, it is the wrong tool.
2. **You need managed, elastic scale.** Spiky traffic, unpredictable growth, or a global user base without a DBA team.
3. **Single-digit-millisecond latency is sufficient.** DynamoDB is not a microsecond cache; use DAX or Redis in front if you need that.
4. **The data is regional or can tolerate last-writer-wins.** Global tables are active-active but do not provide conflict-free semantics.
5. **You can model around partitions.** Hot keys, scans, and cross-partition transactions are the failure modes; design them out.
6. **Operational simplicity is worth the cost premium.** No servers, no vacuum, no failover; pay per request or provisioned capacity.

**The single most important question:** *Can every hot query be served by a single partition key?* If yes, DynamoDB is excellent. If no, a relational database or a search engine will be cheaper and simpler.

---

## Use Cases

| Use Case | Why DynamoDB Fits | Example |
|---|---|---|
| **User profiles / sessions** | Key lookup, TTL, predictable latency | Profile store, auth sessions |
| **Shopping carts / orders** | Per-user partition, transactional item updates | E-commerce cart, order state |
| **Gaming state** | High write rate, per-player key, global tables | Player inventory, match state |
| **IoT device state** | Device ID key, time-series sort key, TTL | Sensor readings, device registry |
| **Ad tech / real-time bidding** | Low-latency key lookups at scale | Campaign metadata, frequency caps |
| **Idempotency / dedup** | Conditional writes, TTL | Payment idempotency keys |
| **Leaderboards (moderate)** | Sort key + query, or stream to Redis | Game scores, rankings |
| **Event sourcing (metadata)** | Streams + append-only items | Order events, audit metadata |

---

## Anti-Patterns: When NOT to Use DynamoDB

| Situation | Better Alternative |
|---|---|
| **Ad-hoc queries, joins, aggregations** | PostgreSQL, Aurora, Athena |
| **Large analytical scans** | ClickHouse, BigQuery, Redshift |
| **Sub-millisecond cache reads** | Redis, Memcached, DAX |
| **Multi-item ACID at high volume** | PostgreSQL/Aurora; DynamoDB transactions are 2× and capped |
| **Full-text search / fuzzy matching** | Elasticsearch/OpenSearch |
| **Petabyte-scale cheap storage** | S3 |
| **Complex reporting with flexible filters** | Data warehouse |
| **Unknown access patterns** | Relational database until the patterns are clear |
| **Large items (> 400 KB)** | S3 + pointer |
| **Cross-partition strong consistency** | Spanner/CockroachDB, or redesign the key |

**The classic mistake:** using `Scan` to implement a query because the table was not designed for it. A scan reads every item, consumes capacity proportional to table size, and gets slower as the table grows.

---

## Key Numbers (Production Scale)

| Metric | Typical | Large Production |
|---|---|---|
| Table size | 1 GB–1 TB | 100 TB+ (partitioned automatically) |
| Item size | < 10 KB | Up to 400 KB (avoid) |
| Read latency p99 | 2–5 ms | 1–3 ms (DAX: sub-ms) |
| Write latency p99 | 3–8 ms | 2–5 ms |
| Throughput per partition | ~3,000 RCU / 1,000 WCU | Adaptive capacity isolates hot partitions |
| On-demand peak | Tens of millions of requests/s | AWS-managed |
| Global table replication | < 1 s typical | Region-dependent |
| Stream retention | 24 hours | Consumer must keep up |
| Cost driver | Read/write request units + storage | Hot keys and scans dominate |

---

## File Map

| File | What's Inside |
|---|---|
| [01-architecture.md](01-architecture.md) | Partitioning, replication, capacity modes, indexes, streams, global tables, DAX |
| [02-read-write-path.md](02-read-write-path.md) | Request routing, RCU/WCU math, conditional writes, transactions, query/scan, throttling |
| [03-trade-offs-and-alternatives.md](03-trade-offs-and-alternatives.md) | CAP/PACELC, vs Cassandra/MongoDB/PostgreSQL/Bigtable, cost model, decision flowchart |
| [04-tuning-guide.md](04-tuning-guide.md) | Key design, hot partitions, GSI strategy, capacity, retries, monitoring, anti-patterns |
| [05-production-and-research.md](05-production-and-research.md) | DynamoDB paper, companies, operational lessons, FAANG interview framing |

---

## FAANG Interview Callout (30-second version)

> "DynamoDB is a managed, partitioned key-value store. I design the table around the query: partition key for distribution, sort key for range access, GSIs for alternate access paths. Reads are eventually consistent by default; strongly consistent reads are available on the base table but not GSIs. Capacity is provisioned or on-demand, and every partition has a throughput and 10 GB limit, so hot keys are the main failure mode. Transactions are available but cost 2× and cap at 100 items. I use it when the access pattern is known, the scale is elastic, and single-digit-millisecond latency is enough — not for ad-hoc queries or analytics."
