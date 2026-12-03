# Story 03 — Owning the Vision for a Global Metrics Platform (Thanos)

**Source project:** [`Body_Of_Work/thanos-global-metrics-platform.md`](../../Body_Of_Work/thanos-global-metrics-platform.md)
**Status:** Draft. Every `[CONFIRM: …]` marker is a fact only you know. Replace or delete it before you rehearse.
**Primary themes:** Technical vision · Ambiguity · Influence without authority · Phased delivery
**Secondary themes:** Think big · Platform thinking · Sequencing under uncertainty

> **Honesty rule.** Every number and every person must be real. If a figure is an estimate, say "roughly".

---

## The 30-second version
*"Every one of our ~`[CONFIRM: 40]` clusters ran its own Prometheus. There was no global view, about 15 days of history, and data gaps whenever a pod restarted. Nobody owned fixing it. I wrote a 2–3 year vision for a shared metrics platform, chose Thanos because teams could adopt it cluster by cluster without a cutover, and rolled it out in five phases, each with its own success metric. We went from ~30 team-run stacks to one platform with 2 years of tiered retention and global queries under 5 seconds."* `[CONFIRM numbers]`

---

## Version A — "Tell me about a technical vision you set and drove" / "an ambiguous problem with no owner"

### S — Situation
- `[CONFIRM: company context, number of clusters, regions, teams]`
- Each team ran its own Prometheus: no cross-cluster view, ~15-day retention, single replicas with gaps on restart, vertical scaling limits causing OOMs during incidents.
- **Ambiguity:** observability belonged to everyone and therefore no one. SRE, the platform team and product teams each owned a piece. `[CONFIRM: what made you pick it up, e.g. an incident you couldn't diagnose across regions?]`

### S — Strategy
1. **Agree on the destination before the design.** I wrote a vision with one sentence everyone could repeat (*any engineer, any service, any cluster, up to 2 years, under 5 seconds, without running infrastructure*) and 5 principles that settled later arguments in advance.
2. **Pick the architecture that minimises adoption risk, not the most elegant one.** Thanos sidecar mode let each cluster join by adding a component, with no change to how teams collected metrics and no big-bang cutover.
3. **Slice the work so every phase pays for itself.** Global view first (the pain everyone felt), long-term storage second, performance third, self-serve fourth, governance last, once teams trusted the platform.

### T — Task
- Own the vision, architecture and phased plan. `[CONFIRM: team you led or coordinated, e.g. "3 platform engineers + 2 SREs, none reporting to me"]`
- Win funding phase by phase from `[CONFIRM: VP Eng / infra leadership]`.
- Bring ~30 product teams onto the platform without a mandate.

### A — Action
1. **Discovery:** interviewed `[CONFIRM: N]` teams and inventoried every Prometheus. The data reframed the ask from "monitoring is annoying" to "we can't answer basic cross-region questions during incidents".
2. **Build vs buy:** compared Thanos, Cortex/Mimir, VictoriaMetrics and managed options in an RFC. Thanos won on incremental adoption and on keeping alerting local, so a central outage can't blind a cluster. `[CONFIRM: the managed-option figure you used]`
3. **Pilots:** started with the 2 teams in the most pain and published their before/after.
4. **Made the platform the easy path:** a GitOps template that gave a team HA Prometheus + global query in one PR, while their old Grafana kept working.
5. **Designed for failure up front:** HA pairs deduplicated at query time, a single Compactor per bucket with a halt alert, Query Frontend caching before scaling gateways.
6. `[CONFIRM: one real moment of resistance, e.g. a team refusing cardinality limits or an SRE lead wanting a managed service, and how you resolved it]`

### R — Result
`[CONFIRM every number]`
- ~30 team-run stacks → 1 shared platform; onboarding a cluster went from days of ops work to one PR.
- Retention 15 days → 2 years (raw 30d, 5m 1y, 1h 2y).
- Global queries p95 < 5 s for 7-day ranges; ~0 data gaps from restarts.
- `[CONFIRM: org-level outcome, e.g. global SLOs for top N services, MTTD change, cost per million series, platform outlived your involvement]`

### Reflection
*"I'd bring per-team cardinality budgets into phase 1. Adding limits after teams were used to freedom was the hardest conversation of the project."* `[CONFIRM or replace]`

---

## Version B — "Tell me about a long project you delivered in phases"
Same project, with the phase table as the spine. For each phase give the exit criterion and the risk it retired. Emphasise that **any phase could have been the last** and still left the company better off. That is how you de-risk a multi-quarter platform bet for leadership.

---

## Deep-dive script

| Likely probe | Your answer in one line |
|---|---|
| How does dedup of HA pairs work? | Both replicas carry a `replica` external label; the Querier drops it and merges series on read; the Compactor's vertical compaction merges on disk |
| Why sidecar instead of remote_write everywhere? | Keeps ingestion and alerting local; adoption without cutover; central outage can't blind a cluster. Receive only for edge |
| What is the Compactor's failure mode? | Singleton per bucket; halts on overlapping blocks, which silently stops retention and downsampling. Alert on `thanos_compact_halted`, never run two |
| How does downsampling help, and what does it lose? | 5m/1h aggregates make year-long queries ~40× cheaper; spikes shorter than the window disappear from old data |
| Store Gateway runs out of memory. What do you do? | Shard by time and hash, lazy index headers, cap series per query, cache in front |
| Expensive query takes down the Querier? | Query Frontend splits by day + caches; per-query series/sample limits; per-tenant concurrency |
| Why not Mimir? | `[CONFIRM: your real reason at the time]`; would reconsider for remote_write-first new clusters today |
| Capacity math? | ~30M series at 30s ≈ 1M samples/s; ~1.5 B/sample ≈ 130 GB/day raw; object storage is cheap, RAM and queries are the cost |
| What went wrong? | `[CONFIRM: pick one real thing]` |

---

## Question → this story

| Question | Use version |
|---|---|
| Set a technical vision / long-term thinking | A |
| Ambiguous problem with no owner | A |
| Drove adoption without authority | A (actions 3–4) |
| Delivered a large project in phases | B |
| Build vs buy decision | A, action 2 + ADR 1 |
| Project deep dive | Deep-dive script |
