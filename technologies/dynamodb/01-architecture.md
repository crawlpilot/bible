# DynamoDB — Architecture

**Scope:** How DynamoDB partitions, replicates, indexes, caches, and scales; the capacity model; streams; global tables; and the limits that shape schema design.

---

## 1. Managed Service Architecture

DynamoDB is a multi-tenant service. You do not see servers, but the architecture is still concrete:

```text
Client → request router (fleet)
           │
           ├─ authenticate (IAM), authorize, validate
           ├─ look up partition metadata (key → partition → replicas)
           └─ route to the partition's leader or a replica
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   Storage node     Storage node     Storage node
     (AZ a)           (AZ b)           (AZ c)
        └──────────── quorum replication ───────────┘
```

| Layer | Responsibility |
|---|---|
| **Request routers** | Auth, throttling, metadata lookup, routing |
| **Partition metadata service** | Maps partition key ranges to storage nodes; handles splits/merges |
| **Storage nodes** | Store partition replicas; execute reads/writes; maintain indexes |
| **Replication** | Three AZs per partition; leader-based writes, quorum acknowledgement |
| **Control plane** | Table creation, capacity changes, backups, global tables |

**Key point:** a request is routed directly to the partition that owns the key. There is no central query coordinator and no cross-partition scatter for a `Query` on a single partition key. This is why key design dominates performance.

---

## 2. Partitioning

DynamoDB hashes the **partition key** to a 128-bit token and assigns ranges of the token space to partitions.

```text
partition key → hash → token → partition (token range)
```

Each partition:

- Holds roughly **10 GB** of data.
- Supports roughly **3,000 RCU** and **1,000 WCU** (planning numbers; adaptive capacity can shift load).
- Is replicated across three AZs.
- Splits automatically when it grows too large or too hot.

**Item collections:** all items with the same partition key form a collection. For tables with a sort key, the collection is ordered by the sort key. **LSIs are limited to 10 GB per item collection**, which caps how many items can share a partition key if you need an LSI.

**Hot partitions:** if one partition key receives a disproportionate share of traffic, its partition throttles even if the table has spare capacity. Adaptive capacity isolates and mitigates hot partitions, but it is not instantaneous and cannot overcome a single-key ceiling. Design keys for distribution (see §4 of the tuning guide).

**Partition splits:** when a partition exceeds the size or throughput threshold, DynamoDB splits it. The split is transparent, but it takes time; a rapidly growing hot partition can throttle during the split.

---

## 3. Replication and Consistency

Each partition has a **leader replica** and two followers in different AZs.

| Operation | Routing | Consistency |
|---|---|---|
| Write | Leader | Acknowledged after quorum durability |
| Strongly consistent read | Leader | Linearizable per item |
| Eventually consistent read | Any replica | May be stale by milliseconds |
| Transactional read/write | Coordinator + leaders | Serializable (ACID) |
| GSI read | GSI partition | Always eventually consistent |

**Strongly consistent reads** cost 1 RCU per 4 KB; eventually consistent reads cost 0.5 RCU per 4 KB (two reads per RCU). **GSIs do not support strongly consistent reads** — this is a hard limitation, not a tuning option.

**Global tables** replicate every item to other regions. Writes are accepted in any region and replicated asynchronously. Conflicts are resolved **last-writer-wins** using a timestamp; there is no merge or application-defined conflict resolution. This makes global tables suitable for session state, carts, and regional user data, but not for counters or invariants that require coordination.

**Transactions** (`TransactWriteItems`, `TransactGetItems`) provide ACID semantics across up to **100 items** and **4 MB**, at **2× the capacity cost**. They are implemented with a coordinator and two-phase commit-like protocol; they are not a substitute for a relational transaction at high volume.

---

## 4. Capacity Model

### Read Capacity Units (RCU)

```
1 RCU = 1 strongly consistent read per second of an item up to 4 KB
       = 2 eventually consistent reads per second of an item up to 4 KB
       = 0.5 transactional read per second of an item up to 4 KB
```

Reads round up to the next 4 KB. A 10 KB item costs 3 RCU (strong) or 1.5 RCU (eventual) per read.

### Write Capacity Units (WCU)

```
1 WCU = 1 write per second of an item up to 1 KB
       = 0.5 transactional write per second of an item up to 1 KB
```

Writes round up to the next 1 KB. A 3.5 KB item costs 4 WCU per write.

### Capacity modes

| Mode | How it works | Best for |
|---|---|---|
| **On-demand** | Pay per request; scales automatically | Spiky, unknown, or low-volume workloads |
| **Provisioned** | Set RCU/WCU; auto scaling adjusts | Predictable, high-volume workloads |
| **Reserved capacity** | Prepay for a term | Stable long-term baseline |

**Burst capacity:** DynamoDB retains unused capacity for a short burst (minutes), which absorbs spikes. It is not a substitute for adequate provisioning.

**Adaptive capacity:** automatically shifts throughput to hot partitions and isolates frequently accessed items. It helps, but it does not eliminate the need for a well-distributed key.

---

## 5. Indexes

### Global Secondary Index (GSI)

- A separate partition space with its own partition key and sort key.
- **Eventually consistent** only.
- Has its own RCU/WCU capacity (provisioned or on-demand).
- Can be created or deleted online.
- Best for alternate query patterns (e.g., `email → user`, `status → orders`).

**GSI write amplification:** every base-table write that affects indexed attributes also writes to each GSI. A table with five GSIs pays five extra writes. If a GSI cannot keep up, the base table write can be throttled (GSI backpressure).

### Local Secondary Index (LSI)

- Same partition key as the base table, different sort key.
- **Strongly consistent reads** are supported.
- Shares the base table's capacity.
- Must be created at table creation.
- Limited to **10 GB per item collection**.

**Decision rule:** use an LSI only when you need a second sort order on the same partition key and strong consistency. Otherwise use a GSI.

### Index projection

| Projection | Storage cost | Read cost |
|---|---|---|
| `KEYS_ONLY` | Lowest | May need a base-table fetch |
| `INCLUDE` | Medium | Covers selected attributes |
| `ALL` | Highest | Covers the whole item |

Project only what the query needs. `ALL` doubles storage and write amplification for attributes the index never serves.

---

## 6. Streams

DynamoDB Streams captures item-level changes in order per item:

```text
INSERT | MODIFY | REMOVE
  → stream record with keys, old/new image (configurable)
  → shard per partition
  → consumer (Lambda or Kinesis Client Library)
```

**Properties:**

- 24-hour retention.
- Ordered per item, not across items.
- At-least-once delivery; consumers must be idempotent.
- Old/new images can be `KEYS_ONLY`, `NEW_IMAGE`, `OLD_IMAGE`, `NEW_AND_OLD_IMAGES`.
- Lambda triggers process batches; a poison-pill record can block a shard until the retry policy exhausts.

**Use cases:** CDC to a warehouse/search index, cache invalidation, audit logs, event-driven workflows, global table replication (internal).

---

## 7. DAX

DynamoDB Accelerator is an in-memory, write-through cache in front of a table.

| Property | Value |
|---|---|
| Latency | Microseconds for cached reads |
| Consistency | Eventually consistent only (no strongly consistent reads) |
| Cache | Item cache + query cache |
| Writes | Write-through to DynamoDB |
| Invalidation | TTL per item/query; write updates the cache |
| Best for | Read-heavy, hot-key, latency-sensitive workloads |

DAX is not a general-purpose Redis replacement; it only accelerates DynamoDB access patterns. It also adds a cluster to operate (or a managed cluster to pay for).

---

## 8. TTL, Backups, and Security

| Feature | Behavior |
|---|---|
| **TTL** | Deletes items whose TTL attribute is in the past; typically within 48 hours; no WCU |
| **On-demand backup** | Full table snapshot; restore to a new table |
| **Point-in-time recovery (PITR)** | Restore to any second in the last 35 days |
| **Encryption at rest** | AWS-owned or customer-managed KMS key |
| **IAM** | Fine-grained access per table/index |
| **VPC endpoints** | Private network access without the public internet |
| **Resource policies** | Cross-account access controls |

TTL deletion is asynchronous. A query can return an expired item until it is actually deleted; filter on the TTL attribute if the application requires strict expiry.

---

## 9. Limits That Shape Design

| Limit | Value | Design implication |
|---|---|---|
| Item size | 400 KB | Store large blobs in S3 |
| Query page | 1 MB | Paginate with `LastEvaluatedKey` |
| Transaction | 100 items / 4 MB | Batching and saga patterns |
| Partition | ~10 GB | Avoid unbounded item collections |
| LSI collection | 10 GB | Do not use LSI for large histories |
| GSIs per table | 20 (default quota) | Each adds write amplification |
| LSIs per table | 5 | Create only at table creation |
| Stream retention | 24 hours | Consumers must keep up or checkpoint elsewhere |
| Attribute name size | Counts toward 400 KB | Short names reduce cost |

---

## 10. Architecture Diagram

```mermaid
graph TD
    C[Clients / SDK] --> R[Request Routers<br/>auth, throttle, route]
    R --> M[Partition Metadata]
    R --> L[Partition Leader<br/>AZ a]
    L --> F1[Follower<br/>AZ b]
    L --> F2[Follower<br/>AZ c]
    L --> S[(Streams)]
    S --> LAM[Lambda / KCL Consumer]
    L --> G[GSI Partitions]
    R --> D[DAX Cluster<br/>optional]
    D --> L
    G --> WH[(Warehouse / Search)]
    LAM --> WH
```

---

## 11. FAANG Interview Callout

**What the interviewer is testing:**

1. **Do you understand partitioning?** Hash of partition key, 10 GB and throughput per partition, hot keys, adaptive capacity.
2. **Can you do the RCU/WCU math?** 4 KB read rounding, 1 KB write rounding, eventual vs strong vs transactional costs.
3. **Do you know index trade-offs?** GSI eventual + own capacity + write amplification; LSI strong but 10 GB collection limit.
4. **Can you design a key?** High cardinality, even distribution, sort key for the query, avoid scans.
5. **Do you know the consistency limits?** Strong reads only on the base table; global tables are last-writer-wins; transactions are capped and 2×.

**30-second answer:**

> "DynamoDB partitions by the hash of the partition key; each partition has about 10 GB and 3,000 RCU / 1,000 WCU, replicated across three AZs. I design the key for the query and for distribution, use a sort key for ranges, and add a GSI for alternate access — knowing GSIs are eventually consistent and double the write cost. Reads are eventually consistent by default; strong reads are available on the base table. Hot partitions are the main failure mode, so I avoid celebrity keys and unbounded collections. It is the right choice for known key-based access at elastic scale, not for ad-hoc queries."
