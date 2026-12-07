# Architecture Review Playbook

> **Every architecture review ends with opinions. Few end with a decision that survives contact with production.**
>
> A review is not a presentation. It is a 90-minute forcing function that converts a diagram into ranked risks, named owners, and dates.

**Scale of the worked example:** 6M orders/day · 200 orders/s peak · p99 250 ms budget · 6 synchronous dependencies<br>
**Target:** Principal / Staff Engineer — any company that runs a design review<br>
**Use:** before a build starts, before a migration, and after an incident<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [ADR guide](decisions/README.md) · [Consistency models](distributed-systems/consistency-models.md) · [SLO design](../HLD/designs/slo-design-guide.md)

> [!NOTE]
> This page is a **method**, not a pattern catalog. The patterns are everywhere else in this folder. What is missing from most engineers' toolkit is the procedure that turns a design into a defensible decision — and the discipline to write down what would reverse it.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) + [The 12 questions](#the-12-questions) | Run a review that produces findings |
| **⏱️ 10 minutes** | [Level 1](#level-1--why-reviews-fail) + [Level 2](#level-2--the-90-minute-procedure) | Facilitate a 90-minute review |
| **🧠 45 minutes** | The full page + [worked review](#level-3--a-worked-review) | Defend a risk ranking with numbers |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The 12 questions
- [ ] Quality attribute scenarios
- [ ] The 90-minute procedure
- [ ] Worked review
- [ ] Sensitivity and trade-off points
- [ ] Fitness functions
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Most design reviews are demos with questions. The presenter walks through boxes, the room asks about technology choices, and the meeting ends without a decision. Six weeks later the same risks surface in production, because nobody ranked them or assigned an owner.

**Solution.** Review the architecture against **scenarios with numbers**, not against diagrams. A scenario names a stimulus, the conditions, the required response, and the measure. Then rank the findings by probability times impact, assign an owner, and set a re-review date. Ninety minutes, six steps, one artifact.

**Hardest part.** Getting stakeholders to state measurable responses instead of adjectives. "It should be highly available" is not reviewable. "A single availability-zone failure costs no more than 30 seconds of writes and zero acknowledged orders" is.

**One sentence.** *A review that produces no ranked risk with an owner did not happen.*

> [!IMPORTANT]
> Review **behavior under stress**, not box topology. The diagram tells you what exists; the scenario tells you what happens when a dependency is slow, a zone dies, or a deploy lands at peak.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Review length | **90 minutes** | Longer meetings produce fatigue, not findings |
| Scenarios | **≤ 20, ranked** | Beyond 20 nobody prioritizes; the top 5 drive the design |
| Quality attributes | **5** | Availability, performance, modifiability, security, operability |
| Findings per review | **3–7** | Fewer means the review was shallow; more means the scope was too broad |
| Re-review | **Every 6 months or on a one-way door** | Architectures drift; the decision log must age |

---

## The Big Picture

```mermaid
flowchart LR
    F[Frame the system] --> S[Elicit scenarios]
    S --> M[Map to structures]
    M --> R[Rank risks]
    R --> D[Decide and assign]
    D --> X[Fitness functions]
    X -.->|re-review| F

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class F client
    class S,M,D write
    class R,X read
```

**The loop is the point.** A review that stops at "decide" decays. Fitness functions turn each decision into a check that fails when the architecture drifts, which is what schedules the next review.

### Follow One Review

| Time | What happens | Output |
|---|---|---|
| **0–5 min** | Frame: users, scale, constraints, what is out of scope | One-page system card |
| **5–20 min** | Elicit scenarios from product, ops, security, finance | 12–20 numbered scenarios with measures |
| **20–35 min** | Map each scenario to the components that participate | A scenario-to-structure matrix |
| **35–60 min** | Identify risks, sensitivity points, trade-off points | Candidate findings with evidence |
| **60–75 min** | Rank by probability × impact; quantify where possible | Ranked risk table |
| **75–90 min** | Assign owner, fix, and date; agree on fitness functions | Decision ledger entries |
| **+1 week** | Publish; add the fitness checks to CI | Durable artifact |

> [!TIP]
> Invite the person who carries the pager. They will name the failure the architects forgot, and their presence converts the review from a design critique into an operational plan.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Scenarios are vague** | Ask "what are the NFRs?" | Elicit stimulus–response–measure scenarios, one per stakeholder concern |
| 2 | **Findings are opinions** | Debate the diagram | Quantify: expected loss per month, SLO burn, blast radius |
| 3 | **Nothing changes** | Write a Confluence page | Owner + date + fitness function in CI, re-reviewed on a schedule |

> [!NOTE]
> **Interview lens:** When asked "how do you evaluate an architecture?", the weak answer lists patterns. The strong answer describes a procedure and then applies it to the design in front of you.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why review scenarios instead of diagrams?</summary>

A diagram is a static description; a scenario is a testable claim about behavior. Two designs can have identical boxes and differ completely in timeout budgets, retry policy, and failure handling — which is where production failures live. Scenarios force the discussion onto behavior with a number attached.

</details>

<details>
<summary>Why cap the scenario count?</summary>

Because the purpose of the review is prioritization, not enumeration. Twenty scenarios can be ranked and argued. Sixty cannot, so the room either debates the list or silently ignores most of it. The top five usually determine the architecture.

</details>

<details>
<summary>What is the one sentence that captures the method?</summary>

*A review that produces no ranked risk with an owner did not happen.*

</details>

---

## The 12 Questions

Ask these of any design, in this order. Each one has a wrong answer that is common and a right answer that is specific.

| # | Question | Weak answer | Strong answer |
|---|---|---|---|
| 1 | What is the unit of deployment and the unit of rollback? | "We deploy services" | "One service, one database schema, rollback by reverting the image; the schema change is expand-contract so the old image still runs" |
| 2 | What is the consistency model per operation, and what happens during a partition? | "Strong consistency" | "Order write is linearizable on the primary; the search projection is eventual with a 5 s lag; during a partition the minority side rejects writes" |
| 3 | What is the first bottleneck, and what is the evidence? | "It scales horizontally" | "The single PostgreSQL primary at 200 writes/s and 1.2 GB/s WAL; measured, not assumed" |
| 4 | What happens when a dependency is slow rather than down? | "We have timeouts" | "Every call carries a deadline derived from the request budget; the fraud call gets 120 ms of the remaining 180 ms, then we degrade to a rules-only check" |
| 5 | What is the blast radius of the most likely failure? | "It is isolated" | "One shard down loses 1/16 of checkouts for that SKU set; browsing and order history are unaffected" |
| 6 | Which state is authoritative, and how would you detect divergence? | "The database" | "The ledger is authoritative; the balance is derived; a nightly reconciliation alerts on any difference above $0.01" |
| 7 | Can the data migration run while serving traffic? | "We will take a maintenance window" | "Expand-contract with a dual-write period and a backfill at 500 rows/s; verified by a shadow read comparison" |
| 8 | Has the rollback been executed, not just documented? | "Yes, we have a runbook" | "We roll back in staging every release; last rollback took 4 minutes including the schema-compatible check" |
| 9 | What is the cost per request and per tenant at 10×? | "Cloud is elastic" | "$0.0004 per order today; at 10× the egress and payment fees dominate and the fixed cost per tenant falls by 40%" |
| 10 | Which decisions are one-way doors? | "All of them are reversible" | "The partition key and the event schema are one-way; the database engine is two-way with a migration cost of 3 engineer-months" |
| 11 | Who owns each component at 3 a.m.? | "The platform team" | "Named on-call per service in the catalog; the order path pages the checkout team, the projection pages the search team" |
| 12 | What would make you reverse this decision? | "Nothing, it is the right call" | "If p99 payment latency exceeds 400 ms, we move capture to shipment and re-budget checkout" |

**How to use the list.** Do not ask all twelve in every review. Pick the ones the design is most likely to get wrong. A greenfield read-heavy system fails questions 3 and 9. A migration fails 7 and 8. A payments system fails 2, 6, and 12.

### Predict Before You Scroll

> **Predict:** A team says "we will use a message queue so the services are decoupled." Which of the 12 questions does that answer, and which does it fail?

<details>
<summary>Reveal</summary>

It partially answers **1** (deployment units are separate) and gestures at **4** (slow dependency). It fails **2**, because a queue does not define the consistency model of the consumer's state; **6**, because the queue is not an authority and duplicates are guaranteed; **10**, because the event schema becomes a one-way door; and **12**, because "decoupled" has no reversal condition.

Asynchronous messaging moves coupling from availability to schema and semantics. That is often a good trade, but it is a trade, and the review exists to name it.

</details>

### Checkpoint 2 — The Questions

<details>
<summary>Why is question 4 (slow, not down) more revealing than question 5 (blast radius)?</summary>

Because most systems handle a dead dependency and fail on a slow one. A dead dependency fails fast and triggers a clear fallback. A slow one holds threads, fills connection pools, and turns one degraded service into a system-wide outage through retries and queueing. Question 4 exposes the timeout budget and the bulkhead.

</details>

<details>
<summary>What makes a decision a one-way door?</summary>

The cost of reversing it exceeds the value of learning from being wrong. Partition keys, event schemas consumed by other teams, public API contracts, and data residency choices are typical one-way doors. Database engines and deployment platforms are usually two-way, just expensive. Naming the door correctly determines how much review it deserves.

</details>

---

## Level 1 — Why Reviews Fail

> 🧮 **Goal:** Understand the failure modes of the review itself, and replace adjectives with measures.

### 1.1 The Five Failure Modes of a Review

| Failure | What it looks like | Cost | Fix |
|---|---|---|---|
| **Review theater** | A 60-slide walkthrough; questions are deferred | The real risks surface in production | Ban slides; require scenarios |
| **Diagram debate** | 40 minutes on box names and arrows | No decision, bruised egos | Map scenarios to structures, not opinions to boxes |
| **Scenario inflation** | 60 NFRs, all "must have" | Nothing is prioritized | Cap at 20, rank, cut |
| **Consensus decision** | "We all agree" with no owner | Nobody acts | One owner per finding, named in the room |
| **No follow-up** | A document nobody reads | The same review happens next quarter | Fitness function + re-review date |

### 1.2 Quality Attribute Scenarios

A reviewable requirement has six parts. This is the SEI ATAM format, and it is worth memorizing because it converts a complaint into a test.

| Part | Question | Example |
|---|---|---|
| **Source** | Who or what generates the stimulus? | A customer on mobile |
| **Stimulus** | What happens? | Submits an order at peak |
| **Artifact** | Which part of the system responds? | Order intake and its six dependencies |
| **Environment** | Under what conditions? | 200 orders/s, one dependency at p99.9 |
| **Response** | What must the system do? | Accept or reject with a definitive outcome, never double-charge |
| **Measure** | What number proves it? | p99 < 250 ms; duplicate rate < 0.001% |

**Bad scenario:** "Checkout must be fast and reliable."
**Good scenario:** "At 200 orders/s with the fraud service at its p99.9 of 1.8 s, 99% of checkouts complete in under 250 ms, and no order is charged twice."

The second one can be tested, argued, and failed. The first cannot.

### 1.3 The Five Attributes and What They Cost

| Attribute | Typical measure | What it costs | What it buys |
|---|---|---|---|
| **Availability** | 99.95% monthly, 21.6 min downtime | Redundancy, failover, chaos testing | Revenue continuity |
| **Performance** | p99 latency per operation | Caching, parallelism, capacity headroom | Conversion, throughput |
| **Modifiability** | Lead time for a change, blast radius | Abstractions, contracts, tests | Speed of the next ten changes |
| **Security** | Time to revoke, blast radius of a breach | Identity, segmentation, audit | Survival of an incident |
| **Operability** | MTTR, alert precision, deploy frequency | Observability, runbooks, automation | Sleep |

**These trade against each other.** More availability usually costs latency (consensus, replication). More modifiability costs performance (indirection, network hops). The review's job is to make the exchange rate explicit, not to maximize all five.

> [!WARNING]
> An architecture that claims to optimize all five attributes has not been measured on any of them. The exchange rate is the architecture.

### Checkpoint 3 — The Scenarios

<details>
<summary>Rewrite this as a reviewable scenario: "The system must handle failures gracefully."</summary>

"A single availability-zone failure at 200 orders/s produces no acknowledged order loss; affected requests fail with a retryable error within 2 s; the system recovers to full capacity within 60 s of the zone returning." That names the source, stimulus, artifact, environment, response, and measure.

</details>

<details>
<summary>Why do availability and latency trade against each other?</summary>

Because surviving a failure usually requires a copy of the data or the decision somewhere else. Writing to a quorum, waiting for a replica acknowledgement, or failing over to another region all add a network round trip. You can have a fast single-node write or a durable replicated write, not both at the same cost.

</details>

---

## Level 2 — The 90-Minute Procedure

> 🏗️ **Goal:** Run a review that ends with a ranked risk table and a decision ledger.

### 2.1 Roles

| Role | Owns | Must not do |
|---|---|---|
| **Facilitator** | Time, the scenario list, the ranking | Defend the design |
| **Architect / author** | The system card, the structures | Facilitate their own review |
| **Operators** | Failure history, pager pain | Accept "we will monitor it" as a mitigation |
| **Product** | Business impact per scenario | Speak in adjectives |
| **Security / finance** | Their scenario, their measure | Be represented by a proxy |

Three to seven people. Beyond that, the meeting becomes a seminar.

### 2.2 The Six Steps

**Step 1 — Frame (5 min).** One page: users, traffic, data, constraints, out of scope. No history, no roadmap.

**Step 2 — Elicit scenarios (15 min).** Each stakeholder brings at most three. Write them in the six-part form. Reject any scenario without a measure.

**Step 3 — Map to structures (15 min).** Build a matrix: scenarios as rows, components as columns. A cell is marked when the component participates. Components that appear in many rows are **sensitivity points**.

**Step 4 — Find risks (25 min).** For each high-ranked scenario, ask the 12 questions that apply. Record evidence, not opinion.

**Step 5 — Rank (15 min).** Score probability (1–5) × impact (1–5). Convert impact to money, minutes of downtime, or lost orders wherever possible.

**Step 6 — Decide (15 min).** For each finding: owner, fix, date, and the fitness function that detects recurrence.

### 2.3 The Scenario-to-Structure Matrix

| Scenario | Gateway | Intake | Pricing | Tax | Fraud | Inventory | Payment | DB | Outbox |
|---|---|---|---|---|---|---|---|---|---|
| Peak checkout latency | ● | ● | ● | ● | ● | ● | ● | ● | |
| Payment provider slow | | ● | | | | | ● | ● | |
| Inventory shard down | | ● | | | | ● | | ● | |
| Deploy at peak | ● | ● | ● | ● | ● | ● | ● | ● | ● |
| Kafka down 10 min | | ● | | | | | | ● | ● |

**Reading the matrix.** The intake service appears in every row. That is expected — it is the orchestrator — but it means every finding lands on one team. When one component is in every scenario, the review should ask whether the component is too big.

**Payment** appears in two rows and carries the largest per-incident cost. **Outbox** appears in one row and is missing from the design, which is itself the finding.

### 2.4 The Risk Register

A finding is only actionable when it has all six fields.

| Field | Example |
|---|---|
| **Finding** | No deadline propagation; default client timeout is 2 s |
| **Evidence** | 6 calls × 2 s worst case = 12 s; p99.9 intake is 8.4 s in load test |
| **Probability** | 4 — happens in every dependency slowdown |
| **Impact** | 5 — worker pool exhaustion takes down all checkout |
| **Expected loss** | 2 incidents/quarter × 10 min × 200 orders/s × 5% conversion × $80 × 30% margin ≈ **$288K/quarter** |
| **Fix** | Deadline derived from the request budget; per-call cap; bulkhead per dependency |

The expected-loss line is what turns a finding into a funded fix. It is an estimate, and it should be labelled as one.

> [!IMPORTANT]
> Rank by **expected loss**, not by how interesting the problem is. The most intellectually satisfying finding is often not the one that costs the most money, and the review has a limited budget of attention.

### Choose the Priority

> **Question:** A review produces four findings. Which do you fix first?

| # | Finding | Probability | Impact |
|---|---|---|---|
| **A** | Missing index causes a slow admin report | 5 | 1 |
| **B** | No deadline propagation on checkout | 4 | 5 |
| **C** | Inconsistent naming across services | 5 | 1 |
| **D** | Manual deploy rollback, never tested | 2 | 5 |

<details>
<summary>Reveal the answer</summary>

**B** — probability 4 × impact 5 = 20, the highest product. It also has the shortest fix (deadline propagation is a library and a config change) and it addresses the failure that takes down the revenue path.

D is second (10) and should be scheduled rather than skipped, because a 2 × 5 risk with an untested mitigation is a latent outage. A and C are real but cheap and low-impact; they go into normal engineering work, not the architecture backlog.

The trap is choosing A because it is easy and visible. Review attention is scarcer than engineering time, so spend it on the product, not the convenience.

</details>

### Checkpoint 4 — The Procedure

<details>
<summary>Why does the facilitator have to be someone other than the architect?</summary>

Because the architect is emotionally invested in the design and will unconsciously defend it. The facilitator's job is to keep the room on scenarios and ranking, and to say "that is an assumption, what is the evidence?" without owning the answer. Separating the roles is the cheapest way to make a review honest.

</details>

<details>
<summary>What is a sensitivity point?</summary>

A component or decision that many scenarios depend on, so a small change in it moves several quality attributes at once. In the matrix above, order intake is a sensitivity point: its timeout policy affects latency, availability, and operability simultaneously. Sensitivity points deserve the most design attention.

</details>

---

## Level 3 — A Worked Review

> 🔬 **Goal:** See the method applied end to end, with numbers, on a system that could exist.

### 3.1 The System Card

| Item | Value |
|---|---|
| Function | Accept and confirm customer orders |
| Volume | 6M orders/day = **69/s average**, **200/s peak** |
| Latency budget | **p99 250 ms** for intake; 2 s for the full checkout |
| Availability target | 99.95% (21.6 min/month) |
| Dependencies | Pricing, tax, fraud, inventory, payment, notification — all synchronous |
| Data | PostgreSQL primary, 4 read replicas, 900 GB orders table |
| Team | 4 teams, 11 engineers, deploy 3×/week |
| Current latency | **p99 610 ms; p99.9 8.4 s** |

```mermaid
flowchart LR
    C[Client] --> GW[Gateway]
    GW --> OI[Order intake]
    OI --> PR[Pricing]
    OI --> TX[Tax]
    OI --> FR[Fraud]
    OI --> INV[Inventory]
    OI --> PAY[Payments]
    OI --> NT[Notify]
    OI --> DB[(Orders DB)]
    DB -.->|dual write| K[(Kafka)]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class C,GW client
    class OI,PR,TX,FR,INV,PAY,NT write
    class DB,K storage
```

**What to notice:** every dependency is called in sequence from one service, and the event is published after the database commit. Those two facts produce most of the findings below.

### 3.2 The Scenarios

| # | Scenario | Measure | Current result |
|---|---|---|---|
| S1 | Peak checkout, healthy dependencies | p99 < 250 ms | **610 ms** — fails |
| S2 | Fraud service at p99.9 (1.8 s), not down | Intake stays under 2 s, no cascade | **8.4 s** — fails |
| S3 | Payment timeout, state unknown | No duplicate charge; definitive outcome | Retries 3×, duplicates possible — fails |
| S4 | Deploy at peak | Zero failed checkouts | 90 s of 502s — fails |
| S5 | Schema change to `orders` | Zero downtime | 40-minute lock — fails |
| S6 | Kafka unavailable 10 min | No lost order events | Dual-write gap — fails |

Six scenarios, six failures. That is a realistic result for a system that has grown without a review; it is not a bad team.

### 3.3 The Findings, Ranked

| Rank | Finding | Evidence | P | I | Expected loss | Fix |
|---:|---|---|---:|---:|---|---|
| 1 | **No deadline propagation** | 6 × 2 s default timeout = 12 s worst case; p99.9 8.4 s | 4 | 5 | 2 incidents/qtr × 10 min × 200/s × 5% conv × $80 × 30% ≈ **$288K/qtr** | Deadline from request budget, per-call caps, bulkhead |
| 2 | **Dual write to DB and Kafka** | 0.01% publish failure × 6M/day = **600 lost events/day** | 5 | 4 | 600 × 4 min × $0.60 ≈ **$1,440/day** | Transactional outbox + relay |
| 3 | **Sequential dependency chain** | 40+30+180+60+180+20 = 510 ms + 100 ms app | 3 | 4 | p99 **2.4× budget**; latency SLO unmeetable | Parallelize independent calls; async notification |
| 4 | **Retries without jitter or budget** | 3 attempts × 200/s = 600/s amplified; synchronized 1 s wave | 4 | 3 | Outage amplification, 3× load | Retry budget, exponential jitter, idempotency keys |
| 5 | **Three writers to `orders.status`** | Inventory, payment, fulfillment all update the row | 3 | 4 | Illegal transitions, 1–2 support tickets/day | Single writer + state machine + events |
| 6 | **Blocking schema migration** | 40-min `ALTER TABLE` lock on 900 GB | 3 | 3 | 40 min of checkout downtime per migration | Expand-contract, `CONCURRENTLY`, online tools |
| 7 | **Shared connection pool** | One slow dependency starves the other five | 3 | 3 | Cascade during any slowdown | Per-dependency bulkhead |

**Ranking note.** Findings 1 and 2 tie on probability × impact at 20, so the tie breaks on expected loss: **$288K/quarter** against **$131K/quarter**. Probability alone would mislead — a daily annoyance at $1,440/day is cheaper than a quarterly outage at $144K. Finding 3 has the largest steady-state SLO impact but a lower catastrophic probability, so it ranks third.

### 3.4 The Fixes, With Arithmetic

**Finding 1 — deadline propagation.**

```text
Outage loss
  10 min at 200 orders/s        = 120,000 failed requests
  5% would have converted       =   6,000 lost orders
  × $80 average order value     =  $480,000 revenue
  × 30% gross margin            =  $144,000 per incident
  2 incidents per quarter       =  $288,000 per quarter

Timeout budget
Request budget:                 250 ms
Application work:                60 ms
Database write:                  40 ms
Remaining for dependencies:     150 ms

Fraud gets 120 ms of the 150 and degrades to rules-only beyond that,
  because its p99 is 180 ms — the deadline is a product decision, not a timeout
Inventory gets the remaining 30 ms, or a pre-reserved quote
Payment is outside the intake budget (separate 800 ms budget)

Worker pool
At 200 orders/s and a 2 s hold, concurrency = 400 workers
Pool size 200 → capacity = 200 / 2 s = 100 orders/s
Arrivals 200/s → queue grows at 100/s
After 30 s: 3,000 queued, wait ≈ 30 s
With a 250 ms deadline, concurrency = 50 workers — inside the pool
```

**Finding 2 — outbox.**

```text
Dual write failure rate:        0.01% (publish after commit, no retry)
Orders per day:                 6,000,000
Lost events:                    600/day
Manual reconciliation:          4 min per order at $0.60/min = $2.40
Daily cost:                     $1,440
Annual cost:                    ~$526,000
Outbox relay cost:              one table, one poller, ~$200/month
```

**Finding 4 — retry amplification.**

```text
Baseline:                       200 orders/s × 3 attempts = 600 calls/s
Without jitter:                 all clients retry at t+1s, t+2s, t+3s
Dependency recovery:            it receives 3× load exactly when it is weakest
With full jitter:               retries spread uniformly over the window
Retry budget:                   cap retries at 10% of successful calls
```

### 3.5 Sensitivity and Trade-off Points

| Point | Type | Affects | Decision |
|---|---|---|---|
| Fraud call placement | Sensitivity | Latency, fraud loss, conversion | Keep synchronous with a deadline; degrade to rules-only above 120 ms |
| Inventory reservation strategy | Trade-off | Oversell risk vs latency | Reserve synchronously; the alternative is oversell |
| Outbox vs direct publish | Trade-off | Latency vs durability | Outbox adds ~5 ms and removes the loss window |
| Payment inside vs outside intake | Trade-off | Simplicity vs budget isolation | Outside; payment has its own 800 ms budget |
| Single writer to order status | Sensitivity | Consistency, operability | Adopt; it removes a class of illegal transitions |

**A trade-off point is where two scenarios pull in opposite directions.** The review should name it explicitly and record the exchange rate: "we accept 5 ms of outbox latency to remove a 600-event/day loss."

### 3.6 Fitness Functions

A fitness function is an executable check that the architecture still satisfies a decision. It belongs in CI or in monitoring, not in a document.

| Decision | Fitness function | Fails when |
|---|---|---|
| Latency budget | Load test gate: p99 intake < 250 ms at 200/s | A change adds a synchronous call |
| Dependency discipline | Static check: ≤ 5 synchronous dependencies per request path | A new call is added without review |
| No dual writes | Lint: any `publish` outside the outbox module fails the build | Someone reintroduces the pattern |
| Schema safety | Migration linter: destructive change requires an `expand-contract` label | A column is dropped in one step |
| Event durability | Alert: outbox lag > 30 s for 5 min | The relay stalls |
| Availability | SLO burn rate > 2× budget | The error budget is being consumed |
| Cost | Cost per order > $0.02 for a day | A query or payload regressed |

```text
# Example: dependency count gate in CI
allowed_sync_dependencies = 5
for path in request_paths:
    if len(path.sync_calls) > allowed_sync_dependencies:
        fail(f"{path.name} has {len(path.sync_calls)} sync calls; review required")
```

> [!TIP]
> A fitness function that has never failed is untested. Break it deliberately once, watch the build go red, and record that in the decision log.

### 3.7 What the Review Produced

| Artifact | Content |
|---|---|
| System card | One page, numbers, constraints |
| Scenario list | 6 ranked scenarios with measures |
| Risk register | 7 findings with probability, impact, expected loss |
| Decision ledger | 5 decisions with owner and reversal condition |
| Fitness functions | 7 checks, 3 in CI, 4 in monitoring |
| Re-review date | 6 months, or immediately after a one-way-door change |

### Decision Fork: Whole System or Highest-Risk Slice?

> **Choose:** You have 90 minutes and a system with checkout, catalog, and search. Do you review all three?

<details>
<summary>Reveal the recommendation</summary>

Review the **highest-risk slice** — checkout — in depth, and give catalog and search a 10-minute scenario pass each. Attention is the scarce resource, and the revenue path is where a finding pays for the review.

Reverse this if the system is small enough that one pass covers everything, or if a cross-cutting migration — a region move, a database engine change — touches all three. In that case the review's scope is the migration, not the steady state, and it needs its own scenarios.

</details>

### Interviewer Interrupt

> **Interviewer:** "You have 90 minutes and the team disagrees about whether to use Kafka. How do you run the review?"

<details>
<summary>Model answer</summary>

I would refuse to make the technology the agenda. I would ask what scenario Kafka is supposed to satisfy: probably "the order event must survive a downstream outage" and "the notification path must not add latency to checkout." Then I would measure the current design against those two scenarios. If the current design already meets them, Kafka is an optimization, not a fix. If it does not, the requirement is durability and decoupling, and there are at least three ways to satisfy it — outbox plus a broker, outbox plus polling, or a change-data-capture stream.

The review decides the requirement and the exchange rate. The technology choice is a consequence, and it should be recorded as a decision with a reversal condition.

</details>

### Debug the Review

> **Scenario:** A review runs for three hours. The team debates Kubernetes versus ECS for 40 minutes, then reviews a 40-slide architecture deck, then agrees the design "looks solid." Two action items are assigned to "the platform team." Six weeks later checkout fails during a payment provider slowdown. What went wrong?

<details>
<summary>Reveal the bugs</summary>

1. **No scenarios.** The discussion was about technology and boxes, not behavior under a named stimulus. The payment slowdown was never a scenario, so it was never designed for.
2. **No timebox.** Three hours guarantees fatigue and a consensus ending. Ninety minutes forces prioritization.
3. **Technology debate in the review.** Kubernetes versus ECS is an ADR with its own decision record; it consumed the review's attention budget.
4. **No owner.** "The platform team" is not an owner. Two action items with no name and no date are wishes.
5. **No fitness function.** Nothing would have detected that the payment path had no deadline, so the finding could not recur visibly.

The deeper bug is that the review had no artifact. A deck is not an artifact; a ranked risk register is.

</details>

### Checkpoint 5 — The Worked Review

<details>
<summary>Why is the dual write ranked above the latency breach?</summary>

Probability. The latency breach is a steady-state SLO problem with a known fix and a bounded cost. The dual write loses roughly 600 events every day, which produces manual reconciliation, customer-visible gaps, and a slow accumulation of inconsistent state. High-probability, daily-cost findings usually outrank lower-probability, larger-single-event findings — unless the latter is catastrophic.

</details>

<details>
<summary>What makes the deadline fix cheaper than the parallelization fix?</summary>

Deadline propagation is a library and configuration change that also fixes the tail, the worker exhaustion, and the cascade. Parallelization changes the call graph, requires new failure handling for partial results, and only improves the mean. The cheaper fix addresses more scenarios.

</details>

<details>
<summary>Why is a fitness function better than a note in the ADR?</summary>

A note is read once. A fitness function fails the build or pages someone when the architecture drifts, which is the only reliable way to keep a decision alive across quarters and team changes.

</details>

---

## Failure Modes of the Review Itself

| Failure | What the room sees | Root cause | Fix |
|---|---|---|---|
| **Review theater** | A polished deck, no findings | Presenter controls the agenda | Scenarios first, deck never |
| **Bikeshedding** | 30 minutes on naming | No ranking | Timebox and park |
| **Appeasement** | Every concern becomes an action item | No prioritization | Cap at 7 findings |
| **Architecture astronautics** | Redesign for a problem that is not on the roadmap | No link to business impact | Require expected loss |
| **Operator absence** | "We will monitor it" | Pager carrier not invited | Mandatory attendee |
| **Stale decision log** | Decisions from two years ago, no owner | No re-review date | Calendar the review |
| **Fitness function rot** | A check that has never run | Added but not wired | Break it once in staging |

### Spot the Mistake

> A candidate says: "We do an annual architecture review with all stakeholders, and we produce a comprehensive 60-page assessment covering every component." What is wrong?

<details>
<summary>Answer</summary>

Three problems. **Annual** is too slow for a system that changes weekly; risks are discovered a year late. **All stakeholders** in one room produces a seminar, not a decision. **60 pages covering every component** optimizes completeness over prioritization, which is the opposite of what a review is for.

A review should be 90 minutes, 3–7 people, 3–7 ranked findings, and a re-review date tied to change. The document is short because the decisions are specific.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Scenario-based review | Diagram walkthrough | Behavior is where failures live | The system is a static reference architecture |
| 90-minute timebox | Half-day workshop | Attention is the scarce resource | The scope spans multiple systems |
| Cap at 7 findings | Capture everything | Unranked lists are ignored | The review is an audit, not a design review |
| Expected loss ranking | Severity labels | Forces quantification and funding | Loss cannot be estimated at all |
| Named owner per finding | Team ownership | Teams do not act; people do | The org has no individual ownership |
| Fitness functions in CI | Documentation | Drift is invisible otherwise | The decision is not mechanizable |
| Re-review in 6 months | Annual | Change outpaces the calendar | The system is frozen |

---

## The 45-Minute Whiteboard Drill

You are given a one-page design for a ticket-booking service: 50K concurrent users, seat locking, payment, confirmation email. Run the review.

| Minutes | What to do | What the interviewer watches |
|---|---|---|
| 0–5 | Frame: scale, budget, constraints | Do you ask for numbers first? |
| 5–12 | Write 6 scenarios with measures | Can you convert adjectives into tests? |
| 12–20 | Map scenarios to components | Do you find the sensitivity points? |
| 20–30 | Ask the 12 questions that apply | Do you probe slow dependencies and partitions? |
| 30–38 | Rank 4 findings by probability × impact | Do you quantify? |
| 38–43 | Propose fixes and fitness functions | Are the fixes cheaper than the risk? |
| 43–45 | State the reversal conditions | Do you know what would change your mind? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Scenarios | "Must be scalable" | Named failures | Six-part scenarios with measures |
| Findings | Opinions | Real risks | Ranked with expected loss |
| Fixes | "Add monitoring" | Concrete changes | Cheapest fix that addresses the most scenarios |
| Follow-through | A document | Action items | Owners, dates, fitness functions |

<details>
<summary>Show the model review outline</summary>

1. **Frame:** 50K concurrent, 5K bookings/s peak, 2 s p99, 99.9% availability.
2. **Scenarios:** double-booking under contention; payment timeout; seat map stale; deploy at peak; Redis loss; email provider down.
3. **Sensitivity:** the seat-lock store is in every scenario; its TTL and atomicity drive correctness.
4. **Findings:** lock TTL shorter than payment p99; no idempotency on confirmation; stale seat map has no version; email is synchronous; no bulkhead around payment.
5. **Ranking:** double-booking first (correctness, legal), then payment idempotency (money), then latency.
6. **Fixes:** lock TTL > payment p99 with a 2× margin; idempotency key on booking; versioned seat map; async email; per-dependency pool.
7. **Fitness:** a contention test with 1,000 concurrent bookings on one seat must produce exactly one success.
8. **Reversal:** if payment p99 falls below 200 ms, shorten the lock TTL to reduce stranded seats.

</details>

---

## Interview Simulator

### Q1. How do you review an architecture you did not design?

<details>
<summary>Model answer</summary>

I ask for a one-page system card and the top failure the team has experienced. Then I elicit scenarios from the people who run it, because operators know the failure modes the architects forgot. I map scenarios to components to find sensitivity points, ask the dozen questions that apply, and rank findings by probability times impact. The output is a risk register with owners and fitness functions, not an opinion.

**What earns the point:** the procedure and the emphasis on operators and measures.

</details>

### Q2. How do you decide whether a finding is worth fixing?

<details>
<summary>Model answer</summary>

Estimate expected loss: probability per quarter times cost per occurrence. Compare that to the fix cost and the risk of the fix. If the finding is a one-way door or a correctness defect — double charge, data loss, security — it gets fixed regardless of the estimate, because the tail is unacceptable. Otherwise the ranking decides, and low-probability, low-impact findings go into normal engineering work rather than the architecture backlog.

**What earns the point:** expected loss plus the exception for correctness and one-way doors.

</details>

### Q3. A design has five synchronous dependencies. What do you ask?

<details>
<summary>Model answer</summary>

What is the deadline budget per call, and what happens when each one is slow rather than down? Then: what is the availability multiplication — 0.9995^5 is 99.75%, which is 22 hours a year, not 4. What is the bulkhead per dependency, and what is the fallback for each? Can any of them be made asynchronous or precomputed? The usual finding is that the chain exists for convenience, not because the response needs all five results.

**What earns the point:** the arithmetic of chained availability and the slow-versus-down distinction.

</details>

### Q4. How do you stop the architecture from drifting after the review?

<details>
<summary>Model answer</summary>

Convert each decision into a fitness function: a load-test gate for latency, a lint for dual writes, a migration linter, an outbox-lag alert, an SLO burn alert. Put the mechanizable ones in CI and the rest in monitoring. Then schedule a re-review on change or every six months, and keep a decision ledger with reversal conditions so the next team knows why the constraint exists.

**What earns the point:** executable checks and reversal conditions, not documentation.

</details>

### Q5. When is a review not worth doing?

<details>
<summary>Model answer</summary>

When the decision is cheap to reverse and the cost of being wrong is small. A library choice, a cache TTL, or an internal API shape does not need a review; it needs a test and a rollback. Reviews are for one-way doors, cross-team contracts, and anything with a large blast radius. Applying the ceremony everywhere is how organizations slow down without improving quality.

**What earns the point:** the reversibility test and the willingness to skip the ceremony.

</details>

### Q6. What is the most common architecture mistake you see?

<details>
<summary>Model answer</summary>

Treating a distributed system as if the network were reliable and fast. It shows up as synchronous chains with no deadlines, retries without jitter or idempotency, shared databases between services, and transactions that span contexts. Each one is a local convenience that becomes a systemic failure. The review question that exposes all of them is "what happens when this dependency is slow?"

**What earns the point:** a specific, recurring failure class rather than a list of technologies.

</details>

---

## Flashcards

<details>
<summary>What are the six parts of a quality attribute scenario?</summary>

Source, stimulus, artifact, environment, response, response measure. Without the measure it is a wish, not a requirement.
</details>

<details>
<summary>Why is "slow" more dangerous than "down"?</summary>

A dead dependency fails fast and triggers a fallback. A slow one holds threads and connections, exhausts pools, and amplifies through retries, turning one degraded service into a system-wide outage.
</details>

<details>
<summary>What is a sensitivity point?</summary>

A component or decision that many scenarios depend on, so a change in it moves several quality attributes at once. It deserves the most design attention.
</details>

<details>
<summary>What is a trade-off point?</summary>

A decision where two scenarios pull in opposite directions, such as durability versus latency. The review records the exchange rate explicitly.
</details>

<details>
<summary>How do you rank findings?</summary>

Probability times impact, expressed as expected loss per quarter wherever possible. Correctness, security, and one-way doors bypass the ranking and get fixed.
</details>

<details>
<summary>What is a fitness function?</summary>

An executable check that the architecture still satisfies a decision — a CI gate, a lint, or an alert. It makes drift visible without a meeting.
</details>

<details>
<summary>Why cap findings at seven?</summary>

Because the review's output is prioritization. An unranked list of thirty findings is ignored; seven owned findings get fixed.
</details>

<details>
<summary>What is the availability of five chained 99.95% services?</summary>

0.9995^5 = 99.75%, which is about 22 hours of downtime a year instead of 4.4. Synchronous chains multiply unavailability.
</details>

<details>
<summary>When is a review not worth doing?</summary>

When the decision is cheap to reverse and the cost of being wrong is small. Reviews are for one-way doors, cross-team contracts, and large blast radii.
</details>

<details>
<summary>What must every finding contain?</summary>

Evidence, probability, impact, expected loss, an owner, a fix, and a date. A finding missing any of these is an opinion.
</details>

<details>
<summary>Why separate the facilitator from the architect?</summary>

The architect defends the design unconsciously. A neutral facilitator can ask for evidence and keep the room on scenarios and ranking.
</details>

<details>
<summary>What is the first question to ask about a new dependency?</summary>

What is its deadline budget, and what does the caller do when it is slow rather than down?
</details>

---

## One-Screen Cheat Card

| Step | Question | Artifact |
|---|---|---|
| **Frame** | Users, scale, constraints, out of scope | One-page system card |
| **Scenarios** | Stimulus, environment, response, measure | ≤ 20 ranked scenarios |
| **Map** | Which components participate? | Scenario-to-structure matrix |
| **Probe** | The 12 questions that apply | Evidence, not opinion |
| **Rank** | Probability × impact = expected loss | Risk register |
| **Decide** | Owner, fix, date, reversal condition | Decision ledger |
| **Enforce** | What check fails on drift? | Fitness functions |

**The 12 questions in one line each:** deploy/rollback unit · consistency per operation · first bottleneck · slow not down · blast radius · authoritative state · migration while serving · tested rollback · cost at 10× · one-way doors · 3 a.m. owner · reversal condition.

**The one sentence:** *A review that produces no ranked risk with an owner did not happen.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Quality attribute scenario** | A six-part, measurable statement of required behavior under a stimulus |
| **Sensitivity point** | A decision that strongly affects one or more quality attributes |
| **Trade-off point** | A decision that affects two attributes in opposite directions |
| **Risk register** | The ranked list of findings with probability, impact, owner, and fix |
| **Fitness function** | An executable check that a decision still holds |
| **One-way door** | A decision whose reversal cost exceeds the value of learning it was wrong |
| **Expected loss** | Probability per period times cost per occurrence, used to rank findings |
| **Blast radius** | The set of users and functions affected by a failure |
| **Error budget** | The allowed unreliability implied by an SLO, used to gate releases |
| **Decision ledger** | A lightweight ADR index: decision, alternative, reason, reversal condition |

---

## Teach-Back Challenge

Close the page and explain each item out loud. Then open the answer.

<details>
<summary>1. Why review scenarios rather than diagrams?</summary>

A diagram describes structure; a scenario tests behavior with a number. Two designs with identical boxes can differ completely in timeout policy, retry behavior, and failure handling, which is where production failures occur. Scenarios force the conversation onto measurable behavior.

</details>

<details>
<summary>2. How do you make a finding actionable?</summary>

Give it evidence, probability, impact, expected loss, an owner, a fix, and a date. Without expected loss it cannot compete for funding; without an owner it does not get done.

</details>

<details>
<summary>3. Why is a slow dependency worse than a dead one?</summary>

Because it consumes resources while appearing healthy. Threads block, pools exhaust, queues grow, and retries multiply load exactly when the dependency is weakest. A dead dependency fails fast and can be failed over.

</details>

<details>
<summary>4. What keeps an architecture from drifting after the review?</summary>

Fitness functions that fail in CI or page on-call, plus a decision ledger with reversal conditions and a scheduled re-review. Documentation alone does not survive team changes.

</details>

<details>
<summary>5. When should you skip the review?</summary>

When the decision is cheap to reverse and the cost of error is small. Reviews are for one-way doors, cross-team contracts, and large blast radii; applying the ceremony everywhere slows the organization without improving quality.

</details>

---

## One-Minute Recall

Close the page. Write down these six numbers, then check.

<details>
<summary>Reveal the numbers</summary>

1. **90 minutes**, **3–7 people**, **3–7 findings**.
2. **≤ 20 scenarios**, each with a measure.
3. **Six parts** of a quality attribute scenario.
4. **12 questions** in the review checklist.
5. **0.9995^5 = 99.75%** for five chained services, about **22 h/year**.
6. **6M orders/day = 69/s average, 200/s peak** in the worked example.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can write a six-part scenario
- [ ] 3 — I can run the 90-minute procedure
- [ ] 4 — I can rank findings by expected loss
- [ ] 5 — I can defend the review in an interview and run one on Monday

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the drill on a design you own.

---

## Related

- [ADR index](decisions/README.md) — how decisions are recorded
- [RFC index](rfcs/README.md) — proposals that need cross-team alignment
- [Consistency models](distributed-systems/consistency-models.md) — question 2 in depth
- [Failure scenarios](distributed-systems/failure-scenarios.md) — five worked end-to-end failures
- [Service decomposition](microservices/service-decomposition.md) — where the boundaries come from
- [Saga orchestration vs choreography](microservices/saga-orchestration-vs-choreography.md) — the consistency trade in practice
- [SLO design guide](../HLD/designs/slo-design-guide.md) — the numbers behind availability scenarios
- [News feed HLD](../HLD/designs/news-feed.md) — a design that can be reviewed with this method

---

*Calibrated to: Principal Engineer design reviews — 90 minutes, six scenarios, three ranked risks, one owner, and a fitness function that outlives the meeting.*
