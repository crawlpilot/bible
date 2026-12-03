# Story 01 — Observability Platform Migration (CloudWatch → OpenTelemetry)

**Source project:** [`Body_Of_Work/cloudwatch-to-opentelemetry-migration.md`](../../Body_Of_Work/cloudwatch-to-opentelemetry-migration.md)
**Status:** Draft. Every `[CONFIRM: …]` marker is a fact only you know. Replace or delete it before you rehearse.
**Primary themes:** Influence without authority · Creating org leverage · Frugality / cost ownership
**Secondary themes:** Long-term thinking · Dive deep · Setting standards

> **Honesty rule.** Every number and every person in this story must be real. Interviewers at Anthropic explicitly weigh honesty, and FAANG bar raisers probe until a borrowed detail breaks. If a figure below is an estimate, say "roughly" in the room.

---

## The 30-second version (use as an opener or in a "tell me about yourself")

*"Our 40-plus services across 6 teams each wrote telemetry straight to CloudWatch. That made observability expensive, fragmented and impossible to govern centrally. I proposed and led a move to an OpenTelemetry Collector as a single control plane. Over about 16 weeks we cut observability spend by roughly 78%, from about $5.6K to $1.2K a month, took incident correlation from 15–20 minutes to 2–3, and turned 'add a new backend' from 40 PRs into one config change."*

---

## Version A — "Tell me about a time you drove a change across teams you didn't manage"

### S — Situation
- 40+ services, 6 teams, all emitting telemetry directly via the CloudWatch SDK and X-Ray SDK.
- Symptoms: ~14,200 billable CloudWatch metric streams, ~$5.6K/month spend growing faster than service count, metrics/logs/traces in three disconnected consoles, 15–20 minutes to correlate signals during a P1.
- Trigger: `[CONFIRM: what made this urgent — a surprise bill? a painful incident? a team asking for Grafana?]`
- My role: `[CONFIRM: title and team — e.g. "Staff engineer on the platform team; none of the 6 service teams reported to me"]`

### S — Strategy
The insight was that this was an **architecture problem, not a behaviour problem**. Teams weren't careless. The cost of a high-cardinality dimension was invisible at the point of writing code. Asking 6 teams to "be careful" would fail. So the strategy was to:
1. **Move the decision point.** Separate *what* teams instrument (theirs) from *where and how* it is routed (platform's) with a Collector in between.
2. **Make adoption cheaper than staying put.** Auto-instrumentation and dual-emit meant teams changed almost no code until the final phase.
3. **Lead with their pain, not mine.** Cost mattered to leadership; correlation time mattered to on-call engineers; Grafana mattered to the two teams already asking for it.

### T — Task
- Own the technical design and the migration plan end-to-end.
- Get 6 teams to adopt a new SDK and remove CloudWatch calls they owned, without authority over their roadmaps.
- `[CONFIRM: who you had to convince — EM of each team? a director holding the budget? an SRE lead attached to CloudWatch alarms?]`

### A — Action
1. **Quantified the problem per team.** `[CONFIRM: did you actually build a per-team cost breakdown? If yes, say how.]` Showing each team its own bill turned an abstract platform ask into a concrete one.
2. **Wrote the design + ADRs** (DaemonSet vs sidecar, tail-based sampling, keeping CloudWatch for AWS-native alarms, managed Prometheus over self-hosted). Keeping CloudWatch for alarms was a deliberate concession to the SRE concern that native ECS/RDS alarms would be lost.
3. **De-risked with a 4-phase rollout**:
   - Weeks 1–4: dual-emit + passthrough Collector, prove parity, no behaviour change.
   - Weeks 5–8: turn on filtering, cardinality control and routing. First cost drop shows on the bill.
   - Weeks 9–12: teams delete CloudWatch SDK calls.
   - Weeks 13–16: Grafana dashboards, Tempo traces, runbooks updated.
4. **Made the platform team the only gate.** Collector config lives in one repo; service teams propose routing changes by PR; platform reviews for cost and cardinality. Governance by construction, not by code review.
5. **Monitored the monitor.** Alerts on Collector dropped points, export failures and memory pressure, because a central pipeline is also a central point of failure.
6. `[CONFIRM: one moment of real resistance and how you handled it — this is the part interviewers remember.]`

### R — Result
| Metric | Before | After |
|---|---|---|
| Observability spend | ~$5,600/mo | ~$1,180/mo (≈78% lower) |
| CloudWatch metric streams | 14,200 | 1,800 |
| Time to correlate metric → trace → log in an incident | 15–20 min | 2–3 min |
| Time to add a backend | 2–3 weeks, 40 PRs | 1 day, 1 config PR |
| Services on naming convention | ~40% | 100% |

- **Organizational result:** `[CONFIRM: did it become the default for new services? did other orgs adopt the Collector config? did it outlive your involvement?]`

### Reflection (always have one)
*"If I did it again I'd put a cardinality budget per team in place from day one instead of only dropping attributes centrally. Dropping attributes silently surprised at least one team that relied on them."* `[CONFIRM or replace with your real lesson]`

---

## Version B — "Tell me about a time you saved significant cost" (Amazon: Frugality; Meta: impact)

Same project, different spine. Lead with the bill:
- **S:** Observability spend ~$5.6K/mo and growing super-linearly; one metric alone could produce 960 billable streams because of 5 dimensions.
- **S (strategy):** Three levers, each from first principles of the pricing model: (1) aggregate away dimensions before CloudWatch, (2) route high-cardinality engineering metrics to managed Prometheus, priced per sample not per stream, (3) drop noise such as health checks (~86K data points/min nobody used). Tail sampling for traces: keep 100% errors and slow traces, ~2–5% of the rest.
- **R:** ≈78% reduction **without reducing what engineers could see**. Trace signal density went up, because we kept exactly the traces that matter.
- **Scale caveat to volunteer:** the dollar figure is modest at this company's scale. The principal-level point is that the cost curve changed shape: spend now grows with value, not with service count × dimensions.

---

## Deep-dive script (Anthropic project deep dive · FAANG hiring manager round)

Expect 30–45 minutes on this. Prepare to whiteboard the before/after diagram from memory.

| Likely probe | Your answer in one line | Where to look |
|---|---|---|
| Why DaemonSet on EKS but sidecar on ECS? | ECS has no DaemonSet; DaemonSet is 1 collector per node (≈10× less overhead), at the cost of a node-level blast radius | Body_Of_Work ADR 1 |
| What happens when the Collector falls over? | `memory_limiter`, batching, SDK retry buffers; alerts on dropped and failed points; `[CONFIRM: did you ever lose data?]` | Collector health alerts |
| Why tail-based, not head-based, sampling? | Head decides before you know it's an error; tail keeps all errors/slow traces; cost is memory for `decision_wait` (10s) | ADR 2 |
| Tail sampling needs all spans of a trace on one collector. How? | `[CONFIRM: did you use a load-balancing exporter keyed on trace ID? If not, this is a known gap. Say so.]` | |
| How did you prove parity before cutover? | 4 weeks of dual-emit, compare series | Phase 1 |
| Why not just move to Datadog? | Would repeat the lock-in; OTel keeps the exit cheap; Datadog is now one exporter | Decoupling table |
| PII in logs? | Custom Go processor redacts card numbers centrally | Extension points |
| What would you do at 10× scale? | Gateway tier of collectors behind the agents, Kafka buffer between tiers, per-tenant cardinality budgets | |
| What went wrong? | `[CONFIRM: pick one real thing]` | |

---

## Question → this story

| Question | Use version |
|---|---|
| Drove change without authority | A |
| Saved cost / did more with less | B |
| Long-term vs short-term trade-off | A (accepted 4 weeks of double cost to de-risk) |
| Set a technical standard | A (naming conventions, cardinality rules enforced in the Collector) |
| Tell me about a technical decision you're proud of | A + ADRs |
| Project deep dive | Deep-dive script |
