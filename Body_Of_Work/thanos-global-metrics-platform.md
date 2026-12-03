# Building a Global Metrics Platform on Thanos: Vision, Architecture and Phased Rollout

**Domain:** Platform Engineering / Observability
**Pattern:** Global query view over federated Prometheus + object-storage long-term retention
**Stack:** Prometheus, Thanos (Sidecar, Querier, Query Frontend, Store Gateway, Compactor, Ruler, Receive), S3, Memcached, Grafana, Kubernetes (EKS)
**My role:** `[CONFIRM: e.g. "Principal engineer and technical owner of the metrics platform. I wrote the vision, designed the architecture, led a team of N across platform + SRE, and drove adoption across M product teams."]`
**Problem solved:** Per-cluster Prometheus gave no global view, lost data whenever a replica restarted, held only ~15 days of history, and could not scale without each team running its own monitoring stack.

> **How to read this doc.** Architecture and Thanos mechanics are accurate to how Thanos works. Scale figures, dates and team sizes are marked `[CONFIRM]` where only you know the real values; the defaults shown are realistic placeholders sized for a mid-to-large platform. Replace them before you use this in an interview.

---

## 1. Problem statement

### What we had
```
Cluster A ─► Prometheus (single replica, 15d local disk) ─► Grafana A
Cluster B ─► Prometheus (single replica, 15d local disk) ─► Grafana B
...
Cluster N ─► Prometheus (single replica, 15d local disk) ─► Grafana N
```
`[CONFIRM: number of clusters/regions, e.g. 40 Kubernetes clusters across 4 regions, ~30 product teams]`

### Pain points
1. **No global view.** "What is checkout's error rate across all regions?" meant opening N Grafanas or hand-federating. Cross-cluster SLOs were impossible.
2. **Data loss on restart and no HA.** A Prometheus pod reschedule or OOM created gaps. Running two replicas doubled the data but gave no way to merge them at query time.
3. **Short retention.** ~15 days of local disk. Capacity planning, quarter-over-quarter SLO reporting and post-incident trend analysis needed months to years.
4. **Vertical scaling wall.** The largest Prometheus held `[CONFIRM: ~8M]` active series and needed `[CONFIRM: 64–128 GB]` RAM; OOM-kills during cardinality spikes took monitoring down exactly when it was needed.
5. **Every team ran its own stack.** Duplicated toil, inconsistent alerting, no cost visibility.
6. **Vendor option was expensive.** `[CONFIRM: if you priced a SaaS or managed alternative, give the figure, e.g. "Datadog quote of $X/year at our series count"]`

---

## 2. Vision (what I owned)

I wrote a `[CONFIRM: 2–3]`-year vision document before any design work. Its job was to get leadership and product teams to agree on *where we were going* so that each phase could be approved on its own merit.

**Vision statement:** *"Any engineer can ask any question about any service's metrics, across every cluster and region, over any time range up to 2 years, in under 5 seconds, without running monitoring infrastructure themselves."*

**Principles (the decisions they unlocked):**
| Principle | What it ruled in / out |
|---|---|
| Prometheus stays the collection standard | No agent rewrite for teams; PromQL skills and alerts carry over |
| Object storage is the source of truth for history | Cheap, durable (11 9s), decouples retention from compute |
| Platform, not project: self-serve onboarding | Teams get a namespace + label convention, not a ticket queue |
| Fail independently | A query-path outage must never stop ingestion or alerting |
| Cost is a first-class metric | Per-team series counts and cost shown back to owners |

**North-star metrics:** global query p95 latency, % of teams onboarded, data completeness (gaps per 1M samples), cost per million active series, MTTD for incidents.

**Why this mattered at principal scope:** the hard part was not Thanos. It was moving `[CONFIRM: ~30]` teams from "my Prometheus" to "the platform" without a mandate, and sequencing the work so each phase paid for itself.

---

## 3. Capacity estimation

`[CONFIRM all inputs; the method is what interviewers probe]`

| Input | Value |
|---|---|
| Active series (global) | 30M |
| Scrape interval | 30s (15s for critical services) |
| Ingest rate | 30M / 30s ≈ **1M samples/s** |
| Bytes per sample in TSDB (compressed) | ~1.3–2 bytes |

**Storage**
- Raw: 1M samples/s × 86,400 s × 1.5 B ≈ **130 GB/day** → 30 days raw ≈ 3.9 TB.
- 5-minute downsampled: about 1/10 of raw for the long-term tier (downsampled blocks keep count/sum/min/max/counter aggregates, so the reduction is less than the sample-count ratio). 1 year ≈ 4.7 TB.
- 1-hour downsampled: 2 years ≈ under 1 TB.
- **Total object storage ≈ 10 TB** → at ~$23/TB-month on S3 Standard, **~$230/month**. Storage is not the cost driver; queries and memory are.

**Memory (ingestion)**
- Prometheus needs roughly 3–4 KB of RAM per active series in the head block. 30M series → ~100 GB across all replicas ×2 for HA ≈ **200 GB** of Prometheus RAM fleet-wide, spread over N clusters.

**Query**
- `[CONFIRM: e.g. 300 Grafana users, 2K dashboards, ~50 queries/s peak, plus ~5K recording/alerting rules evaluated every 30–60s]`.

---

## 4. High-level architecture

```mermaid
flowchart TB
    subgraph Cluster["Each Kubernetes cluster (×N)"]
        P1[Prometheus replica A] --- S1[Thanos Sidecar]
        P2[Prometheus replica B] --- S2[Thanos Sidecar]
    end
    subgraph Edge["Remote / edge clusters"]
        PE[Prometheus agent mode] -->|remote_write| RCV[Thanos Receive<br/>hashring, RF=3]
    end
    S1 -->|upload 2h blocks| OBJ[(S3 bucket<br/>TSDB blocks)]
    S2 -->|upload 2h blocks| OBJ
    RCV -->|upload blocks| OBJ
    OBJ --> SG[Store Gateway<br/>sharded by time + hash]
    OBJ <--> CMP[Compactor<br/>compaction + downsampling + retention]
    G[Grafana] --> QF[Query Frontend<br/>split by day, results cache]
    QF --> MC[(Memcached)]
    QF --> Q[Querier<br/>fan-out + dedup on replica label]
    Q -->|StoreAPI: recent data| S1
    Q -->|StoreAPI| S2
    Q -->|StoreAPI| RCV
    Q -->|StoreAPI: history| SG
    R[Thanos Ruler / Prometheus rules] --> Q
    R --> AM[Alertmanager]
```

### Components and responsibilities
| Component | Role | Key setting |
|---|---|---|
| **Prometheus ×2 per cluster** | Scrape and hold the last ~2h in memory/local disk; local alerting | Identical config; `external_labels: {cluster, replica}`; block duration fixed at 2h so Sidecar can upload |
| **Sidecar** | Uploads each completed 2h block to S3; serves recent data to Querier over StoreAPI | One per Prometheus pod |
| **Querier** | Fans a PromQL query out to all StoreAPI endpoints and merges results; **deduplicates HA pairs** using the `replica` label | `--query.replica-label=replica` |
| **Query Frontend** | Splits long-range queries into 24h chunks run in parallel, caches results in Memcached, retries | Split by 24h; results cache |
| **Store Gateway** | Serves historical blocks from S3; caches index headers and chunks | Sharded by time range and by block hash so each gateway holds a bounded index |
| **Compactor** | Merges 2h blocks into larger ones, vertical-compacts HA duplicates, downsamples, applies retention | **Exactly one per bucket** (or per shard); retention raw 30d / 5m 1y / 1h 2y `[CONFIRM]` |
| **Ruler** | Global recording and alerting rules that need cross-cluster data | Local rules stay in Prometheus for resilience |
| **Receive** | Ingest path for clusters where a sidecar can't reach S3 or that can't run a full Prometheus | Hashring by tenant, replication factor 3 |

### Data flow
- **Write:** Prometheus scrapes → local TSDB → every 2h Sidecar uploads the block to S3. Receive takes `remote_write` from edge clusters and does the same.
- **Read (recent, < 2–3h):** Querier → Sidecars / Receive.
- **Read (history):** Querier → Store Gateway → S3, using downsampled blocks automatically for long ranges.
- **Dedup:** two replicas produce two copies of each series; the Querier merges them on read, and the Compactor's vertical compaction merges them on disk so long-term storage holds one copy.

---

## 5. Key architecture decisions (ADRs)

### ADR 1: Thanos over Cortex/Mimir, VictoriaMetrics and managed services
| Option | For | Against | Verdict |
|---|---|---|---|
| **Thanos (sidecar mode)** | Keeps each cluster's Prometheus and alerting intact; incremental adoption cluster by cluster; S3-native | More moving parts on the query path; recent data depends on sidecars being reachable | **Chosen** |
| Cortex / Grafana Mimir | Strong multi-tenancy, central ingest | Requires moving every cluster to remote_write on day one; a central ingest outage stops all metrics | Rejected for phase 1; Receive gives us the same model where needed |
| VictoriaMetrics | Very efficient storage and RAM | `[CONFIRM: your real reason, e.g. smaller community at the time, team familiarity, licensing concerns on clustering features]` | Rejected |
| Managed (AMP / Grafana Cloud / Datadog) | No ops | `[CONFIRM: cost at 30M series, data residency, or query-latency reasons]` | Rejected |

**The deciding argument:** sidecar mode let us **adopt incrementally without a cutover**. Each cluster joined the global view by adding a sidecar; no team had to change how it collected metrics. That turned a risky platform migration into a series of low-risk additions.

### ADR 2: Sidecar for owned clusters, Receive only for edge
Sidecar keeps ingestion and alerting local, so a central outage cannot blind a cluster. Receive is used only where the cluster cannot push blocks to S3 or cannot run a stateful Prometheus.
**Trade-off:** two ingest paths to operate. Accepted, because it is the price of not centralising failure.

### ADR 3: Keep alerting local, use Ruler only for global rules
Most alerts evaluate in the cluster's own Prometheus. Only cross-cluster rules (global SLO burn rates) run in the Ruler.
**Why:** alerting must keep working when the global query path is degraded. That's the "fail independently" principle.

### ADR 4: Downsampling and retention tiers
Raw 30 days, 5-minute resolution 1 year, 1-hour resolution 2 years `[CONFIRM]`.
**Why:** a 1-year query over raw data reads ~40× more chunks than necessary; downsampling makes long-range dashboards fast and cheap.
**Trade-off:** spikes shorter than 5 minutes are not visible in old data. That's acceptable for capacity planning, not for forensics, so forensics needs to happen within 30 days.

### ADR 5: Query Frontend + caching before scaling Store Gateways
Most expensive queries were repeated dashboard loads over the same ranges. Splitting by day and caching results cut load more cheaply than adding gateways.

---

## 6. Product phases and rollout

Each phase had its own success metric and could stand alone if funding stopped. That's how I got each phase approved.

```mermaid
gantt
    dateFormat  YYYY-MM
    title Metrics platform rollout [CONFIRM dates]
    section Phase 0
    Discovery + vision + RFC          :p0, 2024-01, 2M
    section Phase 1
    HA Prometheus + global query view :p1, after p0, 3M
    section Phase 2
    Long-term storage on S3           :p2, after p1, 3M
    section Phase 3
    Query performance + scale         :p3, after p2, 3M
    section Phase 4
    Self-serve, multi-tenancy, Receive :p4, after p3, 4M
    section Phase 5
    Cost governance + SLO platform    :p5, after p4, 4M
```

| Phase | Scope | Exit criteria | Risk managed |
|---|---|---|---|
| **0. Discovery** | Interviews with `[CONFIRM: N]` teams, inventory of every Prometheus, vision doc, RFC, build-vs-buy | Leadership sign-off; 2 pilot teams committed | Building the wrong thing |
| **1. Global view** | HA pairs + Sidecar + Querier in 2 pilot clusters, then all clusters; Grafana global datasource | Cross-cluster query works; zero gaps during pod restarts in pilot clusters | Querier load on sidecars; dedup correctness |
| **2. Long-term storage** | Block upload to S3, Store Gateway, Compactor with retention | 90 days of history queryable; compactor halts = 0 | Compactor overlap/halts; S3 cost surprises |
| **3. Performance** | Query Frontend, Memcached, Store Gateway sharding, index-header lazy loading | p95 global query < 5s for 7-day range `[CONFIRM]` | Store Gateway OOM on large indexes |
| **4. Self-serve platform** | Onboarding via Helm/GitOps template, label conventions, per-tenant limits, Receive for edge | `[CONFIRM: % of teams]` onboarded without platform tickets | Noisy tenants; cardinality explosions |
| **5. Governance + SLOs** | Per-team series and cost dashboards, cardinality limits, global SLO burn-rate alerts via Ruler | Cost per 1M series down `[CONFIRM: X%]`; SLOs for top `[CONFIRM: N]` services | Teams resisting limits |

**Adoption tactics (influence without authority):**
- Pilot with two teams that had the worst pain, and publish their before/after.
- Make the platform the path of least resistance: a GitOps template that gives a team HA Prometheus and global query in one PR.
- Keep the old per-cluster Grafana working during migration. No forced cutover.
- `[CONFIRM: any mandate you eventually got, e.g. "new clusters must onboard", and how you earned it]`

---

## 7. Failure modes and how the design handles them

| Failure | Impact | Mitigation |
|---|---|---|
| One Prometheus replica down | None for queries | Querier dedups across the pair; the other replica has the data |
| Sidecar can't reach S3 | Upload backlog; local disk fills | Alert on `thanos_shipper_upload_failures_total`; local retention buffer `[CONFIRM: e.g. 6h]` |
| Compactor halts (overlapping blocks) | Downsampling and retention stop; S3 grows | Alert on `thanos_compact_halted`; runbook to inspect with `thanos tools bucket`; never run two compactors on one bucket |
| Store Gateway OOM on a huge index | Historical queries fail | Shard by time and hash; lazy index-header loading; memory limits per gateway |
| Expensive query (high cardinality × long range) | Querier/Store OOM, slows everyone | Query Frontend splitting + limits on series/samples per query; per-tenant concurrency |
| Cardinality explosion from one deploy | Prometheus OOM in that cluster | Per-scrape `sample_limit`; label drop rules; alert on series growth rate |
| Global query path outage | Dashboards degraded | Local Prometheus alerting unaffected (ADR 3) |

**CAP position:** the query path favours **availability**. It returns partial results with a warning when one store is unreachable, rather than failing the dashboard. Alerting favours **local correctness**: it evaluates on data the cluster owns.

---

## 8. Results

`[CONFIRM every number; delete any you can't stand behind]`

| Dimension | Before | After |
|---|---|---|
| Retention | ~15 days | 2 years (tiered) |
| Global, cross-cluster queries | Not possible | p95 < 5s for 7-day range |
| Data gaps from restarts | Frequent | ~0 (HA + dedup) |
| Teams running their own monitoring stack | ~30 | 0, on the shared platform |
| Time to onboard a cluster | Days of ops work | 1 PR via GitOps template |
| Monitoring infra cost | `[CONFIRM]` | `[CONFIRM]` |
| MTTD on cross-region incidents | `[CONFIRM]` | `[CONFIRM]` |

---

## 9. What I'd do differently
`[CONFIRM or replace with your real lessons]`
- Introduce per-team cardinality budgets in phase 1, not phase 5. Retrofitting limits onto teams that already had freedom was the hardest conversation of the project.
- Invest in Query Frontend caching earlier. Most "we need more gateways" incidents were repeated dashboard loads.
- With today's options, I'd re-evaluate a remote_write-first design (Receive or Mimir) for new clusters, since agent-mode Prometheus has matured.

---

## 10. Interview angles

**"Walk me through the architecture."**
> Each cluster keeps its own HA Prometheus pair, so collection and alerting stay local and survive anything central. A Thanos Sidecar ships every 2-hour block to S3, which becomes the source of truth for history. Queries go Grafana → Query Frontend, which splits and caches → Querier, which fans out to sidecars for recent data and Store Gateways for history, and dedups the HA pairs on the replica label. A single Compactor per bucket merges, deduplicates and downsamples blocks so long-range queries stay fast.

**"Why did this need a principal engineer?"**
> The technology was well understood. The hard part was moving about 30 teams from owning their monitoring to depending on a platform, without a mandate. I wrote the vision first so we agreed on the destination, then sliced the rollout so every phase delivered value on its own. The global view came first because it was the pain everyone felt. Governance came last, after teams trusted the platform.

**"What was the biggest technical risk?"**
> The Compactor. It's a singleton per bucket. If it halts on overlapping blocks, nothing alerts you by default, and retention and downsampling silently stop while S3 grows. We alerted on the halted metric from day one and wrote the runbook before we needed it.

**"How would this change at 10× scale?"**
> Shard the bucket by tenant or region, with a compactor per shard. Move edge and new clusters to remote_write into Receive, or evaluate Mimir. Add query sharding in the frontend and hard per-tenant limits. At that point cardinality governance is a product, not a config file.

---

## Related
- [`cloudwatch-to-opentelemetry-migration.md`](cloudwatch-to-opentelemetry-migration.md): the instrumentation and collection side of the same observability story `[CONFIRM: same company/programme?]`
- [`../Architecture/decisions/adr-observability-stack-selection.md`](../Architecture/decisions/adr-observability-stack-selection.md)
- [`../Leadership/my-stories/03-thanos-metrics-platform-vision.md`](../Leadership/my-stories/03-thanos-metrics-platform-vision.md): the interview story built from this project
