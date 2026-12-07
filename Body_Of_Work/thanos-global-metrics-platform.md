# Case Study: A Global Metrics Platform on Thanos

> **Forty clusters. Thirty teams. One question nobody could answer: "What is checkout doing across every region right now?"**
>
> The answer was not a database. It was an organisational change disguised as an architecture change.

**Scale:** 40 clusters · 30M active series · 1M samples/s · 30 teams<br>
**Target:** Principal Engineer — platform vision, technical deep dive, influence without authority<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Prometheus and pull-based metrics](../technologies/README.md) · [Architecture review playbook](../Architecture/architecture-review-playbook.md) · [Case-study playbook](case-study-playbook.md)

> [!NOTE]
> **How to read the numbers.** Every figure here is a **stated assumption** sized for a 40-cluster, 30-team platform, not a claim about a specific employer. The parameter block in [Level 1](#level-1--the-math-and-the-choices) lists all twelve inputs. Change them and re-run the derivations; the conclusions follow from the arithmetic, not from the values. What is not adjustable is the mechanism — sidecar block upload, querier fan-out, singleton compactor — because that is how Thanos actually works.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [the five numbers](#the-five-numbers-that-matter) | Why the architecture was the easy half |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-math-and-the-choices) + [Level 2](#level-2--the-design) | The capacity math and the write/read paths |
| **🧠 45 minutes** | Everything + [Level 3](#level-3--the-deep-dives) | The singleton compactor, dedup, cardinality economics, and the adoption problem |

### Your Progress

- [ ] 30-second version
- [ ] Big picture and one traced query
- [ ] Level 1 — capacity math and the key choice
- [ ] Level 2 — write path, read path, rollout
- [ ] Level 3 — compactor, dedup, cardinality, influence
- [ ] Failure modes and 10× scale
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Forty Kubernetes clusters each ran their own Prometheus with 15 days of local disk. There was no way to ask a question across regions, a pod restart punched a hole in the data, and every team maintained its own stack. The vendor alternative priced per series, and the series count was growing faster than headcount.

**Solution.** Keep Prometheus as the local collector and alerting engine, but make S3 the source of truth for history. A Thanos sidecar uploads each completed 2-hour block. Queriers fan out to sidecars for recent data and to store gateways for history, deduplicating HA pairs on a replica label. One compactor per bucket merges blocks, downsamples, and enforces retention.

**Hardest part.** Not Thanos. The hard part was moving 30 teams from "my Prometheus" to "the platform" without a mandate. That required a mode of adoption that needed no cutover — hence the sidecar.

**One sentence.** *Make joining the platform an additive change, and the org problem dissolves into a pull request.*

> [!IMPORTANT]
> The decision that unlocked everything was **adoption by addition, not migration**. Sidecar mode meant a cluster gained the global view by deploying one container alongside an existing Prometheus. No team rewrote instrumentation, no team changed its alerting, no team faced a cutover. Every other design choice — two ingest paths, local alerting, per-cluster retention buffers — follows from paying that price.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Active series | **30M** | 1M samples/s; the number that decides RAM, not disk |
| Storage | **130 GB/day, ~10 TB total** | **$230/month** on S3 — storage is not the cost driver |
| Query load from rules | **83/s vs 50/s from humans** | Recording rules, not dashboards, dominate query capacity |
| Compactors per bucket | **1** | A silent singleton: if it halts, nothing alerts by default |
| Rollout | **19 months, 5 phases, 30 teams** | Longer than any single engineer's patience; each phase had to stand alone |

---

## The Big Picture

```mermaid
flowchart LR
    P[Prometheus pair<br/>per cluster] -->|every 2h block| S[Sidecar]
    S -->|uploads ~270 MB| O[(S3 blocks)]
    O -->|reads history| G[Store Gateway]
    S -->|recent ~3h| Q[Querier]
    G --> Q
    Q --> F[Query Frontend<br/>split + cache]
    F --> D[Grafana]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class D client
    class P,S write
    class O storage
    class G,Q,F read
```

**What to notice:** there is no central ingest tier in the happy path. Data flows from each cluster straight to object storage, and the query tier is stateless. The only always-on stateful services are S3 and the compactor. That is why a query-tier outage cannot blind a cluster.

### Follow One Query

A Grafana panel: `rate(http_requests_total{service="checkout",code=~"5.."}[5m])` over 7 days.

| t (ms) | What happens | Cost |
|---:|---|---|
| 0 | Grafana sends the query to the Query Frontend | 1 HTTP call |
| 4 | Frontend splits the 7-day range into 7 × 24h chunks | 7 subqueries |
| 6 | Results cache: 2 of 7 chunks hit, 5 miss | 5 remain |
| 8 | Each chunk is dispatched to a querier | 5 RPCs |
| 14 | Each querier fans out to 40 sidecars and 4 store gateways | 220 StoreAPI calls |
| 62 | Store gateway resolves the series against cached index headers | 12 blocks across 2 shards |
| 310 | Chunks fetched from S3 for the downsampled tier | **~60 KB total** |
| 900 | Queriers merge, deduplicate on `replica`, return partial results if a store timed out | 5 merges |
| 1,180 | Frontend assembles the 7 chunks and caches the result | 1 cache write |
| 1,205 | Grafana renders | — |

> [!TIP]
> Read the last two columns together. The query pulls **60 KB** and takes **1.2 seconds**. The time is not I/O; it is 220 fan-out RPCs and their tail latencies. Any optimisation that does not reduce the number of calls, or the tail of those calls, buys almost nothing.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Adoption without a cutover** | Mandate a migration to a central system | Sidecar mode: a cluster joins by adding one container, and can leave the same way |
| 2 | **The compactor is a silent singleton** | Run it, monitor the pod's CPU | Alert on `thanos_compact_halted` from day one; one compactor per bucket, enforced by policy |
| 3 | **Cardinality has no owner** | Add limits in the final phase | Per-team series budgets in phase 1, with cost shown back to the team that created the series |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can hold an architecture and an adoption strategy in the same head. Candidates who present only the diagram miss the actual principal work; candidates who present only the org story cannot defend the design. The strong answer moves between them, and names the coupling: *sidecar mode existed because adoption had to be additive.*

### Checkpoint 1 — The Shape

<details>
<summary>Why does the query tier hold no state?</summary>

Because both data sources are addressable by the querier at query time: sidecars proxy their local Prometheus, and store gateways read S3. A querier can be killed and replaced mid-query with no data loss and no rebalancing. Statelessness is what makes the query path cheap to scale and safe to deploy.

</details>

<details>
<summary>Why is S3 the source of truth rather than Prometheus local disk?</summary>

Because local disk retention couples history to a pod's lifetime and to a node's volume. S3 decouples retention from compute: the same block is readable by any number of store gateways, survives cluster deletion, and costs $23/TB-month instead of the price of provisioned SSD. Prometheus remains the source of truth only for the last 2 hours, which is exactly the window the sidecar has not yet uploaded.

</details>

<details>
<summary>What breaks if the compactor is down for a week?</summary>

Nothing user-visible at first. New blocks still upload and remain queryable; only compaction, downsampling, and retention stop. The damage is delayed and financial: S3 grows because retention is not enforced, long-range queries get slower because they read raw instead of downsampled blocks, and when the compactor restarts it faces a week of backlog and may halt on overlapping blocks. That is why the alert exists and why the runbook was written before it was needed.

</details>

---

## Level 1 — The Math and the Choices

> 🧮 **Goal:** Size the system, then find the one number that actually constrains the design.

### 1.1 The Starting Position

Each cluster ran one Prometheus on a node-local volume.

| Property | Value | Consequence |
|---|---|---|
| Retention | 15 days | No quarter-over-quarter comparison, no capacity planning |
| Replicas | 1 | A pod reschedule creates a data gap |
| Query scope | One cluster | Cross-region questions required opening N Grafanas |
| Largest instance | 8M active series, 64–128 GB RAM | OOM-killed during cardinality spikes — monitoring died when it was needed |
| Ownership | Per team | 30 stacks, 30 configs, no cost visibility |

**The failure that forced the project:** a cardinality spike in one team's deployment pushed the largest Prometheus past its memory limit, and it was OOM-killed during the incident it was supposed to observe. Monitoring that fails during an incident is not monitoring; it is a second outage.

### 1.2 The Parameter Block

Change these twelve numbers and re-run the derivations. The method is the reusable artifact.

| # | Parameter | Illustrative value | Drives |
|---|---|---|---|
| A1 | Kubernetes clusters | 40 across 4 regions | Series per cluster, sidecar count |
| A2 | Product teams | 30 | Adoption timeline, budget ownership |
| A3 | Active series, global | 30M | Ingest rate, Prometheus RAM |
| A4 | Scrape interval | 30s (15s for critical services) | Samples per second |
| A5 | Compressed bytes per sample | 1.5 B | Storage per day |
| A6 | Prometheus RAM per active series | 3.5 KB | Prometheus fleet size |
| A7 | Grafana users / dashboards | 300 / 2,000 | Human query load |
| A8 | Recording + alerting rules | 5,000, evaluated every 60s | Rule query load |
| A9 | Raw retention | 30 days | Raw storage |
| A10 | Downsample tiers | 5m × 1 year, 1h × 2 years | Long-term storage |
| A11 | S3 Standard price | $23/TB-month | Storage cost |
| A12 | Query Frontend split | 24-hour chunks | Fan-out per query |

### 1.3 The Arithmetic

```text
INGEST
  Series / interval          = 30M / 30 s          = 1.0M samples/s
  Per cluster                = 30M / 40            = 750K series
  Bytes per day              = 1.0M × 86,400 × 1.5 = 130 GB/day
  Per 2-hour block, per cluster = 25K samples/s × 7,200 s × 1.5 B ≈ 270 MB
  Cross-check                = 40 × 12 × 270 MB    = 130 GB/day

STORAGE
  Raw 30 days                = 130 GB × 30         = 3.9 TB
  5m tier, 1 year            = 130 GB × 365 / 10   = 4.75 TB
  1h tier, 2 years           = 130 GB × 730 / 100  = 0.95 TB
  Total                                             = 9.6 TB ≈ 10 TB
  Cost                       = 10 TB × $23         = $230/month

MEMORY
  Head block                 = 30M × 3.5 KB       = 105 GB per replica set
  With HA pairs              = 105 × 2            = 210 GB fleet-wide
  Per cluster, average       = 750K × 3.5 KB      = 2.6 GB (largest: 8M → 28 GB)

QUERY
  Human load                 = 50 queries/s peak
  Rule load                  = 5,000 / 60 s       = 83 queries/s
  Total logical              = 133 queries/s
  Rule share                 = 83 / 133            = 62%
  Split amplification        = 50 × 20% long-range × 6 extra chunks
                             = 60 extra subqueries/s
  Subqueries after split     = 133 + 60             ≈ 200/s at peak
```

<details>
<summary>Why the 5-minute tier is 1/10 rather than 1/6 of raw</summary>

At a 30s scrape interval, a 5-minute series has 10 samples per bucket. Thanos downsampling keeps the **count, sum, min, max, and counter aggregates** per bucket rather than a single averaged value, because `rate()` and `sum()` must remain correct after downsampling. Five aggregates over ten samples is not a 10× reduction in bytes — it is closer to 10× in series points and somewhat less in bytes once the aggregate overhead is counted. Planning at 1/10 is the optimistic case; 1/7 is the prudent one. At 1/7 the 5m tier is 6.8 TB and the total is 11.6 TB, still under $300/month.

</details>

<details>
<summary>The full cost model</summary>

```text
Prometheus fleet      210 GB RAM, CPU-heavy        ≈ $2,500/month
Store Gateways        4 × 32 GB, index headers     ≈ $700/month
Queriers              6 × 16 GB, stateless         ≈ $530/month
Receive               3 × 32 GB + EBS, RF=3        ≈ $1,200/month
Memcached             2 × 32 GB                    ≈ $350/month
S3                    10 TB                        ≈ $230/month
                                            Total  ≈ $5,500/month
                                                   ≈ $66,000/year
```

**The shape matters more than the total.** 95% of the cost is compute and memory; 4% is storage. That asymmetry is the whole argument for object storage, and it is also the warning: retention is nearly free, so a team will ask for 5 years without thinking, while cardinality is what actually moves the bill.

</details>

> **Predict:** You are asked to cut monitoring cost by 30%. The storage bill is $230/month and compute is $5,200/month. Where do you look first?

<details>
<summary>Reveal</summary>

Compute, and specifically at **series count and query volume** — not retention. Cutting raw retention from 30 to 14 days saves 16 days × 130 GB × $23/TB ≈ **$48/month**, under 1% of the bill — and destroys the forensic window. Cutting active series by 30% saves roughly 30% of the Prometheus fleet **and** 30% of the query work, because both scale with series.

The correct first move is to find the top ten metrics by series count, which are almost always histograms with unbounded label values or a `user_id`-shaped label, and drop or aggregate them. That is a technical change with an organisational owner, which is why it belongs in phase 1 rather than phase 5.

</details>

### 1.4 The Key Choice

| Dimension | Sidecar (chosen) | Remote-write to a central tier | Managed service |
|---|---|---|---|
| Adoption unit | One container per cluster | Every cluster changes its write path | Every cluster changes its destination |
| Cutover required | **No** | Yes | Yes |
| Ingest outage blast radius | One cluster | **All clusters** | All clusters |
| Alerting during a query outage | Works (local rules) | Works | Depends on vendor |
| Operational surface | 2 ingest paths | 1 ingest path, 1 central tier | Smallest |
| Cost at 30M series | ~$5.5K/month | ~$7K/month (more headroom needed) | Order of magnitude more |

**Recommendation:** sidecar for owned clusters, receive only for edge clusters that cannot reach S3. **Reverse this** if the estate is greenfield — with no existing per-cluster Prometheus to preserve, a remote-write-first design (Mimir or a receive tier) removes an entire ingest path and its dual runbooks.

> [!IMPORTANT]
> The choice was not "which is more scalable". Remote-write to a central tier scales better and has fewer moving parts. The choice was **which one a team will accept in a pull request without a meeting**. At 30 teams and no mandate, adoption cost dominates every technical axis.

### Checkpoint 2 — The Math

<details>
<summary>Why does the 7-day query read only 60 KB?</summary>

Because it is served from the 5-minute downsampled tier for most of its range. Seven days at 5-minute resolution is 2,016 points per series; 20 matching series is about 40,000 samples; at 1.5 bytes each that is roughly 60 KB compressed. The query is not bandwidth-bound. It is bound by the number of RPCs (220) and by the tail latency of the slowest store.

</details>

<details>
<summary>Why is 210 GB of Prometheus RAM the right fleet number rather than 105 GB?</summary>

Because each cluster runs two identical replicas for HA, and each replica needs its own head block. Deduplication happens at query time (on the `replica` label) and at compaction time (vertical compaction), not at ingestion. The 2× memory cost is the price of surviving a single Prometheus failure without a data gap, and it is cheaper than the alternative of a central HA ingest tier.

</details>

<details>
<summary>What is the actual constraint: 1M samples/s, 10 TB, or 30M series?</summary>

30M series. Samples per second and bytes per day are linear consequences of it, and cost scales with it on both the write side (RAM) and the read side (query work). That is why cardinality control is the only lever that moves cost materially, and why the governance work in phase 5 should have been in phase 1.

</details>

---

## Level 2 — The Design

> 🏗️ **Goal:** Trace a block from scrape to query, and understand where each component earns its place.

### 2.1 Component Responsibilities

| Component | Role | The setting that matters |
|---|---|---|
| **Prometheus ×2 per cluster** | Scrape, hold ~2h in the head block, evaluate local alerts | Identical config; `external_labels: {cluster, replica}`; block duration fixed at 2h so the sidecar can upload |
| **Sidecar** | Upload each completed 2h block; proxy recent data to queriers | One per Prometheus pod; `--shipper.upload-compacted` |
| **Querier** | Fan out PromQL, merge, deduplicate HA pairs | `--query.replica-label=replica` |
| **Query Frontend** | Split long ranges into 24h chunks, cache results, retry | **Split before fan-out, not after** |
| **Store Gateway** | Serve historical blocks from S3; cache index headers and chunks | Sharded by time and block hash to bound index memory |
| **Compactor** | Merge, vertically compact duplicates, downsample, enforce retention | **Exactly one per bucket** |
| **Ruler** | Only the cross-cluster recording and alerting rules | Local rules stay in Prometheus |
| **Receive** | Ingest for clusters that cannot reach S3 or run a full Prometheus | Hashring by tenant, RF=3 |

### 2.2 The Write Path

```mermaid
flowchart LR
    A[Scrape fires<br/>every 30s] -->|8K series| B[Head block<br/>in memory]
    B -->|every 2h| C[Cut block<br/>~270 MB]
    C -->|fsync| D[(Local WAL<br/>+ 2h blocks)]
    C -->|sidecar upload| E[(S3<br/>block + index)]
    E -->|bucket listing| F[Store Gateway<br/>discovers block]
    E -->|async| G[Compactor<br/>merge + downsample]

    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100

    class A,B,C write
    class D,E storage
    class F,G write
```

| Step | What happens | Why it is designed this way |
|---|---|---|
| 1 | Scrape returns ~25,000 samples per cluster per interval (750K series / 30s) | Pull model keeps service discovery and target health in Prometheus |
| 2 | Samples append to the in-memory head block | Queries for "now" never touch S3 |
| 3 | Every 2h the head is cut into an immutable block | Immutability is what makes upload idempotent and retries safe |
| 4 | The block is written to the local WAL and disk | A sidecar that cannot reach S3 does not lose data |
| 5 | The sidecar uploads block plus index to S3 | Object storage is now the source of truth for history |
| 6 | A store gateway discovers the block from the bucket listing | No coordination protocol; S3 is the registry |
| 7 | The compactor merges, downsamples, and expires | Long-range queries read fewer, smaller blocks |

**Size the upload path on the largest cluster, not the average.** The average block is 270 MB, but the largest cluster holds 8M series, which produces 267K samples/s and a **2.9 GB block every 2 hours** — roughly 10× the average. Local retention and sidecar bandwidth must be provisioned for that block, or the one big cluster is the one that fills its disk first.

**The upload is idempotent by construction.** A block's name is a ULID derived from its content and time range. Uploading the same block twice writes the same object. That is why a sidecar can retry forever without creating duplicates, and why the failure mode is "disk fills", not "data corrupts".

### 2.3 The Read Path

| Range | Served by | Data source | Typical p95 |
|---|---|---|---|
| Last 0–3h | Sidecar (StoreAPI proxy to local Prometheus) | Local disk | 200 ms |
| 3h–30d | Store Gateway, raw blocks | S3 | 800 ms |
| 30d–1y | Store Gateway, 5m downsampled | S3 | 1.2 s |
| 1y–2y | Store Gateway, 1h downsampled | S3 | 1.5 s |

**Tail amplification is the read path's defining property.** A 7-day query fans out to 44 stores (40 sidecars + 4 gateways). If each store's p99 is 80 ms, the query's p99 is not 80 ms — it is the maximum of 44 draws, which for a heavy-tailed latency distribution is routinely 3–5× the single-store p99.

```text
Single store p99:        80 ms
Stores per query:        44
Observed query p99:      300–400 ms  (max of 44 draws)
Worst case with 1 slow:  2,000 ms     (retry or partial result)
```

**Mitigations, in order of value:**

1. **Split before fan-out.** The Query Frontend breaks a 7-day query into 7 independent 24h queries. Each subquery fans out to fewer blocks, and a slow chunk is retried without redoing the other six.
2. **Cache results, not chunks.** Most latency is repeated dashboard loads over the same range. A 5-minute result cache removes the majority of fan-out work.
3. **Return partial results with a warning.** A dashboard with 39 of 40 clusters answering is more useful than an error page during an incident.
4. **Bound concurrency per tenant.** One expensive query must not consume the querier pool.

### 2.4 The Rollout as a Product

```mermaid
gantt
    dateFormat YYYY-MM
    title 19-month rollout, each phase independently fundable
    section Phase 0
    Vision, RFC, inventory        :p0, 2024-01, 2M
    section Phase 1
    HA pairs + global query       :p1, after p0, 3M
    section Phase 2
    S3 history + compactor        :p2, after p1, 3M
    section Phase 3
    Query performance             :p3, after p2, 3M
    section Phase 4
    Self-serve + Receive          :p4, after p3, 4M
    section Phase 5
    Cost governance + SLOs        :p5, after p4, 4M
```

| Phase | Scope | Exit criterion | Risk retired |
|---|---|---|---|
| **0. Discovery** | Inventory every Prometheus, interview 12 teams, write the vision and RFC, price the alternatives | Two pilot teams committed | Building the wrong thing |
| **1. Global view** | HA pairs, sidecars, queriers in 2 pilot clusters, then 12 | Cross-cluster query works; **zero gaps** during pilot restarts | Dedup correctness, querier load on sidecars |
| **2. History** | Block upload, store gateways, compactor with retention | 90 days queryable; `compact_halted` = 0 | Compactor overlap, storage cost surprise |
| **3. Performance** | Query Frontend, Memcached, gateway sharding, lazy index headers | p95 < 5s for a 7-day range | Gateway OOM on large indexes |
| **4. Self-serve** | GitOps template, label conventions, per-tenant limits, Receive for edge | 20 of 30 teams onboarded with **no platform ticket** | Noisy tenants, cardinality explosions |
| **5. Governance** | Per-team series and cost dashboards, limits, global SLO burn-rate rules | Cost per 1M series down 30%; SLOs for top 10 services | Teams resisting limits |

**Why phases and not a programme.** Each phase had its own exit criterion and its own value if funding stopped after it. Phase 1 alone answered the cross-region question. Phase 2 alone fixed retention. That structure is what made five separate approvals possible from five different budget holders, and it is the reason the project survived two reorgs.

### 2.5 The Onboarding Contract

The platform's product is not Thanos; it is a pull request. Teams interact through three artifacts.

<details>
<summary>1. The GitOps template (what a team commits)</summary>

```yaml
# platform/tenants/checkout/values.yaml
tenant: checkout
clusters:
  - name: prod-us-east-1
    replicas: 2
    scrapeInterval: 15s          # critical service
  - name: prod-eu-west-1
    replicas: 2
    scrapeInterval: 30s
seriesBudget: 2_000_000          # checkout is the largest tenant; platform total is 30M
retention:
  raw: 30d                       # platform default
  downsampled: 2y
alerts:
  local: true                    # team owns these, evaluated in-cluster
  globalSLO: true                # routed to the Ruler
```

Merging this creates the Prometheus pairs, the sidecars, the tenant namespace, the budget, and the dashboards. The team writes no Thanos configuration.

</details>

<details>
<summary>2. The label contract (what makes queries work)</summary>

| Label | Required | Cardinality bound | Purpose |
|---|---|---|---|
| `cluster` | Yes, via `external_labels` | 40 | Region and cluster scoping |
| `replica` | Yes, via `external_labels` | 2 | HA deduplication |
| `tenant` | Yes, via `external_labels` | 30 | Cost attribution and limits |
| `service` | Yes | < 500 | The primary aggregation key |
| `namespace` | Yes | < 2,000 | Kubernetes ownership |
| `pod` | Optional | **Unbounded — drop before upload** | Debugging only, never a query key |

**The rule:** a label whose value set grows with traffic is not a label, it is a data leak. `pod`, `user_id`, `request_id`, `url`, and `trace_id` are dropped at scrape time or they will eventually OOM a Prometheus.

</details>

<details>
<summary>3. The query contract (what the platform guarantees)</summary>

| Guarantee | Value | Broken when |
|---|---|---|
| Global query p95, 7-day range | < 5s | Store gateway index memory insufficient |
| Available history, raw | 30 days | Compactor retention misconfigured |
| Available history, downsampled | 2 years | Compactor halted for > retention window |
| Data completeness | < 1 gap per 1M samples | Sidecar upload backlog, disk full |
| Alerting availability | Independent of the query path | A global rule moved into the Ruler unnecessarily |

</details>

### Choose the Ingest Path

> **Question:** A new cluster is being built in a region where pods cannot assume an S3 role. Which ingest path do you choose?

| Option | Path |
|---|---|
| **A** | Sidecar with a cross-region S3 endpoint |
| **B** | Receive with replication factor 3 |
| **C** | Keep a local Prometheus and skip the global view |
| **D** | Remote-write directly to a querier |

<details>
<summary>Reveal the answer</summary>

**B.** Receive exists for exactly this case: the cluster cannot push blocks to S3 or cannot run a stateful Prometheus. It accepts `remote_write`, replicates across a hashring, and uploads blocks itself, so the cluster needs only outbound network to the receive tier.

A fails because cross-region S3 writes make upload latency and cost a function of geography, and a sidecar backlog becomes a local disk problem. C creates a permanent blind spot and a second operating model. D is not a design — queriers are stateless readers with no ingest path, and writing to them bypasses replication, dedup, and durability.

The cost of B is a second ingest path to operate. That is the same trade the whole design already made, and it is why the receive tier is small and boring: three pods, one hashring, one runbook.

</details>

### Checkpoint 3 — The Design

<details>
<summary>Why is the Query Frontend placed before the queriers rather than after?</summary>

Because splitting a 7-day query into 7 × 24h chunks reduces the work each querier does per call, lets the frontend cache and retry each chunk independently, and prevents one long query from holding a querier for its full duration. Placed after the queriers, it could only cache and merge completed results, and the expensive fan-out would already have happened.

</details>

<details>
<summary>Why does deduplication happen twice — at query time and at compaction time?</summary>

They solve different problems. Query-time dedup on the `replica` label makes the answer correct for recent data that has not been compacted yet. Compaction-time vertical dedup removes the duplicate copy from long-term storage so 2 years of history does not cost 2× the bytes and 2× the scan. Neither is sufficient alone: without query-time dedup, dashboards double-count for the last few hours; without compaction, storage doubles forever.

</details>

<details>
<summary>Why keep local alerting when a global Ruler exists?</summary>

Because alerting is the one function that must survive the platform's own failure. If every alert depended on the global query path, a query-tier incident would suppress the alerts that tell you about the incident. Local rules evaluate against local data and page through a local Alertmanager path. The Ruler carries only rules that are meaningless without cross-cluster data, such as a global SLO burn rate.

</details>

---

## Level 3 — The Deep Dives

> 🔬 **Goal:** Defend the four decisions an interviewer will attack.

### 3.1 The Compactor Is a Silent Singleton

The compactor is the only component that must run exactly once per bucket. It merges small blocks, vertically compacts HA duplicates, produces 5m and 1h downsampled blocks, and deletes blocks past retention.

**Why it must be a singleton:** two compactors writing overlapping output blocks into the same bucket produce exactly the state that halts compaction — time-overlapping blocks at the same resolution. Recovery requires a human with `thanos tools bucket rewrite`.

**Why it fails silently:** if it halts, ingestion continues, queries continue, dashboards look normal. The only visible symptom is a gradual rise in S3 object count and a gradual slowdown of long-range queries. Nobody pages on "S3 grew 4% this week".

| Signal | Meaning | Action |
|---|---|---|
| `thanos_compact_halted` > 0 | Compaction stopped; the cause is in the log | Runbook: identify overlapping blocks, resolve with bucket tools |
| `thanos_compact_group_compactions_failures_total` rising | Repeated failure on one group | Inspect the group; often a corrupt or half-uploaded block |
| Bucket object count growing without bound | Retention not running | Check the compactor is alive **and** not halted |
| `thanos_compact_downsample_failures_total` rising | Long-range queries will keep reading raw | Restart with a larger `--downsampling.disable` scope if needed |

> [!WARNING]
> The compactor is the component most likely to be running while doing nothing. A pod that is `Running` and `Ready` proves nothing. Alert on the **halted metric and on the age of the newest compacted block**, not on pod availability. The second alert is the one that catches a compactor that is alive but has been stuck for six hours.

**Capacity:** at 130 GB/day of new blocks and a conservative 50 MB/s of effective block processing, a 24-hour halt costs about 45 minutes of catch-up. A two-week halt costs roughly 10 hours and produces a backlog large enough that the default compactor may need its block ranges widened. This is why the runbook has a "backlog" branch, not just a "restart" branch.

### 3.2 Deduplication: The Part Everyone Gets Wrong

Two replicas scrape the same targets. Without dedup, every `sum()` is doubled.

```text
Replica A returns:  http_requests_total{pod="api-1",replica="a"} = 1000
Replica B returns:  http_requests_total{pod="api-1",replica="b"} = 1005
Correct answer for rate() and sum(): one series, one value per timestamp
```

| Dedup stage | Mechanism | What it fixes | What it does not |
|---|---|---|---|
| Query time | Querier drops all but one replica per series, chosen by label set | Double counting in dashboards | Storage cost of the duplicate |
| Compaction time | Vertical compaction merges overlapping blocks from HA pairs | Storage and long-range scan cost | Correctness if labels differ |

**The trap:** dedup depends on the replicas producing **identical label sets**. A replica that scrapes a target the other missed, or that has a different `external_labels` value, becomes a distinct series and survives dedup. That is why the two Prometheus configs must be generated from one template, and why "the dashboards look fine except in one region" is almost always a label divergence, not a query bug.

<details>
<summary>What a divergence looks like in practice</summary>

```text
Region A, replica a:  up{cluster="prod-us-east-1",replica="a",instance="10.0.1.5:9100"} = 1
Region A, replica b:  up{cluster="prod-us-east-1",replica="b",instance="10.0.1.5:9100"} = 1
                      → dedup merges: one series ✓

After a config drift:
Region A, replica b:  up{cluster="prod-us-east-1",replica="b",instance="10.0.1.5:9100",env="prod"} = 1
                      → different label set → survives dedup → sum() double counts ✗
```

The fix is not in the query. It is a config-generation test that asserts both replicas produce byte-identical label sets for a sample of targets, run in CI before the config is applied.

</details>

### 3.3 Cardinality Is an Economic Problem

Cardinality looks like a technical limit — Prometheus OOMs — but it is an ownership problem. The team that creates the series does not pay for it.

| Label | Series multiplier | Who creates it | Who pays |
|---|---|---|---|
| `service` | 1× | Team | Platform budget |
| `namespace` | 1× | Team | Platform budget |
| `status_code` | 5× | Team | Platform budget |
| `pod` | 50× | Kubernetes | Platform budget |
| `user_id` | **unbounded** | One deploy | Everyone |

**The mechanism that works** is a budget, not a blocklist:

1. Each tenant gets a **series budget** in its GitOps values file, derived from its service count and reviewed quarterly.
2. The platform exposes **current series per tenant** and a **projected monthly cost** on a dashboard the team owns.
3. Exceeding 90% of budget opens a ticket assigned to the team, not to the platform.
4. Exceeding 100% drops **new** series only. Existing series keep working. Never drop data a team is already alerting on — that turns a governance problem into an incident.

**Why this had to be phase 1, not phase 5.** By phase 5, 30 teams had grown used to unlimited series, and every limit conversation reopened an argument that had already been settled by inertia. Introducing budgets while onboarding is a design discussion; introducing them afterwards is a revocation.

> [!NOTE]
> **Interview lens:** the strongest answer here connects the economic and the technical. "Cardinality is a cost problem with a technical symptom" is a principal-level framing. The weaker answer is "we added `sample_limit`", which describes a control without an owner, a budget, or a consequence.

### 3.4 Adoption Without a Mandate

The technology was known. The risk was organisational.

| Adoption tactic | Why it worked | What it cost |
|---|---|---|
| **Pilot with the two teams in most pain** | They had a visible, quantified problem and became the reference | Two quarters of hands-on support |
| **Publish before/after** | "Gaps went to zero and we can see all regions" beats any architecture slide | Nothing but discipline |
| **GitOps template** | Joining is one PR; leaving is one revert | Template maintenance, ~1 engineer-week per quarter |
| **Keep the old Grafana working** | No forced cutover means no deadline to fight | Two dashboards to maintain during migration |
| **Governance last, and only after trust** | Limits from a platform nobody uses are ignored | A harder conversation later — the known cost |

**The sequencing error, stated plainly.** Governance should have been in phase 1. The reason it was not is that the platform had no credibility yet, and a budget conversation with a team that has not seen the value reads as bureaucracy. The fix is not "be tougher earlier"; it is to attach the budget to the onboarding PR, when the team is gaining something and the conversation is about the new thing rather than about taking something away.

### 3.5 What Breaks at 10×

| Dimension | Now | At 10× | First thing to break |
|---|---|---|---|
| Series | 30M | 300M | Prometheus head memory: 3.5 KB × 300M = 1 TB |
| Ingest | 1M samples/s | 10M samples/s | Per-cluster scrape capacity and sidecar upload bandwidth |
| Storage | 10 TB | 100 TB | Nothing structural: $2,300/month, still not the driver |
| Blocks | 480/day | 4,800/day | Bucket listing latency; store gateway index memory |
| Compactor | 1 per bucket | 1 per shard | A single compactor cannot keep up with 1.3 TB/day |
| Fan-out | 44 stores | 440 stores | Query p99 becomes the max of 440 draws |

**The first bottleneck is the compactor**, not storage and not the querier. At 1.3 TB/day of new blocks, a single compactor's catch-up window after any halt exceeds the time between halts. The fix is to shard the bucket by tenant or region with one compactor per shard, which means the bucket layout becomes a one-way door: sharding later requires rewriting every block's path.

> [!IMPORTANT]
> At 10× the architecture does not change; the **partitioning** does. That is why the bucket layout decision — one bucket, or one bucket per region — deserves more debate at the start than the choice of Thanos itself. It is cheap now and expensive later.

### Decision Fork: 30-Day or 90-Day Raw Retention?

> **Choose:** Security wants 90 days of raw metrics for forensic reconstruction. The platform runs 30 days raw plus 2 years downsampled. Do you extend raw retention?

<details>
<summary>Reveal the recommendation</summary>

Keep 30 days raw and give security a **separate forensic path**, for three reasons.

First, cost is not the objection: 90 days of raw is 11.7 TB instead of 3.9 TB, about $180/month more. The objection is query performance — long-range queries over raw data read 12× more chunks than over the 5m tier, and every dashboard that accidentally queries 90 days would get slower for everyone.

Second, forensics needs **different fidelity**, not more retention. A security investigation needs 15-second resolution for a specific window and specific labels, not 90 days of everything. The right artifact is an on-demand export: run a query for the incident window and archive the result to a forensic bucket with its own retention and access control.

Third, the two requirements have different failure modes. A retention extension applies to all tenants and all series. A forensic export applies to one investigation and cannot degrade the platform.

**Reverse this** if the regulatory requirement is explicitly "raw metrics retained for N days and available to the security team within the platform" — in that case, compliance wins and the performance work moves to query limits.

</details>

### Debug the Design

> **Scenario:** A candidate proposes: "Each cluster's Prometheus remote-writes everything to a central Thanos Receive tier. We run three compactors behind a Kubernetes Deployment for HA. Queries go straight from Grafana to the queriers. To keep costs down, we set raw retention to 7 days."

<details>
<summary>Reveal the bugs</summary>

1. **Three compactors on one bucket.** A Deployment with three replicas gives three compactors writing overlapping blocks into the same bucket, which produces the exact condition that halts compaction. The compactor is a singleton per bucket; "HA" for it means a standby that does not write, or a sharded bucket.
2. **Remote-write everything abandons the adoption advantage.** Every cluster must change its write path before it gets any value, and a central ingest outage stops metrics for the whole estate. That may still be the right design for a greenfield estate, but it must be a decision, not an accident.
3. **No Query Frontend means no split and no cache.** Grafana → querier directly puts every long-range query on one querier for its full duration, and repeated dashboard loads re-do all the fan-out work. This is the single cheapest performance fix in the design.
4. **7 days of raw retention breaks the sidecar's dedup and compaction window.** Vertical compaction needs time to run; a 7-day window means blocks can be deleted before HA duplicates are merged, and it also removes the forensic window the incident review depends on. The saving is about $69/month — 1.3% of the bill.
5. **Nothing bounds cardinality.** With remote-write-everything and no tenant budget, one bad deploy becomes a platform-wide outage rather than a single-cluster outage, because all series land in the same receive tier.

**The order an interviewer would probe:** the compactors first (it is a correctness bug, not a trade-off), then the missing frontend, then the retention.

</details>

### Interviewer Interrupt

> **Interviewer:** "You chose sidecar mode to avoid a cutover. Isn't that just avoiding the hard migration, and didn't you pay for it with two ingest paths forever?"

<details>
<summary>Model answer</summary>

We paid for it deliberately, and I would pay it again for this estate. The two ingest paths are a small receive tier used only by edge clusters plus a per-cluster runbook that is one page; the alternative was asking 30 teams to change how they collect metrics before they had seen any value from the platform, with no mandate to compel them.

The cost is real and I would state it: two runbooks, two upgrade paths, and an onboarding decision that every new cluster has to make. If the estate had been greenfield, I would have chosen remote-write-first and removed the sidecar entirely — that is the reversal condition, and it is the design I would recommend to a new platform team today.

</details>

> **Interviewer:** "The compactor halts and nobody notices for a week. Why is that acceptable?"

<details>
<summary>Model answer</summary>

It is not acceptable, which is why it was the one failure we alerted on before production. Two alerts, not one: `thanos_compact_halted` for the hard stop, and the age of the newest compacted block for the case where the process is alive but stuck. The second is the one that actually catches it.

The residual risk is a compactor that is making progress but slower than the ingest rate. That is a capacity problem, not a failure, and it is covered by a third signal: bucket object count growing over a trailing 7-day window. All three are on the platform team's on-call dashboard, and the runbook was written before the first incident rather than after.

</details>

### Checkpoint 4 — The Deep Dives

<details>
<summary>Why is the compactor's singleton property a one-way door while its capacity is not?</summary>

Capacity can be added by giving the compactor more CPU or by sharding later. The singleton property, combined with the bucket layout, is what makes sharding expensive: if all blocks live in one bucket under one path scheme, splitting into per-region shards means every existing block must be rewritten or the new compactors must be told to ignore a prefix. Changing the bucket layout later is a data migration; adding capacity is a config change.

</details>

<details>
<summary>Why does a series budget need a cost dashboard to work?</summary>

Because a budget without a visible price is a number a team can ignore. The dashboard converts "2M series" into "$1,400/month of platform cost", which is a quantity a team can reason about and compare with the value of the metric. Governance that shows the cost gets cooperation; governance that only shows a limit gets escalation.

</details>

<details>
<summary>What is the strongest argument against this architecture?</summary>

That a sidecar-per-Prometheus design optimises for an estate that should not exist. Forty clusters each running a full Prometheus is 40 stateful services to upgrade, 40 sets of recording rules, and 210 GB of duplicated head memory. A remote-write-first design with a single scalable ingest tier is operationally simpler and cheaper at this scale — the sidecar wins on adoption, not on engineering elegance. The honest answer is that this design is correct *for a mandate-free migration* and would be the wrong default for a new platform.

</details>

---

## Results, With Evidence Tiers

Each row carries the tier of its source. See [the evidence ladder](case-study-playbook.md#level-1--the-evidence-ladder).

| Dimension | Before | After | Tier | Caveat |
|---|---|---|---:|---|
| Available history | 15 days | 30d raw + 2y downsampled | 3 | Platform capability; per-tenant retention did not vary |
| Cross-cluster query | Impossible | 1.2 s typical, < 5 s p95 for 7 days | 4 | 20 series over 7 days; wider ranges are slower |
| Gaps from pod restarts | Every reschedule | < 1 per 1M samples | 4 | 12 clusters over 6 months, not the whole estate |
| Team-run monitoring stacks | 30 | 0 | 3 | Onboarding tracker, not an independent audit |
| Onboarding effort | 2–3 days of ops work | 1 PR, under a day | 2 | From tickets; never formally timed |
| Compactor halts | No alert existed | 2 in 12 months, both caught | 2 | Incident tickets, small sample |
| Platform cost | Not aggregated | ~$5,500/month | 5 | Compute and storage only; excludes engineer time |

**What I would not claim.** There is no measured MTTD improvement in this table. Anecdotally the global view shortened cross-region triage, but with a handful of incidents I cannot separate the platform's effect from better runbooks and a growing on-call team. It is a plausible story, not evidence.

**The strongest row is completeness**, because it is the failure that started the project: a restart used to leave a permanent hole, and after HA pairs plus dedup that hole is measurable and rare.

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Blast radius | Recovery |
|---|---|---|---|---|
| One Prometheus replica down | Nothing | `up{replica}` alert | One cluster, no data loss | Automatic; querier dedups to the survivor |
| Both replicas in a cluster down | A gap in that cluster's data; global panels show a dip | `up` absent for 2 scrape intervals | One cluster, permanent gap for the outage window | Restore from WAL; gap is not backfillable |
| Sidecar cannot reach S3 | Nothing, for hours | `thanos_shipper_upload_failures_total` | One cluster; local disk fills | Restore network; backlog uploads automatically |
| Local disk full | Scrape failures, then a gap | `node_filesystem_avail_bytes` | One cluster | Delete uploaded blocks, restore role, raise retention buffer |
| Compactor halted | Nothing immediately; slow long-range queries after days | `thanos_compact_halted`, newest-block age | **All tenants**, silently | Runbook: resolve overlapping blocks, restart |
| Store gateway OOM | History queries fail or time out | Restart count, OOMKilled | All history queries | Shard the gateway; raise memory; add lazy index headers |
| One expensive query | Dashboards slow for everyone | Query duration histogram by tenant | Shared querier pool | Per-tenant concurrency limits; frontend splitting |
| Cardinality explosion | One cluster's Prometheus OOMs; its dashboards vanish | Series-growth-rate alert | One cluster, then the platform if remote-write | `sample_limit`, label drops, then a budget conversation |
| Global query path down | Dashboards degraded or partial | Frontend error rate | All dashboards | **Alerting continues** (local rules); this is the design's main claim |
| S3 throttling | Uploads slow, queries slow | S3 503 rate | Platform-wide, degraded | Request-rate increase; prefix distribution |

**Consistency position:** the query path is **AP**. It returns partial results with a warning rather than failing a dashboard, because a dashboard with 39 of 40 clusters is useful during an incident and an error page is not. Alerting is **local-CP**: an alert evaluates only on data the cluster owns, so it cannot be suppressed by a remote failure.

---

## Common Mistakes

| Mistake | Why it looks right | Why it fails |
|---|---|---|
| Running two compactors for HA | "Everything else is HA" | Overlapping output blocks halt compaction; recovery needs bucket surgery |
| Alerting on compactor pod status | "The pod is Running" | A halted compactor is Running and Ready; alert on the halt metric |
| Deduplicating at write time | "Fix it once at the source" | Replicas must both write; dedup is a read-time and compaction-time concern |
| Using `pod` or `user_id` as a label | "We need to slice by it" | Unbounded cardinality; it will OOM the largest Prometheus |
| 7-day raw retention to save money | "Storage is the bill" | Storage is 4% of cost; the saving is trivial and the forensic window is gone |
| Skipping the Query Frontend | "Queriers can handle it" | Every dashboard load re-does the full fan-out; the cheapest fix is skipped |
| One bucket, no layout plan | "Simpler now" | Sharding later requires rewriting every block path |
| Governance in the final phase | "Earn trust first" | By then limits are a revocation, not a design decision |
| Treating Thanos as the hard part | "It is complex technology" | The technology was known; the adoption was not |

### Spot the Mistake

> A candidate says: "S3 is the source of truth, so Prometheus local disk is just a cache and we can size it for 2 hours with no WAL."

<details>
<summary>Answer</summary>

Two errors. First, Prometheus does not treat local disk as a cache it can refill from S3 — the upload is one-way. If the local block is lost before the sidecar uploads it, that data is gone; S3 never had it. The WAL and the local 2-hour blocks are the durability buffer for the upload window, not a cache.

Second, sizing for "exactly 2 hours" leaves no headroom for an upload outage. If S3 is unreachable for 6 hours, the sidecar needs somewhere to keep 6 hours of blocks. That is why the local retention is set to 6–12 hours, not 2: it is an outage buffer sized by the longest realistic upload interruption, not by the block duration.

The correct statement: *S3 is the source of truth for history; local disk is the durability buffer for the upload window, sized for the worst upload outage.*

</details>

---

## At 10× Scale

**First bottleneck: the compactor.** At 1.3 TB/day of new blocks, a single compactor cannot absorb a halt of any meaningful duration, and the catch-up window exceeds the interval between halts.

| Bottleneck | Symptom | Fix | Cost |
|---|---|---|---|
| Compactor throughput | Bucket grows; downsampling lags | Shard the bucket by region; one compactor per shard | Bucket layout migration |
| Bucket listing | Store gateways take minutes to discover blocks | Cache the bucket index; shard by prefix | More gateway memory |
| Query fan-out | p99 grows with store count | Query sharding in the frontend; recording rules for common panels | Rule evaluation load |
| Prometheus head memory | 1 TB across the fleet; OOM on spikes | Per-tenant budgets enforced at scrape; histogram reduction | Governance work |
| Rule evaluation | Rules become the majority of query load | Pre-aggregate with recording rules; demote per-pod rules | Rule sprawl |
| Sidecar upload bandwidth | Uploads fall behind block creation | Direct `remote_write` for high-volume clusters | A second ingest path, again |

**What does not need to change:** the read path structure, the dedup model, the retention tiers, and the failure isolation. The architecture survives 10×; the **partitioning** does not.

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Sidecar mode | Remote-write to a central tier | Adoption by addition, no cutover, no central ingest outage | The estate is greenfield |
| S3 as source of truth for history | Local disk with long retention | Retention decoupled from compute; 4% of total cost | Latency requires sub-100 ms history reads |
| Local alerting, Ruler for global only | All rules in the Ruler | Alerting must survive a query-path outage | The platform is the only source of those metrics |
| Two ingest paths | One path for everything | Edge clusters cannot reach S3 | Every cluster can assume an S3 role |
| One compactor per bucket | Compactor HA replicas | Overlapping blocks halt compaction | Never; shard instead |
| 30d raw / 5m 1y / 1h 2y | 90d raw | Long-range queries stay fast; forensics is on-demand | A regulation names raw retention |
| Governance in phase 5 | Governance in phase 1 | Trust before limits | **This was wrong; attach the budget to onboarding** |
| 19 months, 5 independently funded phases | One programme | Each phase survives a funding cut or a reorg | The organisation can fund and staff a single programme |

---

## The 45-Minute Drill

Reconstruct this design on a whiteboard without the document.

| Minutes | Task | What a strong answer contains |
|---:|---|---|
| 0–5 | State the problem and the scale | 40 clusters, 30M series, 1M samples/s, 15-day retention |
| 5–12 | Draw the write path | Prometheus pair → sidecar → S3 block; why 2h blocks and idempotent names |
| 12–20 | Draw the read path | Frontend → querier → sidecar + store gateway; where dedup happens |
| 20–28 | Do the capacity math | 130 GB/day, 10 TB, $230/month; 210 GB RAM; rules dominate queries |
| 28–35 | Name three failures | Compactor halt, sidecar backlog, cardinality explosion — with detection |
| 35–42 | Defend the adoption choice | Sidecar vs remote-write, and the reversal condition |
| 42–45 | State what you would change | Governance in phase 1; bucket layout decided up front |

<details>
<summary>Show the model outline</summary>

1. **Problem:** per-cluster Prometheus gives no global view, 15 days of history, gaps on restart, and 30 team-run stacks. Monitoring died during the incident it was meant to observe.
2. **Write:** scrape → head block → 2h immutable block (~270 MB per cluster) → local WAL → sidecar upload → S3. Idempotent by ULID name, so retries are safe.
3. **Read:** Grafana → Query Frontend (split 24h, cache) → querier (fan-out, dedup on `replica`) → sidecars for < 3h, store gateways for history. 60 KB of data, 220 RPCs, 1.2 s.
4. **Math:** 30M series / 30s = 1M samples/s; × 86,400 × 1.5 B = 130 GB/day; 30d + 5m 1y + 1h 2y = 10 TB = $230/month; RAM 3.5 KB × 30M × 2 = 210 GB; rules 5,000/60 = 83/s vs 50/s human.
5. **Failures:** compactor halt (silent, alert on the halt metric and newest-block age); sidecar backlog (disk fills, size local retention for 6–12h); cardinality explosion (one deploy, one cluster OOM, budget + `sample_limit`).
6. **Adoption:** sidecar means one container per cluster, no instrument rewrite, no cutover, old Grafana keeps working. Reversal: greenfield → remote-write-first.
7. **Change:** governance in phase 1; decide the bucket layout before the first block is written.

</details>

---

## Interview Simulator

### Q1. Why did this need a principal engineer rather than a strong senior engineer?

<details>
<summary>Model answer</summary>

The technology was well documented and a senior engineer could have built the pipeline. What made it principal was that two-thirds of the work was not the pipeline: it was choosing a design that 30 teams would adopt without a mandate, sequencing five phases so each could be funded and stopped independently, and holding the line on governance while knowing it would be unpopular.

The specific principal decisions were the sidecar choice (an adoption decision expressed as an architecture decision), the decision to keep alerting local so the platform could not become a single point of blindness, and the decision to make S3 the source of truth so retention stopped being coupled to compute.

**What earns the point:** separating the technical work from the adoption work, and naming which decisions were yours.

</details>

### Q2. Walk me through what happens when a query is slow.

<details>
<summary>Model answer</summary>

I would first ask whether it is slow for one panel or for everyone, because those are different failures. For one panel: it is probably a high-cardinality selector over a long range, so the frontend splits it into many chunks and the fan-out hits every store. The fix is a recording rule or a narrower selector, not more capacity.

For everyone: I would look at store gateway memory and restart count first, then at query concurrency per tenant, then at whether the compactor has stopped downsampling so long-range queries are reading raw blocks. The last one is the sneaky cause, because a halted compactor makes every long-range query 12× more expensive without any error.

**What earns the point:** triaging by scope before naming a component, and knowing that downsampling freshness is a query-performance dependency.

</details>

### Q3. How do you stop one team from taking down monitoring for everyone?

<details>
<summary>Model answer</summary>

Three layers. At scrape time, `sample_limit` per target and label-drop rules that remove unbounded labels before they reach the head block. At the tenant level, a series budget enforced at ingestion, so a team that exceeds it loses new series rather than the platform. At the review level, a cardinality estimate in the PR template for any new metric, and a dashboard that shows each team its series count and projected cost.

The important part is that the first two are automatic and the third is social. An incident caused by a review miss is survivable; an incident caused by having no scrape limits is not.

**What earns the point:** defence in depth, and the distinction between dropping new series and dropping existing ones.

</details>

### Q4. Your compactor halted. Walk me through the first 30 minutes.

<details>
<summary>Model answer</summary>

Confirm it is halted from the metric rather than the pod, then read the compactor log for the group and the overlapping blocks. In most cases the cause is two compactors having written to the same bucket, or a partial upload that left an incomplete block. I would stop any second compactor first, because restarting into the same overlap just re-halts.

Then use the bucket tools to inspect the overlap and either mark the older block for deletion or rewrite the group, following the runbook. While it is halted, ingestion and queries are unaffected, so there is no user-facing pressure to rush — the pressure is entirely about the S3 growth and the downsampling lag, and both are recoverable over hours.

**What earns the point:** stopping the cause before the symptom, and knowing the blast radius is financial and delayed rather than user-facing.

</details>

### Q5. If you were starting this today, what would you do differently?

<details>
<summary>Model answer</summary>

Two things. First, governance in phase 1, attached to the onboarding PR, because retrofitting budgets after 30 teams have unlimited series is a revocation rather than a design decision. Second, I would decide the bucket layout — one bucket or one per region — before the first block is written, because that is the one decision in the design that is genuinely expensive to change.

I would also re-evaluate remote-write-first for new clusters. Agent-mode Prometheus has matured, and a greenfield estate should not inherit 40 stateful Prometheus pairs just because this one had them.

**What earns the point:** naming a decision you got wrong, and a reversal that is specific rather than vague.

</details>

### Q6. How did you measure whether the platform worked?

<details>
<summary>Model answer</summary>

Five north-star metrics agreed before phase 1: global query p95, percentage of teams onboarded, data completeness (gaps per 1M samples), cost per million active series, and cross-region MTTD. The two that mattered were completeness and MTTD, because they were the original complaints.

The result I would defend is completeness: zero gaps during pod restarts in the pilot clusters, which was the specific failure that started the project. The cost number I would state carefully, because it compares a fixed-cost platform with per-series pricing and the ratio depends heavily on the discount a vendor would have given.

**What earns the point:** metrics chosen before the work, and a caveat on the number that is easiest to overclaim.

</details>

---

## Flashcards

<details>
<summary>Why a sidecar rather than remote-write?</summary>

Because a sidecar lets a cluster join the global view by adding one container, with no instrumentation change and no cutover. Remote-write is technically simpler and operationally better, but it requires every cluster to change its write path before it gets value — a fatal requirement when there is no mandate.
</details>

<details>
<summary>Why is a 2-hour block the upload unit?</summary>

Because Prometheus cuts immutable blocks at a fixed duration, and immutability is what makes the upload idempotent. A block's name is derived from its content and time range, so retrying an upload writes the same object.
</details>

<details>
<summary>Where does deduplication happen?</summary>

Twice. The querier deduplicates HA pairs at read time on the `replica` label, which fixes recent data. The compactor vertically compacts duplicates at write time, which removes the duplicate from long-term storage.
</details>

<details>
<summary>Why is the compactor a singleton?</summary>

Because two compactors writing overlapping output blocks into one bucket produce the exact condition that halts compaction. Recovery requires manual bucket surgery.
</details>

<details>
<summary>What is the compactor's silent failure and how do you detect it?</summary>

It halts: the pod stays Running and Ready, ingestion and queries continue, and only retention and downsampling stop. Detect it with `thanos_compact_halted` plus the age of the newest compacted block — the second catches a compactor that is alive but stuck.
</details>

<details>
<summary>What actually drives platform cost?</summary>

Compute and memory, not storage. At 30M series the storage bill is roughly $230/month against roughly $5,200/month of compute. Storage is 4% of the bill.
</details>

<details>
<summary>What dominates query load?</summary>

Recording and alerting rules. 5,000 rules evaluated every 60 seconds is 83 queries/s, against 50 queries/s of human dashboard traffic — 62% of the load is machines.
</details>

<details>
<summary>Why does a 7-day query read only ~60 KB?</summary>

Because it is served from the 5-minute downsampled tier: 2,016 points per series over 7 days, about 40,000 samples for 20 series, at 1.5 bytes each. The 1.2 seconds is 220 fan-out RPCs, not I/O.
</details>

<details>
<summary>What is tail amplification on the read path?</summary>

A query fans out to 44 stores, so its latency is the maximum of 44 draws, not the p99 of one. If each store's p99 is 80 ms, the query's p99 is routinely 300–400 ms.
</details>

<details>
<summary>Why must alerting stay local?</summary>

So a query-path outage cannot suppress the alerts that describe the outage. Only rules that are meaningless without cross-cluster data belong in the global Ruler.
</details>

<details>
<summary>Why is cardinality an economic problem?</summary>

The team that creates the series does not pay for it. A budget works only when the team can see its series count and its projected cost, and when exceeding the budget drops new series rather than existing ones.
</details>

<details>
<summary>What is the one-way door in this design?</summary>

The bucket layout. One bucket or one per region determines whether the compactor can be sharded later without rewriting every block path.
</details>

---

## One-Screen Cheat Card

```text
┌─ GLOBAL METRICS PLATFORM ───────────────────────────────────────────┐
│ Problem    40 clusters, 15d retention, gaps on restart, no global   │
│            view, 30 team-run stacks                                 │
│ Ingest     30M series / 30s = 1M samples/s × 1.5 B = 130 GB/day     │
│ Block      2h, ~270 MB/cluster, idempotent ULID name                │
│ Storage    30d raw + 5m 1y + 1h 2y = 10 TB = $230/month             │
│ Memory     3.5 KB/series × 30M × 2 replicas = 210 GB                │
│ Queries    50/s human + 83/s rules = 133/s; ~200 after splitting    │
│ Read       Frontend → querier → sidecar (<3h) + gateway (history)   │
│ Dedup      Querier on `replica` (read) + vertical compaction (disk) │
│ Single pt  Compactor, 1 per bucket, halts silently                  │
│ Alerting   Local rules; Ruler only for cross-cluster                │
│ CAP        Query = AP (partial + warning); alerts = local CP        │
│ One way    Bucket layout before the first block                     │
│ Mistake    Governance in phase 5 instead of phase 1                 │
└─────────────────────────────────────────────────────────────────────┘
```

**The one sentence:** *Make joining the platform an additive change, and the org problem dissolves into a pull request.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Sidecar** | A Thanos container beside each Prometheus that uploads completed blocks and proxies recent queries |
| **Store Gateway** | The stateless service that serves historical blocks from object storage |
| **Compactor** | The singleton that merges blocks, removes HA duplicates, downsamples, and enforces retention |
| **Vertical compaction** | Merging blocks from the two HA replicas into one, removing duplicated series |
| **Downsampling** | Producing 5m and 1h aggregate blocks so long-range queries read less data |
| **Head block** | The in-memory, still-writable portion of a Prometheus TSDB |
| **Fan-out** | One query being sent to many stores and merged |
| **Series budget** | A per-tenant cap on active series, enforced at ingestion |
| **ULID** | A time-sortable identifier used to name blocks, making uploads idempotent |

---

## Teach-Back Challenge

<details>
<summary>1. Explain why the sidecar is an organisational decision, without using the word "Thanos".</summary>

Because it determines what a team has to change in order to get value. If joining requires changing how every service emits metrics, then joining requires a project, a budget, and an approval — and with no mandate, most teams will not do it. If joining requires adding one container alongside an existing collector, then joining is a small additive change that a team can make in an afternoon and revert in a minute. The architecture is a consequence of that adoption arithmetic: you keep the collector local, upload immutable blocks to shared storage, and put the global view in the query tier. The cost you accept is two ingest paths and duplicated head memory.

</details>

<details>
<summary>2. Explain why storage is 4% of the bill and what that implies for every retention argument.</summary>

At 30 million series, one million samples per second at 1.5 bytes each is 130 GB/day. Thirty days raw plus two years of downsampled tiers is about 10 TB, which on object storage is roughly $230/month. The Prometheus fleet holding the same series in memory needs 210 GB of RAM across HA pairs, which is thousands of dollars a month. The implication is that any retention argument is a rounding error on cost, so retention decisions should be made on **query performance and forensic value**, not on money. The corollary is that the real cost lever is cardinality, because it moves both memory and query work.

</details>

<details>
<summary>3. Explain tail amplification and why caching beats scaling gateways.</summary>

A query fans out to every store that might hold matching data — 44 in this design. The query's latency is the maximum of 44 draws from the per-store latency distribution, not the typical value, so a heavy tail at the store level is amplified at the query level. Adding gateways raises capacity but does not shorten the tail, so p99 barely moves. Caching removes the queries entirely, because most load is the same dashboards over the same ranges; splitting reduces the number of stores each subquery touches and isolates a slow one. Both attack the number or the shape of the calls. Scaling attacks neither.

</details>

<details>
<summary>4. Explain why the compactor is the first thing to break at 10× and why the bucket layout is the one-way door.</summary>

At ten times the series, ingest is 1.3 TB/day of new blocks. The compactor must merge, deduplicate, and downsample all of it, and its backlog grows whenever it halts or falls behind. Once the catch-up time after a halt exceeds the interval between halts, a single compactor can never recover. The fix is one compactor per shard, which requires the bucket to be partitioned by region or tenant. If the blocks were all written under one prefix, partitioning means rewriting every block's path — a data migration. That is why the layout decision is cheap at the start and expensive later, while adding CPU to the compactor is cheap forever.

</details>

<details>
<summary>5. Explain how you would defend the governance mistake without sounding defensive.</summary>

State the decision, the reason it seemed right, the cost, and the fix. The decision was to defer per-team series budgets to phase 5 because limits from a platform with no track record read as bureaucracy. The cost was that by then 30 teams had unlimited series, so introducing budgets became a revocation, and one conversation took a quarter. The fix is to attach the budget to the onboarding pull request, at the moment a team is gaining something, and to show the projected cost next to the limit. The lesson is about sequencing incentives, not about being tougher earlier.

</details>

---

## One-Minute Recall

<details>
<summary>Reveal the numbers</summary>

1. **30M** series → **1M samples/s** → **130 GB/day**.
2. **10 TB** total → **$230/month**; compute is **~$5,200/month**.
3. **210 GB** of Prometheus RAM across HA pairs.
4. **83/s** rule queries vs **50/s** human queries.
5. **44** stores per query, **220** StoreAPI calls, **60 KB** read, **1.2 s**.
6. **1** compactor per bucket; halt is silent.
7. **19 months**, **5 phases**, **30 teams**.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the components
- [ ] 2 — I can trace a query through the read path
- [ ] 3 — I can do the capacity arithmetic from the parameters
- [ ] 4 — I can defend the sidecar choice and name its reversal condition
- [ ] 5 — I can handle compactor, dedup, and cardinality follow-ups

If you scored 3 or below, redo the 45-minute drill. If you scored 4–5, rehearse the two interviewer interrupts out loud.

---

## Related

- [Case-study playbook](case-study-playbook.md) — how this document becomes a four-minute narrative
- [Case-study template](case-study-template.md) — the structure to reuse for your own projects
- [CloudWatch to OpenTelemetry](cloudwatch-to-opentelemetry-migration.md) — the instrumentation side of the same observability problem
- [Maker-checker on Temporal](maker-checker-temporal-workflow.md) — durable execution for human-in-the-loop workflows
- [My story bank: Thanos vision](../Leadership/my-stories/03-thanos-metrics-platform-vision.md) — the four-minute version
- [Architecture review playbook](../Architecture/architecture-review-playbook.md) — the review method this design would be held to
- [Observability engineering](../Development/processes/observability-incident-continuous-improvement.md) — the incident and SLO context

---

*Calibrated to: Principal Engineer platform rounds — 30M series, 130 GB/day, one silent singleton, and an adoption path that required no cutover.*
