# PostgreSQL — Overview & Decision Guide

**Type**: Relational OLTP database  
**CAP Position**: CP (single primary; synchronous replicas can enforce durability)  
**Consistency Model**: ACID; MVCC snapshot isolation by default; serializable available  
**Data Model**: Relational tables, JSONB, arrays, ranges, geospatial (PostGIS), vectors (pgvector)  
**Durability**: WAL + synchronous commit; configurable per transaction  
**Origin**: UC Berkeley POSTGRES (1986), Stonebraker; open source since 1996

---

## What Is PostgreSQL?

PostgreSQL is a general-purpose relational database built around **MVCC, WAL, and extensibility**. It aims to be correct first: transactions are ACID, constraints are enforced, and the optimizer handles complex queries. It is not the fastest database for a single-key lookup, and it is not a horizontally sharded system out of the box — but it is the default choice when the data has relationships, the queries are non-trivial, and correctness matters.

The design pillars:

- **MVCC:** readers do not block writers; writers do not block readers. Each transaction sees a snapshot.
- **WAL:** every change is written to a write-ahead log before the data page; crash recovery replays the log.
- **Extensibility:** types, operators, index methods, foreign data wrappers, and extensions (PostGIS, pgvector, TimescaleDB, Citus) live inside the database.
- **SQL completeness:** window functions, CTEs, lateral joins, JSON path, MERGE, stored procedures in multiple languages.

The trade-off is operational: vacuum, bloat, connection management, and vertical scaling are real costs. A principal engineer should know when those costs are worth paying.

---

## Quick-Reference Card

| Property | Value |
|---|---|
| Process model | One backend process per connection; postmaster supervises |
| Concurrency | MVCC (xmin/xmax), snapshot isolation; SSI for serializable |
| Storage | 8 KB pages, heap + indexes, TOAST for large values |
| WAL | 16 MB segments; crash recovery; logical decoding |
| Replication | Streaming (physical), logical, synchronous or async |
| Indexes | B-tree, hash, GIN, GiST, SP-GiST, BRIN, bloom |
| Partitioning | Declarative range/list/hash; pruning |
| Parallelism | Parallel seq scan, hash join, index scan, vacuum |
| Extensions | PostGIS, pgvector, TimescaleDB, Citus, pg_stat_statements |
| Typical latency | 0.5–5 ms point read; 1–20 ms complex query |
| Throughput | 10K–50K simple reads/s; 5K–20K writes/s per primary |
| Connection limit | Hundreds per instance; use PgBouncer beyond that |
| Failover | Patroni/repmgr + etcd/Consul; 10–60 s typical |

---

## Decision Drivers: When to Choose PostgreSQL

**Choose PostgreSQL when most of the following are true:**

1. **The data is relational.** Foreign keys, joins, constraints, and transactions are part of the domain, not an afterthought.
2. **Correctness is non-negotiable.** Money, inventory, entitlements, identity — you need ACID and a clear isolation level.
3. **Queries are not known in advance.** Analysts, internal tools, and product features need ad-hoc SQL, aggregations, and joins.
4. **The dataset fits a primary + read replicas** (roughly < 10–20 TB hot data), or can be partitioned/sharded with Citus or application-level sharding.
5. **You need extensions.** Geospatial (PostGIS), vector search (pgvector under ~10M vectors), time series (TimescaleDB), or JSONB document access.
6. **Operational maturity exists.** You can run backups, PITR, vacuum monitoring, connection pooling, and failover.

**The single most important question:** *Do you need multi-row transactions and joins?* If yes, PostgreSQL is the default. If no, a key-value or document store may be simpler and cheaper at scale.

---

## Use Cases

| Use Case | Why PostgreSQL Fits | Example |
|---|---|---|
| **OLTP / system of record** | ACID, constraints, mature tooling | Accounts, orders, payments, inventory |
| **SaaS multi-tenant** | Row-level security, schemas, JSONB | B2B apps with tenant isolation |
| **Analytics / reporting** | Rich SQL, window functions, parallel query | Operational dashboards, finance |
| **Geospatial** | PostGIS is the industry standard | Store locators, routing, geo-fencing |
| **Vector search** | pgvector + SQL filters | RAG under ~10M vectors |
| **JSON documents** | JSONB with GIN indexes | Semi-structured product metadata |
| **Time series** | Partitioning + TimescaleDB | Metrics, IoT (moderate volume) |
| **Queues (small)** | `SKIP LOCKED`, `LISTEN/NOTIFY` | Background jobs at low volume |
| **Event sourcing** | Append-only tables + logical replication | Audit logs, outbox pattern |

---

## Anti-Patterns: When NOT to Use PostgreSQL

| Situation | Better Alternative |
|---|---|
| **> 50K writes/s sustained** on one primary | Cassandra, DynamoDB, Kafka + consumers |
| **Petabyte-scale analytics** | ClickHouse, BigQuery, Snowflake |
| **Global active-active writes** | Spanner, CockroachDB, DynamoDB global tables |
| **Sub-millisecond cache reads** | Redis, Memcached |
| **Massive fan-out event log** | Kafka |
| **Full-text search at scale** | Elasticsearch/OpenSearch (or Postgres FTS for moderate scale) |
| **> 100M vectors with low latency** | Milvus, Qdrant, Vespa |
| **Unbounded connection growth** | PgBouncer, or a serverless database |

**The classic mistake:** running PostgreSQL with 5,000 direct connections, autovacuum disabled, and no connection pool, then blaming the database for latency. Most "Postgres doesn't scale" stories are operational failures.

---

## Key Numbers (Production Scale)

| Metric | Typical | Large Production |
|---|---|---|
| Dataset per primary | 100 GB–2 TB | 10–20 TB (partitioned) |
| Read QPS per primary | 10K–30K | 50K+ with replicas |
| Write TPS per primary | 5K–15K | 30K+ with tuning/batching |
| Point-read p99 | 1–3 ms | 0.5–1 ms (cached) |
| Complex query p99 | 10–100 ms | 1–5 s (analytics) |
| Replication lag | < 100 ms | 1–5 s cross-region |
| Failover time | 10–30 s | 30–60 s with quorum |
| Vacuum overhead | 5–20% CPU | 30%+ on bloat-heavy tables |
| Connection cost | ~5–10 MB RAM each | Use pooling above ~300 |

---

## File Map

| File | What's Inside |
|---|---|
| [01-architecture.md](01-architecture.md) | Process model, storage layout, MVCC, WAL, indexes, replication, extensions |
| [02-read-write-path.md](02-read-write-path.md) | Query lifecycle, heap/index access, visibility, vacuum, commit, checkpoints, locks |
| [03-trade-offs-and-alternatives.md](03-trade-offs-and-alternatives.md) | CAP/PACELC, ACID vs scale, vs MySQL/DynamoDB/Cassandra/Spanner, sharding |
| [04-tuning-guide.md](04-tuning-guide.md) | Memory, WAL, autovacuum, planner, indexes, pooling, monitoring, anti-patterns |
| [05-production-and-research.md](05-production-and-research.md) | Research papers, companies, operational lessons, FAANG interview framing |

---

## FAANG Interview Callout (30-second version)

> "PostgreSQL is my default when the domain is relational and correctness matters. It gives me ACID, MVCC, joins, constraints, and extensions like PostGIS and pgvector. It is a CP system: a single primary with synchronous or asynchronous replicas, and failover is tens of seconds. It scales vertically and through read replicas; beyond that I partition or shard, and I use PgBouncer because each connection is a process. The operational risks are vacuum bloat, long-running transactions holding back the xmin horizon, connection storms, and replication lag — not the SQL engine."
