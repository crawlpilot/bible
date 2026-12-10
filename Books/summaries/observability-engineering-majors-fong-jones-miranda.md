# Observability Engineering

> **One-line tension.** Monitoring tells you that something broke. Observability lets you ask why about a request you never anticipated, without shipping new code.

**Book card:** Charity Majors, Liz Fong-Jones, George Miranda · O'Reilly, 2022 · Site reliability and production systems · **Tier B** · **60 sec / 10 min / 45 min**
**Best for:** reliability rounds, incident-leadership stories, SLO design, and the observability section of any system design.
**Skip if:** You need a vendor comparison or a metrics tutorial. Read the [observability stack ADR](../../Architecture/decisions/adr-observability-stack-selection.md) for tool selection.
**Prerequisites:** [SLO definition process](../../Development/processes/slo-definition-process.md) · [Incident response playbook](../../Development/processes/incident-response-playbook.md) · [DDIA](designing-data-intensive-applications-kleppmann.md)

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The four clusters
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State why pre-aggregated metrics cannot debug a novel failure |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Design wide events, traces, SLOs, and an incident process |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend sampling, burn-rate alerting, and mitigation under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Monitoring answers questions you already knew to ask: pre-aggregated metrics for known failure modes. The failures that matter are novel combinations, and pre-aggregation collapses the high-cardinality fields, such as `user_id`, that identify the failing request.

### The Central Claim

A system is observable when you can infer its state from its outputs without shipping new code. The unit is the wide structured event: one event per unit of work with the fields that explain it, stored raw and queried at read time.

### The Mechanism in Three Moves

1. **Emit wide events and trace context.** Build it through the request, emit it at the end, and propagate W3C `traceparent` across hops.
2. **Define reliability from the user's side.** Define the SLI as good events over total events, set an SLO, and alert on burn rate across multiple windows.
3. **Operate the feedback loop.** Mitigate before root cause, keep a runbook per alert, and run blameless post-mortems with specific, owned, dated actions.

### The Strongest Counterargument

High-cardinality storage costs more than pre-aggregated metrics, and tail-based sampling needs a collector tier. The answer: sample by outcome, keep every error, and treat the spend as the price of debuggability. Start with structured events and one SLO.

### One Sentence

Keep the raw event, define good from the user's side, and alert on budget burn rate.

> [!IMPORTANT]
> The central decision: one wide event per request, queried at read time.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Error budget at 99.9% | 43.8 min/month | The budget is the concrete allowance that makes reliability a product conversation. |
| Burn rate that pages | 14.4× | Exhausts a 30-day budget in about 2 hours, so it warrants a page. |
| Maturity levels | 6 | Level 0 is SSH and grep; level 5 is SLOs, burn-rate alerting, and chaos. |
| Mitigation steps | 6 | The ordered ladder from rollback to hotfix decides MTTR. |
| Golden signals | 4 | Latency, traffic, errors, saturation frame any service dashboard. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Wide structured event] -->|joins by| B[Trace]
    B -->|queried at read time| C[High-cardinality store]
    C -->|measures| D[SLI and SLO]
    D -->|spends| E[Error budget]
    E -->|triggers| F[Burn-rate alert]
    F -->|starts| G[Mitigation and post-mortem]
    G -.->|improves| A

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A,G write
    class B,C,D read
    class E storage
    class F risk
```

The loop closes at the left: the post-mortem changes what the next deployment instruments. A pipeline that stops at alerting learns nothing.

### The Three Hard Problems

| Problem | The naive answer | The principal answer |
|---|---|---|
| Cardinality | Add `user_id` as a metric label | Store raw events and group by any field at query time |
| What to alert on | Page when the error rate crosses a fixed threshold | Page on burn rate sustained across a short and a long window |
| What to do first | Find the root cause, then fix it | Mitigate with rollback or a feature flag, restore service, then investigate |

## The 10-Minute Tour

Four clusters: telemetry, reliability economics, incident practice, and culture.

### Cluster 1 — Telemetry: Wide Events and Traces (Parts 1–3)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Monitoring versus observability | Known failure modes versus arbitrary questions | Choosing an instrumentation strategy | Calling a dashboard "observability" |
| Wide structured event | One JSON event per unit of work, all context fields | Every request, job, and transaction | Emitting partial events mid-request |
| Distributed trace | A DAG of spans sharing a `trace_id` | Any multi-service request | Logging correlation IDs without spans |
| Tail-based sampling | Decide after the trace completes | High-volume systems where errors matter | Head sampling at 1% on a P999 investigation |

<details>
<summary>Reference tour — definitions, cardinality, the wide event, traces, and sampling</summary>

#### What observability is

The control-systems definition: a system is observable if its internal state can be inferred from its external outputs. Applied to software, the question is whether you can understand what any individual request did, end to end, from the telemetry the system emits.

Monitoring is a system of predefined metrics, dashboards, and alert thresholds built around known failure modes. It works when you have seen the failure before. It cannot answer questions about failure modes nobody anticipated, because at scale the interesting failures are novel combinations that never trigger a predefined alert, or trigger it too late.

The observability question: "Can I understand what is happening in my system, for any arbitrary user, at any point in time, without shipping new code?" If the answer is "I would have to add more logging for that," the system is not observable.

#### The cardinality problem

Traditional time-series databases such as Prometheus, Graphite, and InfluxDB store a metric name plus a label set as a series:

```text
http_request_duration_seconds{service="checkout", endpoint="/order", status="200"} = [...]
```

Every unique label combination is a separate series. Adding `user_id` as a label would create millions of series, and most monitoring systems crash or run out of memory at around 10 million series. Dashboards therefore cannot segment by `user_id`, `order_id`, `session_id`, or `experiment_variant`.

The most actionable bugs are specific: "users on iOS 17 with 3 or more items in the cart who use Apple Pay are getting timeouts." Pre-aggregated metrics cannot surface that cohort.

The high-cardinality solution is to stop pre-aggregating, store raw structured events, and query them at read time. Honeycomb is the book's example: a columnar event store with full `GROUP BY` across any field at query time.

#### The wide structured event

A wide structured event is one JSON object per unit of work, containing every field relevant to understanding that work. A narrow log line says only "timeout processing order." A wide event carries the request and its outcome:

```json
{
  "timestamp": "2024-01-15T14:23:01.234Z",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7",
  "service": "payment-service",
  "version": "2.3.4",
  "env": "production",
  "region": "us-east-1",
  "user_id": "user-789012",
  "session_id": "sess-abc123",
  "order_id": "order-456789",
  "amount_usd": 847.50,
  "cart_item_count": 12,
  "user_country": "US",
  "user_plan_tier": "premium",
  "payment_provider": "stripe",
  "payment_method_type": "apple_pay",
  "feature_flag_checkout_v2": true,
  "duration_ms": 3042,
  "error": true,
  "error_type": "upstream_timeout",
  "http_status": 504,
  "retry_attempt": 2,
  "db_query_count": 3,
  "db_duration_ms": 18,
  "cache_hit": false,
  "stripe_api_duration_ms": 2998,
  "stripe_error_code": "request_timeout"
}
```

That single event answers which user, which order, what amount, which plan tier, which payment provider and method, whether a feature flag was on, how long the Stripe call took, and whether the cache was warm.

Build the event through the request lifecycle, not at one point. Middleware adds `trace_id`, service, version, region, `user_id`, and `session_id`. Business logic adds `order_id`, `amount_usd`, `cart_item_count`, and `payment_provider`. The outcome adds `duration_ms`, `http_status`, `error`, `db_query_count`, and `stripe_api_duration_ms`. Emit once at request end.

```python
# Middleware: common request context
event = {
    "trace_id": get_trace_id(),
    "service": "payment-service",
    "version": os.getenv("SERVICE_VERSION"),
    "region": os.getenv("AWS_REGION"),
    "user_id": request.user.id,
    "session_id": request.session_id,
}

# Business logic: domain context
event.update({
    "order_id": order.id,
    "amount_usd": order.total,
    "cart_item_count": len(order.items),
    "payment_provider": payment.provider,
})

# After the operation: outcome
event.update({
    "duration_ms": elapsed_ms,
    "http_status": response.status_code,
    "error": response.is_error,
    "db_query_count": db.query_count,
    "stripe_api_duration_ms": stripe_call_duration,
})

telemetry.emit(event)
```

Never emit partial events mid-request; they create phantom signals.

#### Distributed tracing

A trace is a directed acyclic graph of spans connected by parent-child relationships and sharing a `trace_id`. Each span is a wide event for one unit of work.

```text
trace_id: 4bf92f3577b34da6a3ce929d0e0e4736
│
├── Span: API Gateway [12ms]  (span_id=aaa, parent=none)
│
└── Span: OrderService.processOrder [835ms]  (span_id=bbb, parent=aaa)
    ├── Span: InventoryService.reserve [43ms]  (span_id=ccc, parent=bbb)
    │   └── Span: Redis.SET [2ms]  (span_id=ddd, parent=ccc)
    │
    └── Span: PaymentService.charge [789ms]  (span_id=eee, parent=bbb)
        ├── Span: PostgreSQL.SELECT [7ms]  (span_id=fff, parent=eee)
        ├── Span: Stripe.POST /charges [771ms]  ← BOTTLENECK  (span_id=ggg, parent=eee)
        └── Span: PostgreSQL.INSERT [11ms]  (span_id=hhh, parent=eee)
```

Context propagation uses the W3C standard header `traceparent: 00-{trace_id}-{parent_span_id}-{flags}`. Every service reads it, creates a child span, and forwards it downstream.

Trace-first debugging: find a representative failing trace by `error=true` or duration above threshold, open the waterfall, identify the widest span, read its fields, compare a slow trace with a fast one, and form a hypothesis from the diff. This replaces SSH, grep, and mentally reconstructing the request.

#### Sampling

At 50,000 requests per second, storing every trace is cost-prohibitive.

| Strategy | Mechanism | Weakness |
|---|---|---|
| Head-based | Random N% at the entry point, decision propagated downstream | A 1% sample misses 99% of P999 requests |
| Tail-based | Buffer all spans until the root completes, then decide | Needs a trace aggregation buffer such as the OTel Collector tail-sampling processor |
| Exemplar-based | Store one trace per histogram bucket (P50, P95, P99, P999) | Minimal storage, representative but sparse |

Tail-based sampling keeps every trace with `error=true` or duration above the P95 threshold and samples normal traces at 1–10%. The authors strongly prefer it because it preserves the interesting events. Prometheus exemplars attach a `trace_id` to a specific histogram observation.

</details>

### Cluster 2 — Reliability Economics: SLI, SLO, Error Budget (Part 4)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| SLI | Good events divided by total events over a window | Defining reliability for any user path | Defining "good" from system internals |
| SLO | A target for the SLI over a rolling window | Committing to a reliability level | Setting 99.999% without funding the work |
| Error budget | 1 minus the SLO target | Trading velocity against reliability | Treating the budget as optional |
| Burn-rate alert | Current error rate divided by the SLO error rate | Paging on user impact | Alerting on raw error count |

<details>
<summary>Reference tour — the SLI chain, the budget policy, burn rate, and SLO culture</summary>

An SLI is a ratio of good events to total events. A good checkout request, for example, returns HTTP 2xx in under 2 seconds. "Good" must be defined from the user's perspective.

An SLO is a target for the SLI, such as "99.9% of checkout requests are good over a 30-day rolling window." Measure the current SLI first: "we achieve 99.7% today, we will target 99.9%." Do not set 99.999% without understanding the operational investment.

```text
Error budget = 1 − SLO target
99.9% SLO → 0.1% error budget → 43.8 minutes/month
Budget remaining = budget − budget consumed this window
Budget consumed  = (1 − current SLI) × window duration
```

The error budget policy is the written contract between engineering and product:

| Budget state | Action |
|---|---|
| More than 50% remaining | Ship freely; feature velocity |
| 10–50% remaining | Raise the review bar on reliability-affecting changes |
| Less than 10% remaining | Freeze non-critical deploys; prioritize stability |
| Exhausted | Incident mode; halt non-critical changes and put capacity on reliability |

Alert on the rate of consumption, not the remaining budget:

```text
Burn rate = current error rate / SLO error rate
SLO 99.9% → SLO error rate 0.1%
1.44% error rate → 14.4× burn → 30 days / 14.4 ≈ 2 hours to exhaust → page immediately
0.6% error rate  → 6× burn   → 5 days to exhaust → ticket and async notification
```

Multi-window alerting requires the burn rate to be sustained over both a short window (5 minutes) and a long window (1 hour). Short only produces false positives on transient spikes; long only alerts too slowly on a fast burn.

| Traditional uptime culture | SLO culture |
|---|---|
| "We must achieve 100% uptime" | "We have 43.8 minutes of budget; spend it deliberately" |
| Reliability is the ops team's problem | Reliability is a shared product and engineering concern |
| Post-mortems are blame sessions | The budget shows product explicitly chose the risk |
| Alerts at arbitrary thresholds | Alerts when user experience degrades against the SLO |
| Hero culture and firefighting | Systematic elimination of reliability debt |

</details>

### Cluster 3 — Incident Practice: On-Call, Response, Post-Mortem (Parts 5–6)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Code owners on call | The people who write the code carry the pager | Every production service | A separate team owns all alerts |
| Severity ladder | Impact determines page urgency and comms | Every incident | One severity for everything |
| Incident roles | IC, technical lead, comms lead, scribe | Multi-team incidents | The IC debugging |
| Mitigation hierarchy | Rollback before root cause | Any active incident | Debugging with exploratory changes |

<details>
<summary>Reference tour — on-call, severity, roles, mitigation, post-mortem, runbooks</summary>

The authors argue that the people who write the code should be on call for it. The feedback loop makes them feel missing runbooks, noisy alerts, dashboards that do not explain the failure, and manual toil. Without it, observability is added by operations after the engineer has moved on.

| Level | Impact | Response |
|---|---|---|
| SEV-0 | Complete outage, all users, zero functionality | Immediate; CEO-level communication |
| SEV-1 | Major degradation, more than 20% of users, SLO exhausted | Page on-call within 5 minutes |
| SEV-2 | Partial degradation, less than 20% of users, SLO at risk | Page within 30 minutes |
| SEV-3 | Minor, workaround available, no SLO impact | Business hours |
| SEV-4 | Cosmetic | Next sprint |

Roles: the incident commander owns the process, coordinates roles, communicates status, and declares resolution, but does not investigate. The technical lead owns investigation and mitigation, and does not write status updates. The comms lead writes the external status page and stakeholder updates and paces the cadence. The scribe records the timeline in real time: what was done, when, by whom, and with what outcome.

Mitigate before you fully understand root cause. MTTR is the priority:

```text
1. Rollback the deploy       (< 5 min with mature CI/CD)
2. Disable the feature flag  (< 1 min)
3. Shift traffic away from the affected region or instance
4. Trip the circuit breaker or degrade gracefully on the failing dependency
5. Scale up if the cause is saturation
6. Hotfix and deploy         (30+ min, last resort during the incident)
```

Anti-patterns: "I need the root cause before I mitigate"; debugging in production with exploratory code changes, which widens the blast radius; and not asking "what changed?" first.

A blameless post-mortem assumes engineers acted with the best information they had inside the system they inherited. If human error caused the incident, the system allowed that error to cause damage, so fix the system. Blameless is not consequences-free: engineers remain accountable for post-mortem quality and follow-through. Without blamelessness, engineers under-report near-misses, hide mistakes, and avoid owning high-risk systems.

```markdown
## Impact
- Users affected (N users, N%, or a named cohort)
- Revenue impact ($X estimated)
- SLO: [name] burned [X%] of the monthly error budget
- External: status page posted, customer escalations

## Timeline (timestamped, factual, chronological)
| Time (UTC) | Event |
|-----------|-------|
| HH:MM | what happened, by whom, outcome |

## Root Cause
One precise paragraph: the technical change plus the process or testing gap
that let it reach production.

## Contributing Factors
Systemic issues, each a potential action item.

## Action Items
| Action | Owner | Due Date | Priority |
|--------|-------|----------|----------|
| specific, testable action | @person | YYYY-MM-DD | P1/P2/P3 |

## What Went Well
Fast rollback, good alert coverage, clear communication, trace-first debugging.

## Lessons Learned
Two or three takeaways that generalize beyond this incident.
```

Action items must be specific ("add Stripe latency simulation with P95 400 ms and P99 1200 ms to staging"), owned by one named person, dated, and testable.

Every production alert needs a runbook. It contains: what the alert means in plain language; numbered immediate actions; ready-to-paste diagnostic queries; common causes and resolutions; an escalation path with a time limit; and links to related runbooks. Anti-patterns: written by someone who was never on call for it, broken links (worse than no runbook because they create false confidence), "check the dashboard" without naming the dashboard or the signal, and no escalation path.

</details>

### Cluster 4 — Culture and Maturity (Part 7)

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Maturity model | Six levels from SSH and grep to proactive reliability | Assessing a team honestly | Claiming level 5 with no error budget |
| Observability-driven development | Instrument alongside the feature, canary at 1%, watch the SLO | Every feature launch | Adding telemetry after the incident |
| SLO conversation | Convert reliability into risk and time | Product prioritization | Using the SLO as a status-page slogan |

<details>
<summary>Reference tour — maturity model, ODD, and the SLO conversation</summary>

| Level | Characteristics |
|---|---|
| 0: No observability | SSH to production and grep logs; "works on my machine" |
| 1: Basic monitoring | Uptime checks, CPU and memory alerts, application error rate |
| 2: Structured logging | JSON logs, ELK or Loki, queries by service and status |
| 3: Distributed tracing | Trace context propagated, waterfall view, latency attribution |
| 4: High-cardinality observability | Wide events, arbitrary `GROUP BY` at query time, unknown failures debuggable |
| 5: Proactive reliability | SLOs with error budgets, burn-rate alerting, canary analysis, chaos engineering |

The FAANG principal expectation is ownership of the level 4 to level 5 journey.

Observability-driven development: before shipping, define what "working" means and which SLI measures it; during development, instrument with structured events and test in staging with real tooling rather than print statements; canary to 1% of traffic, run the SLO query, and proceed if the burn rate is normal for 30 minutes; after launch, check the SLI for the first week.

The SLO is a conversation framework. Engineering to product: "We have 43.8 minutes of budget; the new payment flow has a 30% chance of burning 20 minutes. Do we spend it?" Product to engineering: "It is the Q3 priority; we accept the risk, so make rollback under 5 minutes." Engineering to leadership: "We burned 95% of the budget in 10 days; we need to freeze feature work and stabilize the payment service." This is a risk conversation, not a downtime report.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Wide event schema | Any request-serving service | A batch job with no per-request identity | Fields added ad hoc, so queries miss the cohort |
| Trace-first debugging | Latency or error localized to a request path | A capacity or config problem with no trace | Spans without the fields needed to explain the delay |
| Tail-based sampling | High volume where errors and slow traces matter | Trace volume is low enough to keep everything | A buffer too small, so slow traces are dropped |
| SLI and SLO | A user-facing service with a measurable good event | An internal batch job without a user SLA | An SLO nobody measures or enforces |
| Burn-rate alerting | Every SLO-backed page | A metric with no error budget | Single-window alerts that flap |
| Severity ladder | Every incident process | A single-team, single-service minor bug | Everything is SEV-1, so nothing is |
| Blameless post-mortem | Every SEV-0 to SEV-2 | Never; it is the learning mechanism | Vague action items that never close |
| Runbook per alert | Every production alert | An alert nobody can act on | Broken links and no escalation path |

### Choose the Sampling Strategy

> **Question:** A checkout service runs at 50,000 requests per second. The on-call engineer needs every failed and slow trace, and cost forbids storing everything. Which sampling strategy?

| Option | Choice |
|---|---|
| **A** | Head-based sampling at 1% at the edge |
| **B** | Head-based sampling at 100% for all requests |
| **C** | Tail-based sampling that keeps every error and every trace above P95, then samples the rest at 1–10% |
| **D** | Exemplars only, one trace per histogram bucket |

<details>
<summary>Reveal the answer</summary>

**C.** Tail-based sampling decides after the root span completes, when the trace's duration and error status are known, so it keeps the traces an investigator needs. It requires buffering spans in a collector such as the OTel Collector. Head-based 1% loses 99% of P999 requests before anyone knows they were slow; 100% is cost-prohibitive at 50K requests per second; exemplars are a useful complement for histograms but too sparse to debug a specific cohort.

</details>

## Apply It

**Answer skeleton:** wide event fields → trace → SLI and SLO → burn-rate alert → mitigation → post-mortem action.

### Scenario 1 — The Cohort Timeout

> **Predict:** Checkout P99 doubles for 40 minutes. The dashboard shows a 2% error rate and nothing else. How do you find the affected users?

<details>
<summary>Reveal the model answer</summary>

Query the raw wide events, not the pre-aggregated metric. Filter `service=checkout`, `error=true`, and `duration_ms > threshold`, then group by `user_country`, `user_plan_tier`, `payment_provider`, `payment_method_type`, `feature_flag_checkout_v2`, and `cart_item_count`. The book's example cohort is iOS 17 users with 3 or more cart items paying with Apple Pay. Open a representative trace, find the widest span, and compare it with a fast trace: the diff might show `stripe_api_duration_ms` at 2,998 ms while `db_duration_ms` is 18 ms. That points at the payment provider, not the database.

**What earns the point:** grouping at query time and using the trace waterfall to localize the delay.

</details>

### Scenario 2 — The Budget Is Gone

> **Predict:** It is day 10 of a 30-day window and 95% of the error budget is consumed. Product wants to ship a risky payment change. What happens under the policy, and what do you say?

<details>
<summary>Reveal the model answer</summary>

At 95% consumed, the policy is in the "less than 10% remaining" band: freeze non-critical deploys and prioritize stability work. If the budget is fully exhausted, the service enters incident mode and all non-critical changes stop. Say it in risk language: "We have about 2 minutes of the monthly budget left; this change has a 30% chance of burning 20 minutes. We can ship after the payment service is stable or after we renegotiate the SLO with product." The SLO is a contract, not an obstacle.

**What earns the point:** citing the policy band and converting the budget into a product risk decision.

</details>

### Scenario 3 — The Bad Deploy

> **Predict:** A deploy starts returning 504s from the payment path. The root cause is unknown. What is the first action, and in what order do you proceed?

<details>
<summary>Reveal the model answer</summary>

Ask "what changed in the last 30 minutes?" The deploy is the answer. Roll back first (under 5 minutes with mature CI/CD) or disable the feature flag (under 1 minute); do not investigate with exploratory changes in production. Then verify restoration: the SLO metrics should be normal for at least 15 minutes. Communicate on the status page at T+5, T+15, T+30, and resolution. Afterward, write the blameless post-mortem with a timestamped timeline, one precise root cause, contributing factors, and action items that are specific, owned by one person, and dated.

**What earns the point:** mitigate before root cause, verify recovery, then close the loop with action items.

</details>

## The 45-Minute Defense

### Checkpoint 1 — Why Not Metrics

<details>
<summary>Why can a pre-aggregated metric not answer "which users are affected"?</summary>

Every unique label combination is a separate time series. Adding a high-cardinality label such as `user_id` multiplies series into the millions, and most time-series stores fail around 10 million series. The aggregation happens at write time, so the dimension is gone by the time you ask. Raw wide events keep the fields and group at read time.

</details>

### Checkpoint 2 — Burn Rate

<details>
<summary>Why alert on burn rate instead of the remaining budget?</summary>

The remaining budget tells you what is left; the burn rate tells you how fast it is going. A 14.4× burn exhausts a 30-day budget in about 2 hours and deserves a page, while a 6× burn leaves 5 days and deserves a ticket. The rate is also comparable across services with different SLO targets, and multi-window evaluation suppresses transient spikes.

</details>

### Interview Simulator

#### Question 1 — How would you monitor this system?

<details>
<summary>Model answer</summary>

Start from the user path and define an SLI as good events over total events, for example 99.9% of checkout requests completing with HTTP 2xx in under 2 seconds over a 30-day window. Instrument one wide structured event per request with `user_id`, `trace_id`, `order_id`, feature flags, duration, error type, and dependency timings, and propagate W3C `traceparent` across every hop. Store the events in a high-cardinality store and sample tail-based, keeping every error and slow trace. Alert on burn rate over 5-minute and 1-hour windows. Dashboards cover the four golden signals: latency, traffic, errors, and saturation, with successful and error latency measured separately.

**What earns the point:** the SLI from the user's side, the wide event, and burn-rate alerting rather than a list of tools.

</details>

#### Question 2 — Walk me through debugging a latency issue in production.

<details>
<summary>Model answer</summary>

Ask what changed in the last 30 minutes, then find a representative slow trace and open the waterfall. The widest span is the bottleneck; read its wide-event fields for context, then compare a slow trace with a fast one and diff the fields. In the book's example, the Stripe call is 771 ms of an 835 ms order flow, so the payment provider is the suspect, not the database at 18 ms. Confirm with a query grouped by provider, method, and version. Mitigate first if users are affected: roll back, disable the flag, shift traffic, or trip the breaker.

**What earns the point:** trace-first localization plus a mitigation decision, not a tour of dashboards.

</details>

#### Question 3 — How do you build a culture of reliability?

<details>
<summary>Model answer</summary>

Make the people who write the code carry the pager, so missing runbooks, noisy alerts, and manual toil become their problem to fix. Define SLOs with error budgets and a written policy for each budget band. Use blameless post-mortems where the system is the defendant, but hold action items to a standard: specific, owned by one person, dated, and tracked. Every alert gets a runbook. Measure maturity honestly and fund the move from level 4 to level 5 rather than declaring it.

**What earns the point:** the feedback loop between ownership, SLOs, and post-mortem follow-through.

</details>

### Spot the Mistake

> **Scenario:** A team alerts when the error count exceeds 10 per minute, samples 1% of traces at the edge, has no runbook for the payment alert, and writes post-mortem action items as "improve testing, owner: payment team, due: soon."

<details>
<summary>Reveal the errors</summary>

1. A raw error count ignores traffic volume and the SLO; alert on burn rate over multiple windows.
2. Head sampling at 1% discards 99% of the slow and failed traces the investigator needs; use tail-based sampling and keep every error.
3. An alert without a runbook forces the on-call to rediscover the meaning and the first action under pressure.
4. "Improve testing" is not testable, "payment team" is not one person, and "soon" is not a date. Each action item needs a specific change, a named owner, and a due date.

</details>

### Teach-Back

> **Explain why the wide structured event beats a metric, without using the word "dashboard."**

<details>
<summary>Model answer</summary>

A metric aggregates at write time into a fixed label set, so every dimension you did not anticipate is gone before the incident. The wide event stores one row per request with all its context, and the query chooses the grouping at read time. That is what lets you discover that the failing cohort is iOS 17 users with three or more items paying by Apple Pay, a combination nobody predicted and no predefined alert covers. The cost is storage; the return is the ability to ask a new question without shipping code.

</details>

## Failure Modes

| Misapplication | What the user sees | Fix |
|---|---|---|
| Metrics only, no raw events | The team knows the error rate but not the cohort | Wide events with high-cardinality fields, queried at read time |
| Head sampling at 1% | Slow and failed traces are missing during the incident | Tail-based sampling that keeps errors and traces above P95 |
| Alert on the remaining budget | A fast burn pages late, after the budget is gone | Burn-rate alerts over 5-minute and 1-hour windows |
| Root cause before mitigation | A longer outage while the team investigates | Rollback or feature flag first, then investigate |
| A vague post-mortem action | The same incident recurs next quarter | Specific, owned, dated, and tracked actions |
| No runbook, or a broken link | The on-call improvises and escalates late | A runbook per alert with diagnostic queries and an escalation path |
| Partial events emitted mid-request | Phantom errors and double counting | Build context through the request, emit once at the end |
| Separate ops team owns all alerts | Instrumentation stays an afterthought | Code owners carry the pager |

## Flashcards

<details>
<summary>1. What is the difference between monitoring and observability?</summary>

Monitoring is predefined metrics, dashboards, and thresholds for known failure modes. Observability is the ability to ask arbitrary questions of production state, including failures nobody anticipated, without shipping new code.

</details>

<details>
<summary>2. Why is the wide structured event the unit of observability?</summary>

It stores one event per unit of work with every context field, so queries can group by any dimension at read time instead of losing dimensions to write-time aggregation.

</details>

<details>
<summary>3. What is the cardinality cliff?</summary>

Every unique label combination is a time series. High-cardinality labels such as `user_id` create millions of series, and most monitoring systems crash or run out of memory around 10 million.

</details>

<details>
<summary>4. What does a trace contain?</summary>

A directed acyclic graph of spans sharing a `trace_id`, with parent-child relationships. Each span is a wide event for one unit of work, and W3C `traceparent` propagates context across services.

</details>

<details>
<summary>5. Why prefer tail-based sampling?</summary>

The decision happens after the trace completes, so it can keep every error and every slow trace and sample the normal ones at 1–10%. Head sampling decides before it knows the outcome and misses rare P999 requests.

</details>

<details>
<summary>6. How large is the error budget at 99.9%?</summary>

0.1% of the window, which is 43.8 minutes per 30-day month.

</details>

<details>
<summary>7. What burn rate should page, and why?</summary>

A 14.4× burn rate. At that rate a 30-day budget is exhausted in about 2 hours, so a page is warranted; a 6× burn leaves about 5 days and can be a ticket.

</details>

<details>
<summary>8. What is the first diagnostic question in an incident?</summary>

"What changed in the last 30 minutes?" The most recent change is the most likely cause, and it is cheaper to check than to theorize.

</details>

<details>
<summary>9. What is the mitigation order?</summary>

Rollback, disable the feature flag, shift traffic, trip the circuit breaker or degrade, scale up, and only then hotfix. Restore service before understanding root cause.

</details>

<details>
<summary>10. What makes a post-mortem action item good?</summary>

It is specific and testable, owned by one named person, dated, and tracked to completion. "Improve testing, owned by the team, due soon" fails all four.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ OBSERVABILITY ENGINEERING — THE ONE-SCREEN MODEL                     │
├──────────────────────────────────────────────────────────────────────┤
│ 1 UNIT      Wide structured event: one per request, emitted at end   │
│ 3 MOVES     Instrument → SLO → operate the feedback loop             │
│ 1 QUESTION  Can I explain any user's request without new code?       │
├──────────────────────────────────────────────────────────────────────┤
│ TELEMETRY                                                            │
│ Monitoring: known failure modes, pre-aggregated, ~10M series cliff   │
│ Wide event: user_id, trace_id, flags, duration, error, dependencies  │
│ Trace: spans + W3C traceparent; widest span = bottleneck             │
│ Sampling: tail-based keeps errors + >P95, normal at 1–10%            │
├──────────────────────────────────────────────────────────────────────┤
│ RELIABILITY ECONOMICS                                                │
│ SLI = good / total, defined from the user's perspective              │
│ SLO 99.9% / 30 days → 0.1% budget → 43.8 min/month                   │
│ 14.4× burn → 2 hours to exhaust → page                               │
│ 6× burn → 5 days → ticket                                            │
│ Multi-window: 5 min AND 1 hour; policy by budget band                │
├──────────────────────────────────────────────────────────────────────┤
│ INCIDENT                                                             │
│ Ask "what changed?"; mitigate before root cause                      │
│ Rollback <5 min · flag <1 min · traffic · breaker · scale · hotfix   │
│ SEV-1 >20% users, page 5 min; SEV-2 <20%, page 30 min                │
│ IC, technical lead, comms lead, scribe                               │
│ Status page at T+5, T+15, T+30, resolution                           │
├──────────────────────────────────────────────────────────────────────┤
│ AFTERMATH                                                            │
│ Blameless, not consequences-free; the system is the defendant        │
│ Action items: specific, one owner, dated, testable, tracked          │
│ Every alert has a runbook with queries and an escalation path        │
│ Maturity 0 SSH/grep → 5 SLOs + burn rate + canary + chaos            │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You need the observability section of a system design to be defensible | You want a tool comparison; read the observability stack ADR |
| You lead or participate in incidents and want a shared vocabulary | You need a metrics or OpenTelemetry tutorial; use the vendor docs |
| You are designing SLOs, error budgets, or burn-rate alerts | You need the SRE framework's origin; read the Google SRE book first |

## Related

| Document | Connection |
|---|---|
| [DDIA](designing-data-intensive-applications-kleppmann.md) | Reliability and maintainability as system properties the book operates |
| [Building Secure and Reliable Systems](building-secure-reliable-systems-google.md) | Incident command, forensics, and blameless post-mortems from the security side |
| [SLO definition process](../../Development/processes/slo-definition-process.md) | Turning the SLI and SLO chain into an organizational process |
| [Incident response playbook](../../Development/processes/incident-response-playbook.md) | The roles, severity ladder, and mitigation ladder in practice |
| [Post-mortem template](../../Development/processes/post-mortem-template.md) | The document structure this book argues for |
| [On-call rotation design](../../Development/processes/on-call-rotation-design.md) | Code-owner on-call and sustainable rotations |
| [Observability stack ADR](../../Architecture/decisions/adr-observability-stack-selection.md) | Why a team chose its high-cardinality store |
| [SLO design guide](../../HLD/designs/slo-design-guide.md) | SLOs applied inside a system design |

## Confidence Check

- [ ] 1 — I recognize the terms: wide event, span, SLI, SLO, error budget
- [ ] 2 — I can explain why pre-aggregated metrics fail on a novel failure
- [ ] 3 — I can draw the telemetry-to-post-mortem loop
- [ ] 4 — I can choose an SLI, set a budget, and compute a burn rate
- [ ] 5 — I can defend sampling and mitigation choices under follow-ups
