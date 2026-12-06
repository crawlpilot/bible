# PostgreSQL — Trade-Offs and Alternatives

**Scope:** PostgreSQL's consistency and scaling position, how far it scales before sharding, and how it compares with MySQL, DynamoDB, Cassandra, Spanner/CockroachDB, MongoDB, and ClickHouse.

---

## 1. CAP and PACELC Position

PostgreSQL is a **CP** system in the CAP sense: a single primary accepts writes, and a partition that isolates the primary from its replicas does not create a second writer. The primary remains available to clients that can reach it; if clients cannot reach it, the system is unavailable for writes until failover.

### PACELC

| Condition | Choice |
|---|---|
| Partition (P) | Consistency (C) — no split-brain writer; failover requires quorum/fencing |
| Else (E) | Latency (L) vs consistency — asynchronous replicas trade freshness for read scale; synchronous replicas trade commit latency for zero loss |

**Synchronous replication:**

```sql
-- primary
synchronous_standby_names = 'ANY 1 (replica_a, replica_b)'
synchronous_commit = on
```

A commit waits for at least one standby to acknowledge WAL. This gives zero-loss failover (RPO=0) at the cost of one network RTT and reduced availability if no standby is reachable. `ANY 1` tolerates one standby failure; `FIRST 1` is stricter about ordering.

**Asynchronous replication:** commit latency is local, but a failover can lose the last few transactions (RPO > 0). Most systems choose async for latency and accept a small loss window; financial systems choose sync.

**Split-brain:** if the old primary is partitioned but still reachable by clients, it can accept writes while a new primary is promoted. Fencing is mandatory:

- STONITH (power off the old primary).
- Network isolation / security-group change.
- Consensus-backed leader lease (Patroni + etcd/Consul).
- A witness that requires a majority to promote.

A failover script that only checks "is the primary down?" is not sufficient.

---

## 2. ACID vs Scale: The Central Trade-Off

PostgreSQL gives strong guarantees on one node. Scaling beyond that node weakens one guarantee at each step:

| Step | What you gain | What you give up |
|---|---|---|
| **Vertical scaling** | More CPU/RAM/IO; same semantics | Cost; hardware ceiling |
| **Read replicas** | Read throughput; HA | Replica lag; read-your-writes routing |
| **Partitioning** | Manageability; pruning; cheap archival | No global indexes; partition-key constraints |
| **Sharding (Citus/app)** | Horizontal write scale | Cross-shard transactions; operational complexity |
| **Multi-region active-active** | Local writes everywhere | Global consistency; conflict resolution |

**The rule:** exhaust vertical scaling, read replicas, and partitioning before sharding. A single well-tuned primary with 128 cores, 1 TB RAM, and NVMe can handle a surprising amount of traffic. Sharding is a one-way door; do it when the data or write rate genuinely requires it.

**Read-your-writes with replicas:** a client that writes to the primary and immediately reads from a replica may see stale data. Options:

- Route reads to the primary for a short window after a write (sticky session).
- Use a monotonic read token (LSN) and wait for the replica to catch up.
- Accept staleness for non-critical reads (feeds, analytics).
- Use synchronous replicas for critical reads.

---

## 3. Comparison: PostgreSQL vs MySQL

| Dimension | PostgreSQL | MySQL (InnoDB) |
|---|---|---|
| SQL completeness | Richer: CTEs, window functions, lateral joins, MERGE | Good, historically simpler |
| MVCC | New tuple per update; vacuum | Undo log; purge thread |
| Storage layout | Heap + separate indexes | Clustered primary key; secondary indexes store PK |
| Replication | Physical + logical; synchronous options | Binlog; async by default; Group Replication |
| Extensions | PostGIS, pgvector, Citus, TimescaleDB | Smaller extension ecosystem |
| JSON | JSONB with GIN indexes | JSON with generated columns |
| Concurrency | Process-per-connection | Thread-per-connection |
| Operational maturity | Strong; vacuum is the tax | Strong; simpler replication in some setups |
| Best for | Complex queries, extensions, correctness | Read-heavy simple queries, wide MySQL ecosystem |

**Recommendation:** PostgreSQL for complex schemas, analytics-friendly SQL, geospatial/vector extensions, and strong consistency. MySQL when the team already runs it well, the workload is simple key/index lookups, or the ecosystem (Vitess, PlanetScale) matters.

---

## 4. Comparison: PostgreSQL vs DynamoDB

| Dimension | PostgreSQL | DynamoDB |
|---|---|---|
| Model | Relational, SQL | Managed key-value/document |
| Consistency | ACID, serializable available | Strong or eventual per read; transactions limited |
| Scale | Vertical + replicas + sharding | Effectively unlimited, managed |
| Query flexibility | Arbitrary SQL, joins | Key, GSI, limited PartiQL |
| Latency | 1–10 ms | Single-digit ms |
| Ops | You run it (or managed) | Fully managed |
| Cost | Predictable hardware | Pay per request; can spike |
| Best for | Relationships, transactions, ad-hoc queries | Predictable key access at massive scale |

**Decision rule:** if the access pattern is known and key-based, and you need unlimited managed scale, DynamoDB. If you need joins, constraints, and evolving queries, PostgreSQL.

---

## 5. Comparison: PostgreSQL vs Cassandra

| Dimension | PostgreSQL | Cassandra |
|---|---|---|
| CAP | CP | AP |
| Model | Relational | Wide-column, partition-key access |
| Writes | Single primary | Multi-node, leaderless |
| Consistency | Strong | Tunable quorum |
| Query | SQL, joins, aggregations | CQL, no joins |
| Scale | Vertical + sharding | Horizontal, multi-DC |
| Best for | Correctness, relationships | High-write, multi-region, known access patterns |

**Decision rule:** PostgreSQL when the query is not fully known or transactions span rows. Cassandra when writes dominate, access is partition-key-based, and multi-region active-active is required.

---

## 6. Comparison: PostgreSQL vs Spanner / CockroachDB

| Dimension | PostgreSQL | Spanner | CockroachDB |
|---|---|---|---|
| Global consistency | Single-region primary | External consistency, global | Serializable, global |
| Latency | 1–10 ms local | 10–100 ms cross-region | 5–50 ms cross-region |
| Scale | Vertical + sharding | Horizontal, managed | Horizontal |
| SQL compatibility | Native | GoogleSQL / PostgreSQL interface | PostgreSQL wire protocol |
| Ops | You run it | Fully managed | Self-hosted or managed |
| Cost | Lowest at moderate scale | Highest | High |
| Best for | Regional, cost-sensitive | Global financial systems | Global, Postgres-compatible |

**Decision rule:** stay on PostgreSQL until you need global strong consistency or write scale beyond a sharded primary. Spanner/CockroachDB solve a harder problem at a higher latency and cost.

---

## 7. Comparison: PostgreSQL vs MongoDB

| Dimension | PostgreSQL | MongoDB |
|---|---|---|
| Model | Relational + JSONB | Document |
| Schema | Enforced (or JSONB) | Flexible |
| Transactions | Full ACID, multi-row | Multi-document since 4.0 |
| Joins | Native | `$lookup`, limited |
| Sharding | Citus/app-level | Native sharding |
| Best for | Relationships, constraints | Rapidly evolving document schemas |

**Decision rule:** JSONB gives PostgreSQL document-like flexibility without giving up SQL and transactions. Choose MongoDB when the document model is the domain and the team values schema flexibility over relational integrity.

---

## 8. Comparison: PostgreSQL vs ClickHouse

| Dimension | PostgreSQL | ClickHouse |
|---|---|---|
| Workload | OLTP + moderate analytics | OLAP |
| Storage | Row-oriented heap | Columnar, compressed |
| Writes | Single-row / transactional | Batch inserts, append-heavy |
| Queries | Point lookups, joins, transactions | Scans, aggregations over billions of rows |
| Latency | 1–10 ms OLTP | Sub-second OLAP |
| Best for | System of record | Analytics, logs, metrics |

**Decision rule:** do not run large analytical scans on the OLTP primary. Replicate to ClickHouse (or a warehouse) via CDC for analytics.

---

## 9. Scaling PostgreSQL: A Decision Ladder

```text
1. Is the primary CPU-bound?
   ├─ Yes → optimize queries/indexes first; then vertical scale.
   └─ No  → continue.

2. Is it read-bound?
   ├─ Yes → add read replicas; route reads; cache hot data in Redis.
   └─ No  → continue.

3. Is the table too large to manage?
   ├─ Yes → declarative partitioning; archive old partitions.
   └─ No  → continue.

4. Is write throughput the limit?
   ├─ Yes → batch writes, reduce indexes, use unlogged tables for staging,
   │        then consider sharding (Citus or app-level).
   └─ No  → continue.

5. Do you need global writes?
   ├─ Yes → Spanner/CockroachDB, or regional sharding with conflict-tolerant data.
   └─ No  → PostgreSQL is still the right answer.
```

**Sharding keys:** choose a high-cardinality, evenly distributed key that appears in every hot query (`tenant_id`, `user_id`). Avoid cross-shard transactions; use sagas/outbox or co-locate related data with the same shard key.

---

## 10. Decision Summary

| Requirement | PostgreSQL | Better alternative |
|---|---|---|
| Multi-row ACID transactions | ✅ Native | — |
| Complex joins and ad-hoc SQL | ✅ Native | — |
| Geospatial | ✅ PostGIS | Specialized GIS at extreme scale |
| Vector search < 10M | ✅ pgvector | Milvus/Qdrant above ~10M |
| > 50K writes/s sustained | ⚠️ Shard or batch | Cassandra/DynamoDB |
| Global active-active writes | ❌ | Spanner/CockroachDB/DynamoDB |
| Sub-ms cache reads | ❌ | Redis/Memcached |
| Petabyte analytics | ❌ | ClickHouse/BigQuery |
| Managed serverless scale | ⚠️ | DynamoDB/Aurora Serverless |

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you state the consistency model?** CP, single primary, synchronous vs async replication, failover loss window, fencing.
2. **Do you know the scaling ladder?** Vertical → replicas → partitioning → sharding; and why sharding is a last resort.
3. **Can you compare on the right axes?** MySQL on storage/replication, DynamoDB on managed scale, Cassandra on AP writes, Spanner on global consistency.
4. **Do you understand the cost of read replicas?** Lag, read-your-writes, routing complexity.
5. **Would you use PostgreSQL for everything?** No: say when it stops fitting (write throughput, global writes, sub-ms cache, petabyte analytics).

**30-second answer:**

> "PostgreSQL is CP with a single primary and MVCC. Synchronous replication gives zero-loss failover at the cost of commit latency; async is the common choice with a small RPO. I scale vertically first, then read replicas, then partitioning, and only shard when write throughput or data size truly demands it. I would not use it for 100K writes/s, global active-active, or petabyte analytics — Cassandra/DynamoDB, Spanner, and ClickHouse own those. The operational tax is vacuum and connection management, not SQL."
