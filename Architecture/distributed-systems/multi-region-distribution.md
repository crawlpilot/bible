# Multi-Region Distribution

## The Core Problem (Start Here)

You've built a successful US-based service. Your EU users complain about 200ms latency (transatlantic round-trip). Then your US data center goes down for 2 hours — and all EU users lose access entirely. You also get a legal notice: GDPR requires that EU user data must not leave EU territory.

Three problems, all requiring multi-region architecture. But multi-region is hard:

```
Single-region (current state):
  EU User ────────────── 200ms ──────────────► US Data Center
                                                  [DB Master]
                                                  [API Servers]

Problem 1: latency — 200ms just to reach the server
Problem 2: availability — US outage = global outage
Problem 3: compliance — EU data stored in US = GDPR violation

Multi-region (desired state):
  EU User ──5ms──► EU Region         US User ──5ms──► US Region
                    [DB Replica]                         [DB Master]
                   ◄─── async replication (lag: 10-100ms) ────────
```

---

## Deployment Topologies

### Active-Passive (Single Master)

One region handles all writes. Other regions serve reads from replicas.

```
                       ┌──────────────────┐
                       │   US-East (Primary)│
     ┌─────────────────│   ● DB Master      │─────────────────┐
     │                 │   ● App Servers    │                 │
     │                 └──────────────────┘                 │
     │ async replication                    async replication│
     ▼                                                        ▼
┌──────────────────┐                              ┌──────────────────┐
│  EU-West (Replica) │                              │ AP-Southeast (Replica) │
│  ● DB Replica      │                              │  ● DB Replica    │
│  ● App Servers     │                              │  ● App Servers   │
│  READ ONLY         │                              │  READ ONLY       │
└──────────────────┘                              └──────────────────┘

Writes: All go to US-East (even from EU)
Reads: Served from nearest region (stale by replication lag)
```

**RPO (Recovery Point Objective):** How much data can you lose if primary fails?
- = replication lag at time of failure
- Async replication lag: typically 10–100ms at steady state
- Under heavy write load or network partition: can reach seconds/minutes

**RTO (Recovery Time Objective):** How long until you're back online after primary fails?
- Manual failover: 15–60 minutes (human decision required)
- Automated failover: 30 seconds – 5 minutes (tools: AWS RDS Multi-AZ, PgBouncer + Patroni, Route 53 health checks)

**Warm standby vs cold standby:**
| | Cold Standby | Warm Standby | Hot Standby |
|---|---|---|---|
| Replica running? | No | Yes, not serving traffic | Yes, serving reads |
| Failover time | 30–60 min | 5–15 min | 30s – 2 min |
| Cost | Low | Medium | High (full replica fleet) |
| Data loss risk | High | Low | Very low |

---

### Active-Active (Multi-Master)

All regions accept writes. Requires conflict resolution.

```
┌──────────────────┐       bidirectional       ┌──────────────────┐
│   US-East        │◄─── async replication ───►│   EU-West        │
│   ● DB Master    │                           │   ● DB Master    │
│   ● App Servers  │                           │   ● App Servers  │
│   READS+WRITES   │                           │   READS+WRITES   │
└──────────────────┘                           └──────────────────┘
```

**The core challenge: Write conflicts**

User updates their profile simultaneously in US and EU:
```
Time 0: User profile = { name: "Alice", country: "US" }

US write at T=100ms: { name: "Alice Smith", country: "US" }
EU write at T=120ms: { name: "Alice",       country: "DE" }

Which wins? You can't merge field-by-field easily — partial merge creates { name: "Alice Smith", country: "DE" } which neither user intended.
```

Conflict resolution strategies (in order of sophistication):
1. **Last Write Wins (LWW):** Choose by timestamp → requires synchronized clocks (dangerous — see `time-and-causality.md`)
2. **Region priority:** Designate US-East as "wins all conflicts" → unfair, business logic dependent
3. **Application-level merge:** Application defines merge function per data type
4. **CRDTs:** Mathematically conflict-free data structures (see `crdts-and-conflict-resolution.md`)
5. **Operational transformation:** Used by Google Docs, complex to implement

---

### Single-Region Writes + Global Reads (The Common Middle Ground)

Most companies start here. All writes go to one "home" region per user or per entity:

```
EU User:
  Writes → nearest write master in EU → async replication to all regions
  Reads  → any region (stale by lag)

US User:
  Writes → nearest write master in US → async replication to all regions  
  Reads  → any region (stale by lag)
```

**Routing by user "home" region:**
```python
def get_write_endpoint(user_id: str) -> str:
    region = user_profile.home_region(user_id)  # stored at signup
    return MASTER_ENDPOINTS[region]

def get_read_endpoint(request_context) -> str:
    nearest = geoip.nearest_region(request_context.ip)
    return REPLICA_ENDPOINTS[nearest]  # may return stale data
```

**Stale read problem:** After a user writes, they immediately read — but their read hits a replica that hasn't replicated the write yet. Common fix: **read-your-writes consistency** via session tracking:

```python
# After write, record the write LSN (log sequence number)
session.last_write_lsn = db.write(data)

# On subsequent read, ensure replica is caught up
def read(session):
    replica = get_nearest_replica()
    replica.wait_for_lsn(session.last_write_lsn, timeout_ms=500)  # wait up to 500ms
    return replica.read(...)
```

---

## Synchronous vs Asynchronous Replication

| | Synchronous | Asynchronous |
|---|---|---|
| Write latency | Write waits for replica ACK → adds round-trip (~10–100ms per region) | No wait → same as single-region |
| Durability | Data confirmed in N regions before ACK | Data may be lost if primary fails before replica catches up |
| Availability | Write blocked if any sync replica is down | Write succeeds even if replicas are behind |
| Use case | Financial data, strong consistency required | Social media, eventual consistency OK |
| Production example | Synchronous standby in PostgreSQL, Google Spanner | MySQL async replication, DynamoDB Global Tables |

**Semi-synchronous:** One replica is synchronous; others are async. Ensures data in 2 regions (durable) while limiting latency impact.

---

## Multi-Region Consensus

For strongly consistent multi-region systems (e.g., financial ledgers), you need consensus across regions. This is expensive but necessary.

### Cross-Region Quorum

A 3-region Raft/Paxos cluster (e.g., US-East, EU-West, AP-Southeast) requires a majority quorum (2/3). A write is committed when 2 regions acknowledge it:

```
Leader: US-East
  Write: Append to log
  Send to: EU-West and AP-Southeast in parallel

EU-West ACK: 20ms  ← first ACK → quorum! commit write
AP-Southeast ACK: 180ms ← second ACK (arrives later, already committed)

Client latency: 20ms (US→EU) + processing ≈ 50–70ms total
```

**Problem:** If you need ACK from regions in different continents:
- US-East to EU-West: ~80ms RTT
- US-East to AP-Southeast: ~180ms RTT

Every write sees at least the nearest inter-region RTT. This is why Spanner targets 2–5ms intra-zone and accepts 14ms cross-continent commits.

### Google Spanner Approach

Spanner uses:
1. **TrueTime API** — GPS + atomic clocks guarantee bounded clock uncertainty
2. **Commit wait** — Leader waits `2 * clock_uncertainty` (typically 7ms) before acknowledging → ensures causality
3. **Paxos groups per shard** — Quorum only required within a shard's replica set

Result: 14ms commit latency for global external consistency. See `time-and-causality.md` for TrueTime details.

---

## GDPR and Data Sovereignty

### The Constraint

GDPR Article 44–49: EU personal data cannot be transferred outside EU/EEA without adequate protection. This means:
- User PII (name, email, address, IP, device IDs) cannot be stored or processed in non-EU systems
- Violating this: up to €20M or 4% of global annual revenue fine

### Routing Architecture

```
Request from EU user (identified by geoIP):
  API Gateway → EU region only
    → EU-West database (PII stored here)
    → EU-West computation

Request from US user:
  API Gateway → US region
    → US-East database (US PII here)
```

**Multi-region data store with data residency:**
- DynamoDB Global Tables: configure which tables replicate to which regions → EU tables replicate only within EU regions
- CockroachDB: `CONFIGURE ZONE FOR TABLE ... CONSTRAINTS = [{+region=eu-west}]`
- PostgreSQL: logical replication with publication filtering — subscribe only to non-PII tables in cross-region replication

**Shared non-PII data:**
- Product catalog, content, feature flags → replicate globally (no residency constraint)
- Pricing, inventory → replicate globally with last-writer-wins

**User look-up routing:**
```python
# Home region lookup service — single global table mapping user_id → home_region
# This table contains no PII (only user_id which is opaque)
def get_user_home_region(user_id: str) -> str:
    return user_region_table.get(user_id)  # global, low-cardinality lookup
```

---

## Service Topology and Data Residency

The GDPR section above answers "where may the data live". This section answers the next question: **which services may run where, and what happens when a region fails?**

### The Three Service Classes

| Class | State | Deployed | Routed by | Example |
|---|---|---|---|---|
| **Global stateless** | None | Every region | Nearest region | Catalog, search, static API |
| **Regional cell** | Regional | Per cell | User or tenant home cell | Checkout, cart, orders |
| **Global stateful** | Global | Few regions | Home region or anycast | Identity directory, billing, fraud |

Most systems need all three. The mistake is treating every service as global: a global service with regional data is either a latency problem or a residency violation, depending on which region answers.

### Cell-Based Topology

A **cell** is a complete stack — compute, cache, and a regional database — that serves a subset of users. Cells bound the blast radius in a way that regions cannot.

```mermaid
flowchart TB
    R[Global router<br/>user -> cell] --> C1[Cell 1<br/>eu-west]
    R --> C2[Cell 2<br/>eu-central]
    R --> C3[Cell 3<br/>us-east]
    C1 --> D1[(Regional DB<br/>PII stays here)]
    C2 --> D2[(Regional DB)]
    C3 --> D3[(Regional DB)]
    R --> G[(Global directory<br/>user -> cell, no PII)]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class R client
    class C1,C2,C3 write
    class D1,D2,D3,G storage
```

**What to notice:** the router knows the cell, not the data. The global directory maps an opaque `user_id` to a cell and contains no PII, so it can replicate globally without a residency problem.

| Decision | Rule | Why |
|---|---|---|
| Cell size | 3–10% of traffic | A cell failure should be survivable, not fatal |
| Cell count | Enough to isolate tenants and regions | 20 cells at 5% each bounds the blast radius |
| Cross-cell calls | Avoid on the request path | They reintroduce the shared dependency |
| Cell migration | Dual-write, verify, cut over, delete | Moving a tenant is a migration, not a config change |
| Router availability | Cached locally, with a stale fallback | The router must not be a single point of failure |

### Classify the Data Before the Topology

| Data | Class | May cross a border? | Replication |
|---|---|---|---|
| Name, email, address, IP | Residency-bound PII | No | Home region only |
| Opaque `user_id` | Global | Yes | Global directory |
| Catalog, content, feature flags | Global | Yes | Full replication |
| Payment instruments | Residency-bound plus PCI | No | Home region, tokenised |
| Aggregated analytics | Derived | Usually yes, if not re-identifiable | Regional or aggregated global |
| Logs containing PII | Residency-bound | No | Redact before export |

The classification is the input to the topology. A service that reads a residency-bound table cannot be deployed globally without a routing rule.

### Residency-Aware Failover

This is the constraint most multi-region designs miss. If `eu-west` fails, you cannot fail EU personal data over to `us-east`.

| Failure | Naive failover | Correct behaviour |
|---|---|---|
| `eu-west` unavailable | Send EU traffic to `us-east` | Fail over to `eu-central`, or degrade EU writes |
| `eu-central` also unavailable | Send EU traffic to `us-east` | Reject EU writes; keep reads from the last known state |
| Network partition between EU regions | Merge both sides | Keep each side local; reconcile within the jurisdiction |
| Global directory unavailable | Route by geoIP | Cached mapping, then geoIP, then a safe default |

**RTO and RPO differ by data class.** Residency-bound data can only fail over within its jurisdiction, so the DR region must be chosen for legal proximity, not just latency. A failover that violates residency is worse than downtime: it is a reportable event.

> [!WARNING]
> Test the failover with the residency rule enabled. A DR plan that says "fail over to the nearest healthy region" will move EU PII to the US on the first real test, and nobody will notice until the audit.

### The Routing Table

```text
user_id (opaque)  -> home_cell      global, 50M rows x 40 B = 2 GB
tenant_id         -> legal_entity   global, small
legal_entity      -> region         global, static
```

| Property | Value | Consequence |
|---|---|---|
| Size | 2 GB for 50M users | Fits in memory; can be cached at the edge |
| Update rate | Low | Changes are migrations, not routine writes |
| Read path | Every request | Must be cached with a stale fallback |
| Failure mode | Stale route | Wrong region, higher latency, possible residency breach |

A stale route is not just slow. If a user's data has moved and the router still points at the old cell, the request either reads stale data or crosses a border. Route changes need the same expand-contract discipline as a schema change: dual-route, verify, then cut over.

### Global Services That Need Global Data

Some services genuinely need a global view: identity, billing, fraud, and abuse. The pattern is to keep the **directory** global and the **payload** regional.

| Service | Global part | Regional part |
|---|---|---|
| Identity | `user_id -> region`, credential hash | Profile, PII, sessions |
| Billing | Account to legal entity | Invoices, payment methods |
| Fraud | Aggregated risk features | Transaction detail |
| Abuse | Blocklist of hashed identifiers | Content and reports |

The global part must be small, non-PII, and replicated with a consensus or a conflict-free rule. The moment it contains PII, the residency constraint applies to it too.

### Decision Table

| Situation | Topology | Why |
|---|---|---|
| All data is non-PII | Global services, regional replicas | Latency and availability only |
| PII in one jurisdiction | Single region plus in-jurisdiction DR | Residency bounds the failover set |
| PII in multiple jurisdictions | Cells per jurisdiction, global directory | Each cell stays legal; the directory stays small |
| A tenant requires data localisation | Dedicated cell per tenant | Contractual and legal isolation |
| Global low-latency reads of non-PII | Full replication | No residency constraint |
| Global writes of PII | Do not; route to the home cell | Writes cannot be merged across borders |

### Checkpoint — Topology and Residency

<details>
<summary>Why can the global directory contain a user ID but not an email address?</summary>

Because the user ID is opaque and does not identify a person without the mapping held in the regional store. The email is PII, so storing it globally transfers personal data across borders. The directory is a routing index, not a customer record.

</details>

<details>
<summary>What is wrong with "fail over to the nearest healthy region"?</summary>

It ignores the legal jurisdiction of the data. The nearest healthy region may be in another country, which turns a availability incident into a residency breach. Failover must be constrained to regions that may legally hold the data, even if that means a longer RTO or a degraded service.

</details>

<details>
<summary>When is a cell better than a region?</summary>

When the blast radius must be smaller than a region. A region failure takes out every tenant in it; a cell failure takes out 3–10% of tenants. Cells also let you migrate a single tenant without moving the whole region.

</details>

---

## CRDTs for Multi-Region Conflict-Free Writes

For data that can be expressed as a CRDT (see `crdts-and-conflict-resolution.md`), you get conflict-free multi-region writes:

### Shopping Cart (OR-Set CRDT)

```
US-East at T=100ms: add("milk", tag=uuid1)
EU-West at T=120ms: add("eggs", tag=uuid2)

Replication (async):
  US-East receives EU-West op: add("eggs", tag=uuid2) → merge: {milk, eggs}
  EU-West receives US-East op: add("milk", tag=uuid1) → merge: {milk, eggs}

Converged state (both regions): { milk, eggs }  ← no conflict resolution needed
```

### Counters (PN-Counter CRDT)

```
Like counter, upvote count, inventory delta:
Each region has its own increment register.
  US-East increments: delta_us += 1
  EU-West increments: delta_eu += 1
  Total = sum of all region deltas → always correct, always convergent
```

### What CRDTs Don't Cover

- Profile updates (last-write-wins is often wrong)
- Financial transfers (need atomic globally-ordered operations)
- Anything requiring global uniqueness (unique usernames, reservations)

For those, you still need synchronous cross-region coordination or route to a single authoritative region.

---

## Production Examples

### DynamoDB Global Tables

```
Fully managed active-active multi-region DynamoDB.
Each region has a full replica. Writes go to any region.
Conflict resolution: LWW (last write wins by timestamp).
Replication lag: typically < 1 second.
```

**Trade-off:** LWW conflict resolution means if two regions write the same item within ~1 second, one write is silently discarded. Acceptable for many use cases (user sessions, preferences); dangerous for financial data.

### CockroachDB Multi-Region

```sql
-- Assign table to home region
ALTER TABLE users SET LOCALITY REGIONAL BY ROW;  -- routes each row to its home region

-- Reads from any region are still strongly consistent (cross-region Raft quorum)
-- Reads from home region: ~10ms (local)
-- Reads from non-home region: ~80-180ms (cross-region quorum)
```

CockroachDB's "super region" feature can enforce data residency for GDPR.

### Cassandra Multi-Datacenter

```
Cassandra treats each region as a datacenter.
Replication factor per datacenter: replication_factor=3 means 3 replicas per datacenter.
Consistency levels:
  LOCAL_QUORUM: quorum within local DC only (no cross-region latency)
  EACH_QUORUM: quorum in EVERY DC (strong cross-region consistency, high latency)

Example:
  keyspace replication = {'class': 'NetworkTopologyStrategy', 'us-east': 3, 'eu-west': 3}
  Write with LOCAL_QUORUM: fast (within-DC only)
  Read with LOCAL_QUORUM: reads local replicas (may see stale data)
```

### Shopify: Single-Region per Shop

Shopify routes each merchant to a "home" region. All writes for that merchant go to that region's primary. Global replication for reads. This avoids multi-master conflicts entirely — each entity has exactly one home region.

---

## Failure Modes and Recovery

### Region Failure

**Active-passive failover:**
1. Health check detects primary region down
2. DNS/anycast routing redirects to DR region
3. DR region replica is promoted to master
4. Application reconnects

**Recovery time breakdown:**
- Health check detection: 10–30s
- DNS propagation: 30s – 5 min (depends on TTL; use low TTL ~30s for faster failover)
- Database promotion: 30s – 2 min
- Application reconnect: 5–30s
- **Total:** 1–8 minutes typical

**Data loss (RPO) on async replication:**
- Replication lag at time of failure = data loss
- Under write spike just before failure: potentially many seconds of data

### Network Partition Between Regions

**Example:** US-East and EU-West lose connectivity for 2 minutes.

Active-passive: EU-West serves reads (may be stale); writes fail (all go to US-East which EU can't reach)
Active-active: Both regions continue writes → diverge → need conflict resolution on reconnect

**Handling partitions in active-passive:**
```
Option A: Reject writes in all replicas during partition
  → High availability sacrificed, data consistency preserved

Option B: Allow reads with stale data; buffer writes until primary reachable  
  → Reads continue (stale), writes queued; risk of large lag on reconnect

Option C: Promote replica to master (split-brain)
  → Two masters, both accepting writes, diverge
  → DANGEROUS without fencing: two masters can conflict
  → Need fencing tokens and STONITH-style mechanisms (see failure-detection-and-recovery.md)
```

---

## Decision Framework

```
Do you need multi-region?
  ├─ User latency > 100ms across regions? → Yes
  ├─ Single region MTBF acceptable? (rare for >99.9% SLA) → No → Multi-region needed
  └─ Data residency regulations (GDPR, etc.)? → Yes → Must be multi-region

What topology?
  ├─ Can tolerate cross-region write latency? (financial, strong consistency)
  │   └─ Yes → Active-passive or synchronous replication with strong consistency
  ├─ Need low write latency globally?
  │   ├─ Can partition data by owner? (each user has a home region)
  │   │   └─ Yes → Single-region writes per entity (Shopify model)
  │   └─ Truly global concurrent writes on same data?
  │       ├─ Data expressible as CRDT? → Yes → CRDT-based active-active
  │       └─ Arbitrary writes? → LWW active-active (accept some data loss) or redesign

What consistency level?
  ├─ Financial/inventory: synchronous, cross-region consensus → Spanner/CockroachDB
  ├─ User profiles: async with read-your-writes → DynamoDB Global Tables + session tokens
  ├─ Social feeds: eventual consistency → Cassandra LOCAL_QUORUM
  └─ Shopping cart: CRDT-based → Riak, DynamoDB with custom CRDT
```

---

## Trade-off Summary

| Topology | Write Latency | Read Latency | Consistency | Complexity | Use Case |
|---|---|---|---|---|---|
| Active-passive (async) | Low (local) | Low (local replica) | Eventual (lag) | Low | Most apps |
| Active-passive (sync) | High (+cross-region RTT) | Low | Strong | Medium | Finance |
| Active-active LWW | Low | Low | Eventual (conflict) | Medium | Sessions, caches |
| Active-active CRDTs | Low | Low | Eventual (convergent) | High | Carts, counters |
| Home-region routing | Low (writes to home) | Low (local reads) | Read-your-writes | Medium | Multi-tenant SaaS |
| Spanner-style | High (~14ms) | Low | External consistency | Very High | Global financial |

---

## Checkpoint — The Multi-Region Test

<details>
<summary>What is the difference between RPO and RTO?</summary>

RPO is how much data you can lose, measured in time — the gap between the last durable write and the failure. RTO is how long you can be down before recovery completes. Asynchronous replication gives a low RTO with a non-zero RPO; synchronous replication gives near-zero RPO at the cost of write latency and availability. The two are separate budget lines and are often conflated in a single "DR" number.

</details>

<details>
<summary>Why can residency-bound data not fail over to the nearest healthy region?</summary>

Because the nearest region may be in another jurisdiction. Moving EU personal data to the US to restore availability turns an outage into a compliance incident, which is worse: it is reportable, it carries a fine, and it may be irreversible once the data has been processed there. The failover set must be the regions that may legally hold the data, even if the RTO is longer.

</details>

<details>
<summary>Why does home-region routing give read-your-writes more cheaply than global consensus?</summary>

Because the writes for one user go to one region, so there is no concurrent writer to coordinate with and no cross-region round trip on the write path. The read can be served locally once that region has applied the write, and other regions only need the replicated copy for display. The cost is that a user's latency depends on their distance from their home region, and moving a user is a migration.

</details>

---

## Interview Simulator

### Q1. "How would you design a globally distributed service with low latency everywhere?"

<details>
<summary>Model answer</summary>

Start from the data, not the map. Partition by owner so each user has a home region: writes go there, reads are served locally with read-your-writes, and other regions get an asynchronous copy. That gives low write latency without global consensus. Then add a routing layer that maps the user to the home region, cached and with a fallback. Reserve synchronous cross-region consensus for the operations that genuinely need it, such as payments or inventory, and accept the extra round trip there.

</details>

**What earns the point:** data ownership before topology.

### Q2. "What is the trade-off between active-passive and active-active?"

<details>
<summary>Model answer</summary>

Active-passive is simpler: one writer, asynchronous or synchronous replication, and a failover procedure. It costs a standby region that is mostly idle and an RTO measured in minutes. Active-active accepts writes in more than one region, which removes the failover and reduces write latency, but creates conflicts that must be merged — LWW loses data, CRDTs constrain the data type, and consensus adds a round trip. The choice is whether the write latency or the conflict complexity is the bigger cost.

</details>

**What earns the point:** the conflict cost, not just "active-active is faster".

### Q3. "How do you handle GDPR in a multi-region architecture?"

<details>
<summary>Model answer</summary>

Classify the data first: PII is residency-bound, opaque identifiers and catalog data are not. Keep PII in the user's home jurisdiction, replicate only non-PII globally, and make the global directory map an opaque ID to a region. Failover is constrained to regions that may legally hold the data. Then test the failover with the rule enabled, because a generic "nearest healthy region" plan will move PII across a border on the first real test.

</details>

**What earns the point:** classification, directory separation, and constrained failover.

### Q4. "A user in the EU posts, and a follower in the US should see it quickly. Walk me through it."

<details>
<summary>Model answer</summary>

The post is written to the EU home region and committed there. It is replicated asynchronously to the US, typically with a lag of tens to hundreds of milliseconds. The US follower's feed reads from a local replica, so it sees the post after the lag, not after a cross-region round trip. If the follower must see their own comment immediately, that write goes to their home region and the read waits for that region's LSN. The design accepts a small, bounded staleness on other people's posts in exchange for local read latency.

</details>

**What earns the point:** write home, replicate async, read local, bound the lag.

### Q5. "What breaks first at 10× traffic in a multi-region design?"

<details>
<summary>Model answer</summary>

Replication lag. The cross-region link has fixed bandwidth and a fixed RTT, so as write volume grows the replica falls further behind, and every read-your-writes and staleness guarantee degrades. The fixes are to partition writes more finely so each region owns less, compress or batch the replication stream, and move read traffic to the home region for the data that must be fresh. Adding regions does not fix a saturated link.

</details>

**What earns the point:** the link as the first bottleneck.

---

## Flashcards

<details>
<summary>What is RPO?</summary>

Recovery point objective: the maximum amount of data, measured in time, that may be lost.
</details>

<details>
<summary>What is RTO?</summary>

Recovery time objective: the maximum acceptable time to restore service.
</details>

<details>
<summary>What does asynchronous replication imply for RPO?</summary>

A non-zero RPO equal to the replication lag at the time of failure.
</details>

<details>
<summary>What is active-passive?</summary>

One region serves writes; the other is a standby that takes over on failure.
</details>

<details>
<summary>What is active-active?</summary>

More than one region accepts writes, which requires a conflict resolution rule.
</details>

<details>
<summary>What does LWW cost in active-active?</summary>

Silent data loss: the losing concurrent write is discarded.
</details>

<details>
<summary>What is home-region routing?</summary>

Each user or tenant has a region that owns their writes, giving read-your-writes without global consensus.
</details>

<details>
<summary>What is the Spanner commit-wait cost?</summary>

Roughly 14 ms, paid to get external consistency.
</details>

<details>
<summary>What is a cell?</summary>

A complete stack serving a subset of users, used to bound blast radius below a region.
</details>

<details>
<summary>What may the global directory contain?</summary>

Opaque identifiers and routing metadata, not PII.
</details>

<details>
<summary>Why is a residency-aware failover test necessary?</summary>

Because a generic failover will move PII to another jurisdiction and nobody notices until the audit.
</details>

<details>
<summary>What is the first bottleneck at 10× traffic?</summary>

Cross-region replication lag on the fixed link.
</details>

---

## One-Minute Recall

1. What does asynchronous replication do to RPO?
2. What does Spanner's commit-wait cost?
3. What does home-region routing avoid?
4. What must the global directory never contain?
5. What is the first multi-region bottleneck at 10×?

<details>
<summary>Answers</summary>

1. It makes RPO non-zero, equal to the lag. 2. About 14 ms. 3. A cross-region write round trip and global consensus. 4. PII. 5. Replication link lag.

</details>

---

## Teach-Back Challenge

Explain to a product manager, without notes, why the EU failover plan is slower than the US one and why that is the correct choice.

<details>
<summary>Model answer</summary>

The US can fail over to any nearby region because the data is allowed to live in any of them. The EU cannot: personal data has to stay within the EU, so the only legal targets are the EU regions. If both EU regions are down, the honest options are to wait, or to run in a degraded read-only mode, rather than move the data to the US and break the law. That makes the recovery slower, and we accept it because a compliance breach is more expensive than an outage — it is reportable, it can carry a large fine, and it cannot be undone once the data has been processed abroad. The plan is designed around that constraint rather than around the shortest recovery time.

</details>

### Confidence Check

- [ ] 1 — I recognize the topologies
- [ ] 2 — I can explain RPO and RTO
- [ ] 3 — I can choose a topology for a data class
- [ ] 4 — I can defend the residency constraint
- [ ] 5 — I can handle the 10× bottleneck

---

## FAANG Interview Application

**Likely questions:**
- "How would you design a globally distributed service with low latency for all regions?"
- "What is RPO vs RTO? How do you minimize each?"
- "How does DynamoDB Global Tables work? What are the trade-offs?"
- "How do you handle GDPR data residency in a multi-region architecture?"
- "A user posts a tweet — their follower in the EU should see it with low latency. Walk me through the design."

**What interviewers evaluate:**
- Do you understand the CAP trade-off in multi-region context? (partition between regions is the 'P' in CAP)
- Can you articulate RPO vs RTO and how deployment topology affects each?
- Do you know about replication lag and how it affects consistency guarantees?
- Can you reason about data residency constraints (GDPR) and how they impact architecture?

**Principal-level signal:**
> "Multi-region is not a single pattern — it's a spectrum of trade-offs. At one extreme, synchronous multi-region consensus (Spanner) gives external consistency at ~14ms commit latency. At the other, active-active LWW gives low latency but silent data loss on conflict. The right answer depends on your data type: financial records need consensus; shopping carts can use CRDTs; social feeds can tolerate eventual consistency. For GDPR, the cleanest architecture is routing each user's writes to their home region's master — all EU data stays in EU, all writes to US data stay in US. The complexity is in the routing layer and in cross-region reads, not in conflict resolution. I'd start with active-passive, measure the actual latency impact, and only add active-active complexity if the business requirement genuinely demands it."
