# ADR Supersession, Worked: One Redis Cluster to Three

> **An ADR that is never superseded is either trivial or unread.** Decisions expire. The record of *why* it expired is the most valuable artifact the process produces.

**What this is:** a teaching pair. ADR-007 and ADR-008 are written for a fictional company, clearly labelled, to demonstrate the supersession mechanics. They are not records of a specific employer.

---

## Why a Superseded Example

Most ADR guides show a decision being made. Almost none show one being **retired**, which is the harder skill:

| Skill | A fresh ADR tests it | A superseded ADR tests it |
|---|---|---|
| State the forces | Yes | Yes |
| Name the rejected options | Yes | Yes |
| Predict the reversal condition | Weakly | **Directly** — it either fired or it did not |
| Change your mind with evidence | No | **Yes** |
| Keep the audit trail readable | No | **Yes** |

A superseded ADR is the only artifact that proves the team's reversal conditions are real rather than decorative.

---

## The Evolution in One Screen

```mermaid
flowchart LR
    A[ADR-007<br/>one shared Redis<br/>cost consolidation] --> B{Reversal<br/>condition met?}
    B -->|cache key explosion<br/>evicted sessions| C[ADR-008<br/>three clusters<br/>by failure domain]
    C --> D[ADR-007 status:<br/>Superseded]
    C --> E[Keep ADR-007<br/>as history]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class A client
    class B storage
    class C,D write
    class E read
```

**What to notice:** ADR-007 is not deleted or edited. Its status changes, and ADR-008 links back to it. A reader in two years can see both the original reasoning and the evidence that retired it.

---

## ADR-007 (Superseded)

**Title**: Consolidate sessions, cache, and rate limiting onto one Redis cluster
**Status**: Superseded by [ADR-008](#adr-008-accepted)
**Date**: 2024-03-12
**Deciders**: [Principal Engineer], [Platform Lead]

### Context

The platform ran three Redis deployments:

| Use case | Cluster | Memory | Ops/s peak | Owner |
|---|---|---:|---:|---|
| Sessions | 4 shards | 60 GB | 120K | Identity team |
| Cache | 8 shards | 160 GB | 700K | Platform team |
| Rate limiting | 2 shards | 20 GB | 80K | Edge team |

Three clusters meant three upgrade windows, three sets of dashboards, and three on-call handoffs. The cost was $18K/month, and roughly 30% of that was replicated headroom in each cluster.

### Decision

Consolidate onto one 12-shard cluster with logical key prefixes (`sess:`, `cache:`, `rl:`), separate ACL users, and per-prefix memory alerts.

**Expected benefits:** one upgrade path, one dashboard, 30% lower cost by sharing headroom, simpler capacity planning.

### Alternatives Considered

| Option | Why rejected |
|---|---|
| Keep three clusters | Operational overhead accepted as permanent |
| Two clusters (sessions separate) | Did not capture the full cost saving |
| Managed Redis per use case | Higher unit cost; same operational count |
| Move sessions to the database | Latency and write load on the primary |

### Consequences

**Positive:** cost fell from $18K to $12.6K per month; one upgrade window; one dashboard.

**Negative:** a single cluster is a single failure domain. A memory event in any use case can affect the others. The team accepted this because "Redis is stable and the cluster has 30% headroom".

**Reversal condition:** if a single failure affects more than one use case, split by failure domain.

### What Happened

| Date | Event |
|---|---|
| 2024-04 | Cluster live; cost down 30% |
| 2024-09 | A cache key schema change created 40M unique keys in one hour |
| 2024-09 | Memory hit 92%; Redis began evicting `allkeys-lru` |
| 2024-09 | Session keys were evicted; 8% of users were logged out |
| 2024-09 | Rate-limit keys were evicted; limits failed open for 11 minutes |
| 2024-10 | Incident review: the blast radius was the design, not the bug |

The reversal condition had fired. One failure affected all three use cases.

---

## ADR-008 (Accepted)

**Title**: Split Redis into three failure domains and make eviction policy per-domain
**Status**: Accepted; supersedes [ADR-007](#adr-007-superseded)
**Date**: 2024-10-08
**Deciders**: [Principal Engineer], [Platform Lead], [VP Engineering]

### Context

The September incident showed that sharing a cluster shares a fate. The cache workload is bursty, unbounded in key space, and safe to evict. Sessions are small, bounded, and must not be evicted. Rate limits are tiny and must not fail open. These are three different availability requirements on one memory budget.

The cost argument for consolidation was real: $5.4K/month saved. The incident cost was larger: 8% of users logged out, 11 minutes of unenforced rate limits, and an estimated $40K in support and lost conversion.

### Decision

Split into three clusters by **failure domain**, not by team:

| Cluster | Shards | Memory | Eviction | Availability target |
|---|---:|---:|---|---|
| Sessions | 6 | 60 GB | `noeviction`, error on write | 99.99% |
| Cache | 6 | 160 GB | `allkeys-lru` | 99.9%, stale is acceptable |
| Rate limits | 3 | 20 GB | `noeviction`, fail closed | 99.99% |

Key rules:

1. **No cross-domain keys.** A service may use more than one cluster, but a key belongs to exactly one domain.
2. **Eviction policy is part of the contract.** A cache client must handle a miss; a session client must treat an eviction error as a hard failure.
3. **Separate ACL users and prefixes per domain**, so a code change cannot write to the wrong cluster by accident.
4. **Per-domain dashboards and alerts.** Memory, evictions, and latency are reported by domain, not by cluster alone.

### Alternatives Considered

| Option | Assessment |
|---|---|
| **Keep one cluster, fix the key schema** | Addresses this bug, not the shared fate. The next unbounded key space repeats it |
| **Two clusters (sessions separate)** | Cheaper, but leaves cache and rate limits sharing a fate; rate limits failing open is the worse outcome |
| **Per-team clusters** | Too many domains; the failure boundaries are use cases, not teams |
| **Managed Redis per domain** | Higher cost; revisit if the operational load grows |

### Consequences

**Positive:** a cache event can no longer evict sessions or disable rate limits. The failure domain matches the availability requirement.

**Negative:** cost rises from $12.6K to $14.9K per month (+18%). Three upgrade windows return, mitigated by a shared runbook and a single Terraform module. Capacity headroom is no longer shared, so each domain needs its own buffer.

**Accepted cost:** $2.3K/month for a bounded blast radius. The incident cost was roughly 17 months of that difference.

### Migration

| Step | Action | Rollback |
|---|---|---|
| 1 | Create the sessions cluster; dual-write sessions | Point reads back to the shared cluster |
| 2 | Migrate sessions; verify login rate | Dual-write still active |
| 3 | Create the rate-limit cluster; dual-write counters | Feature flag to the old keys |
| 4 | Migrate rate limits; verify enforcement | Flag |
| 5 | Remove the shared cluster's session and rate-limit keys | Restore from backup if needed |
| 6 | Rename the shared cluster to `cache` | None needed |

### Reversal Condition

Revisit the split if the operational overhead of three clusters exceeds the measured cost of a cross-domain incident for two consecutive quarters. Do **not** revisit it to save hosting cost alone; the September incident priced the blast radius.

---

## What the Pair Teaches

| Lesson | Where it appears |
|---|---|
| **A reversal condition must be observable** | ADR-007 said "if one failure affects multiple use cases"; the incident made that measurable |
| **Cost consolidation hides a shared fate** | The 30% saving was real; so was the blast radius |
| **Keep the old ADR** | ADR-008 links to ADR-007 rather than rewriting it |
| **Price the incident against the saving** | $5.4K/month saved; ~$40K incident; $2.3K/month to bound it |
| **Split by failure domain, not by team** | Three clusters map to three availability requirements |
| **Make the boundary enforceable** | Separate ACL users and prefixes, not a naming convention |
| **Status is a field, not a deletion** | `Superseded by ADR-008` preserves the trail |

---

## The Supersession Checklist

- [ ] The old ADR's status is changed to `Superseded by ADR-NNN`, with a link.
- [ ] The new ADR cites the old one and summarises what changed.
- [ ] The new ADR names the evidence: an incident, a metric, a cost, a scale change.
- [ ] The old ADR is not edited beyond its status and a one-line note.
- [ ] The new ADR states its own reversal condition.
- [ ] The index lists both, with the status visible.
- [ ] Any runbook or diagram that cited the old decision is updated.
- [ ] The migration has a rollback per step.

---

## Review Questions

<details>
<summary>Why not edit ADR-007 to describe the new design?</summary>

Because the value of an ADR is the record of what was believed and why. Editing it destroys the evidence that the team predicted a reversal condition and acted on it. A reader in two years cannot tell whether the original reasoning was sound or rewritten with hindsight. Supersession keeps both the belief and the correction.

</details>

<details>
<summary>Was ADR-007 a bad decision?</summary>

No. It was correct for the information available: three clusters had real operational cost, and the shared cluster delivered a 30% saving for six months. The mistake was not the consolidation; it was treating "Redis is stable" as a reason the failure domains did not matter. ADR-008 fixes the assumption, not the arithmetic.

</details>

<details>
<summary>Why three clusters rather than two?</summary>

Because the three use cases have three different failure requirements: sessions must not be evicted, rate limits must not fail open, and cache can be lost. Two clusters would leave two of those sharing a fate. The boundary follows the requirement, not the headcount.

</details>

<details>
<summary>What would make you consolidate again?</summary>

Only if the operational overhead of three clusters exceeded the measured cost of cross-domain incidents for two consecutive quarters, and the eviction policies could be made safe within one memory budget. Saving hosting cost alone is not a reason; the incident already priced the blast radius.

</details>

---

## Related

- [ADR index](README.md) — the full set and reading order
- [ADR review and socialisation](adr-review-and-socialisation.md) — how a supersession is reviewed
- [ADR-006: AI platform](adr-006-ai-platform-gateway-vector-store-eval.md) — a live proposal with reversal conditions
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — the incident patterns this pair illustrates
- [Service consolidation](../microservices/service-consolidation.md) — the same cost-versus-boundary trade in services
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks "what would reverse this?"

---

*Teaching artifact. The company, incident, and figures are illustrative; the supersession mechanics are the transferable part.*
