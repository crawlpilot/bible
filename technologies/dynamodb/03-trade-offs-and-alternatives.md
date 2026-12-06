# DynamoDB — Trade-Offs and Alternatives

**Scope:** DynamoDB's consistency position, cost model, and comparison with Cassandra, MongoDB, PostgreSQL, Bigtable, Cosmos DB, and Firestore. The goal is to choose it for the right reasons and to know when it stops fitting.

---

## 1. CAP and PACELC Position

DynamoDB is **AP by default** but offers per-request consistency choices:

| Operation | Consistency | CAP framing |
|---|---|---|
| Eventually consistent read | May be stale | AP |
| Strongly consistent read | Linearizable per item | CP-like for that item |
| Transactional read/write | Serializable, single region | CP-like |
| Global table write | Local write, async replication | AP with last-writer-wins |
| GSI read | Always eventual | AP |

### PACELC

| Condition | Choice |
|---|---|
| Partition (P) | Availability (A) — replicas continue serving; writes route to the partition leader; the service is multi-AZ |
| Else (E) | Latency (L) — eventually consistent reads by default; strong reads and transactions cost more |

**The nuance:** DynamoDB is not a single monolithic AP system. Each item has a leader, so a strongly consistent read is linearizable for that item. The table as a whole is not globally linearizable, and GSIs are always eventual. Global tables are explicitly AP with LWW conflict resolution.

---

## 2. Consistency Options and Their Cost

| Read type | RCU per 4 KB | Staleness | Use |
|---|---:|---|---|
| Eventually consistent | 0.5 | Milliseconds | Feeds, profiles, catalogs |
| Strongly consistent | 1.0 | None (per item) | Balance, inventory, permissions |
| Transactional | 2.0 | None, serializable | Multi-item invariants |
| GSI read | 0.5 (eventual only) | Async replication | Alternate query paths |

**Read-your-writes:** a write is immediately visible to strongly consistent reads on the base table. A GSI may lag, so a query that depends on the new value can miss it. If the product requires immediate visibility, read the base table by key or use an LSI.

**Global tables:** a write in us-east-1 is visible in eu-west-1 after replication (typically < 1 s). Concurrent writes to the same item in different regions resolve by timestamp; the loser is discarded. Do not use global tables for counters, inventory, or anything requiring coordination.

---

## 3. Cost Model

DynamoDB pricing has four main components:

1. **Read/write capacity** (provisioned or on-demand).
2. **Storage** per GB-month.
3. **Indexes** (storage + capacity).
4. **Extras:** backups, PITR, streams, DAX, global tables, data transfer.

### Provisioned vs on-demand

| Mode | Pricing shape | Best for |
|---|---|---|
| Provisioned | $/RCU-hour + $/WCU-hour | Predictable, high utilization |
| Provisioned + auto scaling | Hourly + scaling | Predictable baseline with peaks |
| On-demand | $/million requests | Spiky, unknown, low volume |
| Reserved capacity | Prepay 1–3 years | Stable baseline |

**Order-of-magnitude list prices (us-east-1, standard table; verify current pricing):**

```
Provisioned:  $0.00013 per RCU-hour  ≈ $0.095/month per RCU
              $0.00065 per WCU-hour  ≈ $0.475/month per WCU
On-demand:    $0.25 per million read request units
              $1.25 per million write request units
Storage:      $0.25 per GB-month
```

**Worked example:**

```
1,000 RCU + 1,000 WCU provisioned, 24/7:
  RCU: 1,000 × $0.00013 × 730 = $94.90/month
  WCU: 1,000 × $0.00065 × 730 = $474.50/month
  Total capacity: ~$569/month

Same workload on-demand, 100M reads + 50M writes/month:
  Reads:  100M / 1M × $0.25 = $25
  Writes:  50M / 1M × $1.25 = $62.50
  Total: ~$87.50/month
```

**The crossover:** on-demand is cheaper for spiky or low utilization; provisioned is cheaper when you consistently use > 30–40% of the provisioned capacity. Model the actual request mix, not just averages.

### Cost traps

| Trap | Why it costs | Mitigation |
|---|---|---|
| Scans | Read every item; cost grows with table size | Query by key; use a GSI |
| Hot keys | Throttling + retries + over-provisioning | Shard the key; cache |
| GSIs | Extra storage + write capacity per index | Project only needed attributes |
| Large items | RCU/WCU round up; 400 KB item is 100 WCU | Store blobs in S3 |
| Strong reads | 2× RCU vs eventual | Use eventual where acceptable |
| Transactions | 2× capacity | Reserve for true invariants |
| Global tables | Cross-region replication + data transfer | Replicate only what needs it |
| DAX | Cluster hours | Use only for read-heavy hot workloads |

---

## 4. Comparison: DynamoDB vs Cassandra

| Dimension | DynamoDB | Cassandra |
|---|---|---|
| Management | Fully managed | Self-managed (or managed service) |
| Consistency | Per-request strong/eventual; transactions | Tunable quorum |
| Scaling | Automatic partitioning | Add nodes, rebalance |
| Multi-region | Global tables (LWW) | Active-active multi-DC |
| Query | Key, GSI, limited | CQL, partition-key access |
| Cost | Pay per request/capacity | Infrastructure + ops |
| Best for | AWS-native, elastic, small ops team | Predictable high write scale, multi-cloud |

**Decision rule:** DynamoDB when you want managed elasticity and can design around keys. Cassandra when you need multi-cloud/on-prem, predictable high write throughput, and control over compaction and replication.

---

## 5. Comparison: DynamoDB vs MongoDB

| Dimension | DynamoDB | MongoDB |
|---|---|---|
| Model | Key-value/document (limited nesting queries) | Rich document model, aggregation pipeline |
| Query | Key/GSI; filter after read | Ad-hoc queries, secondary indexes, aggregation |
| Transactions | 100 items, 2× cost | Multi-document, richer |
| Scaling | Managed automatic sharding | Native sharding (self-managed/Atlas) |
| Consistency | Per-request strong/eventual | Tunable read/write concerns |
| Best for | Known key access at scale | Evolving document schemas, richer queries |

**Decision rule:** DynamoDB for predictable key access and managed scale; MongoDB when the document model and query flexibility are the priority.

---

## 6. Comparison: DynamoDB vs PostgreSQL

| Dimension | DynamoDB | PostgreSQL |
|---|---|---|
| Model | Key-value/document | Relational, SQL |
| Consistency | Per-item strong/eventual; 100-item transactions | Full ACID, multi-row |
| Query | Key/GSI | Joins, aggregations, ad-hoc |
| Scale | Managed horizontal | Vertical + replicas + sharding |
| Ops | None | Vacuum, failover, pooling |
| Cost | Request-based | Hardware/managed instance |
| Best for | Known access, elastic scale | Relationships, correctness, evolving queries |

**Decision rule:** if the query is known and key-based, DynamoDB removes operational burden. If the domain is relational or the query patterns are still evolving, PostgreSQL is safer and cheaper at moderate scale.

---

## 7. Comparison: DynamoDB vs Bigtable / Cosmos DB / Firestore

| System | Model | Strength | Trade-off |
|---|---|---|---|
| **Bigtable** | Wide-column, HBase API | Massive analytical/scan workloads, HBase ecosystem | Not a general application DB; row-key design |
| **Cosmos DB** | Multi-model, global | Five consistency levels, multi-region | Vendor lock-in, cost complexity |
| **Firestore** | Document, real-time sync | Mobile/web offline sync, live queries | Limited query model; not for high-throughput backend |
| **DynamoDB** | Key-value/document | Managed scale, predictable latency, AWS integration | Key design, GSI limits, cost traps |

**Decision rule:** stay within the cloud you already use unless a specific capability (Cosmos consistency levels, Firestore offline sync, Bigtable HBase API) is decisive.

---

## 8. Decision Flowchart

```text
Is the hot query served by a single partition key?
│
├─ No → PostgreSQL / search engine / data warehouse.
│
└─ Yes
   │
   ├─ Do you need multi-item ACID at high volume?
   │   ├─ Yes → PostgreSQL/Aurora (DynamoDB transactions are 100 items, 2×).
   │   └─ No  → continue.
   │
   ├─ Do you need global active-active writes with conflict resolution?
   │   ├─ Yes, and LWW is acceptable → DynamoDB global tables.
   │   ├─ Yes, and conflicts must be resolved → Spanner/CockroachDB/custom.
   │   └─ No → single-region DynamoDB.
   │
   ├─ Is the workload spiky or unknown?
   │   ├─ Yes → on-demand.
   │   └─ No  → provisioned + auto scaling (cheaper at high utilization).
   │
   ├─ Do you need sub-millisecond reads?
   │   ├─ Yes → DAX or Redis in front.
   │   └─ No  → DynamoDB directly.
   │
   └─ Is the team willing to design keys and handle throttling?
       ├─ Yes → DynamoDB.
       └─ No  → PostgreSQL/managed relational.
```

---

## 9. Trade-Off Summary

| Requirement | DynamoDB | Better alternative |
|---|---|---|
| Known key access at elastic scale | ✅ Excellent | — |
| Ad-hoc queries/joins | ❌ | PostgreSQL |
| Multi-item ACID > 100 items | ❌ | PostgreSQL/Aurora |
| Global active-active with LWW | ✅ Global tables | Spanner for stronger semantics |
| Sub-ms cache reads | ⚠️ DAX | Redis/Memcached |
| Petabyte analytics | ❌ | ClickHouse/BigQuery/Athena |
| Multi-cloud/on-prem | ❌ | Cassandra/MongoDB |
| Full-text search | ❌ | Elasticsearch/OpenSearch |
| Predictable high write throughput | ⚠️ Cost | Cassandra |
| Zero ops | ✅ | — |

---

## 10. FAANG Interview Callout

**What the interviewer is testing:**

1. **Can you state the consistency model precisely?** AP by default, strong reads per item, GSIs always eventual, global tables LWW.
2. **Can you do the cost math?** RCU/WCU rounding, on-demand vs provisioned crossover, GSI amplification, scan cost.
3. **Do you know the alternatives?** Cassandra for multi-cloud write scale, PostgreSQL for relational, Bigtable for HBase/analytics, Cosmos for multi-model global.
4. **Can you choose a capacity mode?** Spiky/unknown → on-demand; predictable high utilization → provisioned.
5. **Do you understand the lock-in?** DynamoDB's API and operational model are AWS-specific; the exit cost is real.

**30-second answer:**

> "DynamoDB is AP by default with per-item strong reads and 100-item transactions. It is the right choice when every hot query is a key lookup and you want managed elastic scale. The cost model rewards good key design: scans, hot partitions, and extra GSIs are where budgets die. I use on-demand for spiky workloads and provisioned for predictable high utilization, and I compare against Cassandra for multi-cloud write scale and PostgreSQL for relational queries. Global tables are convenient but last-writer-wins, so I do not use them for counters or inventory."
