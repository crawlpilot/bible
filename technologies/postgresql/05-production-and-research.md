# PostgreSQL — Production, Research, and Interview Framing

**Scope:** The research lineage behind PostgreSQL, who runs it at scale, the operational failures that recur, and how to discuss it at principal level.

---

## 1. Research Lineage

PostgreSQL descends from **POSTGRES** at UC Berkeley, led by **Michael Stonebraker** in the 1980s. It was designed as a successor to Ingres, with a focus on extensibility and advanced data types.

| Year | Contribution | Why it matters |
|---|---|---|
| 1986 | "The Design of POSTGRES" (Stonebraker & Rowe) | Relational model + extensible types, rules, and access methods |
| 1987 | "The Implementation of POSTGRES" | Storage, recovery, and query processing design |
| 1981 | Bernstein & Goodman, MVCC | The concurrency-control foundation PostgreSQL uses |
| 2012 | "Serializable Snapshot Isolation in PostgreSQL" (Ports & Grittner) | Makes true serializable isolation practical without read locks |
| 2017+ | Parallel query, declarative partitioning, logical replication, JIT | Closes the gap with commercial warehouses for mixed workloads |

**Interview point:** PostgreSQL is one of the few systems where the research lineage is directly visible in the architecture — MVCC, extensibility, and SSI all trace back to papers. That is a stronger answer than reciting feature names.

**Reading list:**

- "The Design of POSTGRES" — <https://dl.acm.org/doi/10.1145/16856.16859>
- "Serializable Snapshot Isolation in PostgreSQL" — <https://arxiv.org/abs/1208.4179>
- PostgreSQL documentation, especially "Concurrency Control" and "Write-Ahead Logging" — <https://www.postgresql.org/docs/current/>
- "PostgreSQL 14 Internals" (Egor Rogov) — free online book
- "The Art of PostgreSQL" (Dimitri Fontaine) — query-oriented

---

## 2. Companies Using PostgreSQL (and Why)

| Company | Publicly described use | Why PostgreSQL fit | Lesson |
|---|---|---|---|
| **Instagram** | Sharded PostgreSQL for user and social data | Strong consistency per shard; mature tooling; predictable latency | Sharding is application-level; cross-shard queries are the hard part |
| **Notion** | Sharded PostgreSQL for blocks and workspaces | Relational model + vertical partitioning; predictable growth | A single primary eventually becomes the bottleneck; plan shard keys early |
| **Figma** | PostgreSQL with vertical partitioning | Strong consistency; complex relational data; scale by splitting tables | Partition by access pattern, not by entity purity |
| **Reddit** | PostgreSQL for core data | Open source, extensions, operational control | Migrations at scale need dual-write and backfill discipline |
| **GitLab** | PostgreSQL as the primary database | Relational integrity; self-managed and SaaS | Backups are not backups until restore is tested |
| **Supabase** | PostgreSQL as the product | Extensions, RLS, realtime via logical replication | Extensibility is a differentiator |

**What to take from this:** every large deployment eventually confronts the same three limits — connection count, vacuum/bloat, and shard key choice. The SQL engine is rarely the problem.

---

## 3. Operational Lessons

### 3.1 Vacuum is a reliability feature, not housekeeping

Dead tuples accumulate with every update. If autovacuum cannot keep up (or is blocked by a long transaction), tables and indexes bloat, scans slow down, and eventually transaction ID wraparound forces a shutdown.

**Symptoms:** rising `n_dead_tup`, increasing table size without row growth, `age(datfrozenxid)` climbing, query plans switching to seq scans.

**Prevention:** per-table autovacuum scale factors, transaction timeouts, monitor xID age, avoid disabling autovacuum, and use `pg_repack` for bloat instead of `VACUUM FULL`.

### 3.2 Long transactions poison the xmin horizon

A reporting query or an idle-in-transaction session holds a snapshot. Vacuum cannot remove tuples newer than that snapshot, even if every other session has moved on. A single forgotten transaction can cause days of bloat.

**Prevention:** `idle_in_transaction_session_timeout`, `statement_timeout` per role, a dashboard for `now() - xact_start`, and a rule that analytics runs on a replica.

### 3.3 Connection storms

Each connection is a process. An autoscaling app that opens 50 connections per instance across 100 instances creates 5,000 backends, exhausts RAM, and thrashes. The database appears "down" while CPU is moderate.

**Prevention:** PgBouncer in transaction mode, a hard `max_connections`, per-app pool limits, and connection retry with jitter.

### 3.4 Failover split-brain

A naive failover promotes a replica while the old primary is still reachable. Both accept writes; reconciliation is painful or impossible.

**Prevention:** a consensus-backed leader lease (Patroni + etcd/Consul), fencing (STONITH or network isolation), and a rule that clients only write to the current leader.

### 3.5 Replication slot disk fill

A logical replication slot retains WAL until the consumer acknowledges it. A paused consumer can fill the disk and take down the primary.

**Prevention:** monitor `pg_replication_slots`, set `max_slot_wal_keep_size`, alert on retained WAL, and drop unused slots.

### 3.6 Major version upgrades

PostgreSQL major versions are not binary-compatible. `pg_upgrade` is fast but requires careful extension handling and a rollback plan. Logical replication enables near-zero-downtime upgrades but does not replicate DDL.

**Prevention:** test the upgrade on a replica, inventory extensions, run `pg_upgrade --check`, keep the old cluster until validation completes, and use logical replication for large databases with tight downtime budgets.

### 3.7 The GitLab 2017 incident

GitLab's production PostgreSQL database was accidentally deleted during a replication troubleshooting session. Five backup mechanisms failed or were misconfigured; the restore took hours, and data was lost.

**Lessons:**

- A backup is not valid until a restore has been tested end-to-end.
- Replication is not a backup — it replicates deletions.
- Runbook changes need a second pair of eyes.
- Incident transparency matters; GitLab published a detailed post-mortem.

This is the canonical "backups fail silently" story and a strong interview reference.

---

## 4. Failure Pattern Summary

| Failure | Detection | Immediate mitigation | Long-term fix |
|---|---|---|---|
| Bloat | `n_dead_tup`, table size | Manual `VACUUM`, `pg_repack` | Per-table autovacuum, short transactions |
| xID wraparound | `age(datfrozenxid)` | Emergency freeze vacuum | Monitor at 1.5B, tune freeze age |
| Connection storm | `pg_stat_activity` count | Kill idle sessions, restart pooler | PgBouncer, pool limits |
| Replication lag | LSN delta, `pg_stat_replication` | Reduce write burst, add network | Sync replica, better hardware |
| Slot disk fill | `pg_replication_slots` retained WAL | Drop/pause slot, free disk | `max_slot_wal_keep_size`, monitoring |
| Failover split-brain | Two primaries, write conflicts | Fence old primary | Patroni/quorum, STONITH |
| Lock contention | `wait_event_type='Lock'` | Kill blocker, retry | Consistent lock order, short transactions |
| Bad plan | `EXPLAIN` actual vs estimated | `ANALYZE`, hint via rewrite | Statistics targets, extended stats |
| Index bloat | Index size, `idx_scan` | `REINDEX CONCURRENTLY` | Autovacuum, fillfactor, monitor |
| Disk full | OS metrics | Archive WAL, drop temp files | Retention policy, alerts at 80% |

---

## 5. What Principal-Level Candidates Should Emphasize

1. **Correctness is the reason to choose PostgreSQL.** Lead with ACID, constraints, and isolation — not benchmark numbers.
2. **MVCC has a cost.** Vacuum, bloat, and the xmin horizon are part of the architecture, not DBA trivia.
3. **Scaling is a ladder.** Vertical → replicas → partitioning → sharding. Say where you are and why the next step is justified.
4. **Failover needs fencing.** A promoted replica plus a reachable old primary is a data-corruption incident.
5. **Backups must be restored, not just configured.** The GitLab story is the reference.
6. **Know when to leave.** 100K writes/s, global active-active, or petabyte analytics are signals to use a different system.

---

## 6. Interview Questions and Answer Shapes

**Q1: "Design the data layer for a multi-tenant SaaS. Why PostgreSQL?"**
Tenant isolation via `tenant_id` + row-level security or schema-per-tenant; ACID for billing and entitlements; JSONB for tenant-specific metadata; read replicas for dashboards; partitioning by tenant or time for large tables. At scale, shard by `tenant_id` and co-locate related rows. Explain why a document store would make cross-tenant reporting and transactions harder.

**Q2: "How do you handle 10× growth?"**
Measure the bottleneck first: CPU, IO, locks, connections, or a specific query. Then: optimize queries/indexes, add read replicas, partition large tables, archive cold data, and only then shard. Give concrete thresholds (e.g., primary CPU > 70% sustained, table > 200 GB).

**Q3: "How do you do a zero-downtime schema change?"**
Expand/contract: add nullable columns, dual-write, backfill in batches with throttling, create indexes `CONCURRENTLY`, switch reads, verify, then drop old columns. Avoid `ALTER TABLE ... TYPE` and `SET NOT NULL` without a validated check constraint. Always have a rollback plan.

**Q4: "What happens when the primary dies?"**
Patroni detects the failure via the DCS lease, promotes the replica with the highest LSN, and fences the old primary. Clients reconnect through the proxy; in-flight transactions fail and must retry. RPO depends on sync vs async replication. State the RTO and the data-loss window explicitly.

**Q5: "Why not just use DynamoDB?"**
If the access pattern is key-based and the team wants managed infinite scale, DynamoDB is reasonable. If you need joins, constraints, ad-hoc queries, geospatial/vector extensions, or multi-row transactions, PostgreSQL is simpler and cheaper at moderate scale. The decision is about query flexibility and correctness, not just throughput.

**Q6: "How do you debug a query that suddenly became slow?"**
Check `pg_stat_statements` for the query's plan change and call volume; run `EXPLAIN (ANALYZE, BUFFERS)`; compare estimated vs actual rows; check statistics freshness, index bloat, lock waits, and whether a plan flipped due to data growth. The usual causes are stale stats, a missing index, or a parameter-sensitive plan.

---

## 7. 60-Second Summary

> "PostgreSQL is a CP relational database built on MVCC and WAL. Updates create new row versions, so vacuum is mandatory and long transactions cause bloat; durability comes from WAL, with synchronous commit for zero-loss failover at a latency cost. It scales vertically, then with read replicas, then partitioning, and only then sharding. Each connection is a process, so PgBouncer is part of the architecture. Failover needs quorum and fencing, and backups must be restore-tested. I choose it for correctness, relationships, and extensions — and I leave for Cassandra, DynamoDB, Spanner, or ClickHouse when writes, global consistency, or analytics demand it."

---

**Related:** [HLD: URL shortener](../../HLD/designs/url-shortener.md) for metadata storage, [HLD: Ride matching](../../HLD/designs/ride-matching.md) for transactional ride state, [HLD: Booking system](../../HLD/designs/booking-system/README.md) for row-locking and contention.
