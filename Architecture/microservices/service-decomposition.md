# Service Decomposition

> **The most expensive architecture decision is not which technology to use. It is where you draw the line.**
>
> Draw it in the wrong place and you get a distributed monolith: all the operational cost of services, none of the independence.

**Scale of the worked example:** 8 modules · 47 shared tables · 3 teams · 11 engineers · 1 deploy/week<br>
**Target:** Principal / Staff Engineer — any company splitting or consolidating services<br>
**Decision:** how many services, owned by whom, with which data<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Bounded contexts](../ddd/02-strategic-design.md) · [Context map patterns](../ddd/03-context-map-patterns.md) · [DDD with microservices](../ddd/07-ddd-microservices-and-teams.md) · [Architecture review playbook](../architecture-review-playbook.md)

> [!NOTE]
> Decomposition is not a goal. It is a trade of **local simplicity** for **independent change**. If two parts never change independently and never fail independently, splitting them buys nothing and costs a network.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Explain why QPS is the wrong criterion |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-forces) + [Level 2](#level-2--the-decision-procedure) | Apply the decomposition procedure |
| **🧠 45 minutes** | The full page + [worked split](#level-3--a-worked-split) | Defend a boundary and sequence a migration |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The five axes
- [ ] Coupling metrics
- [ ] The decision procedure
- [ ] Data ownership choice
- [ ] Worked split
- [ ] Distributed monolith detector
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** Teams split systems by technical layer (a database service, a queue service) or by throughput ("this needs to scale"), then discover that every feature change still touches four services. The split added network calls, partial failure, and version skew without adding independence.

**Solution.** Decompose along **axes of independent change**: who owns the data, which invariant must be transactional, which team can deploy alone, and which part fails independently. Measure the result with coupling metrics and a distributed-monolith checklist, not with a service count.

**Hardest part.** Data. Code splits easily; state does not. A shared table keeps two "services" coupled no matter how clean the API looks, because every schema change is a joint release.

**One sentence.** *A service is the smallest unit that can change, deploy, fail, and be owned independently — and the data must move with it.*

> [!IMPORTANT]
> Split where the **change rate** and the **owner** differ, not where the QPS differs. 200 orders/s fits in one database. The reason to split is that the pricing team ships twenty times a day and the catalog team ships weekly.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Services per team | **1–3** | More than that and nobody owns the on-call |
| Sync dependency chain | **≤ 3–5 hops** | Each hop multiplies unavailability and latency |
| Availability of 5 chained 99.95% services | **99.75%** | 22 h/year, not 4.4 h/year |
| Added p99 per same-AZ hop | **1–3 ms** | Five hops cost 5–15 ms before any work happens |
| Shared tables after a split | **0** | Any shared table is a distributed monolith |

---

## The Big Picture

```mermaid
flowchart LR
    subgraph Before
        M[Commerce monolith<br/>8 modules<br/>47 tables]
    end

    M -->|strangle leaf first| N[Notifications]
    M -->|pure provider| C[Catalog]
    M -->|write model| I[Inventory]
    M -->|last: the cycle| O[Checkout]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class M client
    class N,C,I,O write
```

**The order matters more than the target.** Extract leaves and pure providers first, keep the strongly connected component last, and move one table at a time. A split that starts with the most coupled module fails and poisons the team on the whole idea.

### Follow One Extraction

| Time | What happens | Verification |
|---|---|---|
| **Week 0** | Score modules by dependents, change rate, and failure impact | Ranked extraction list |
| **Week 1** | Put an adapter in front of the module inside the monolith | Callers unchanged; adapter tested |
| **Week 2** | Deploy the new service behind the adapter, shadow traffic | Responses identical on 1% of calls |
| **Week 3** | Move reads; keep writes in the monolith | Read p99 within 2 ms of baseline |
| **Week 4** | Dual-write; compare the two stores hourly | Zero divergence for 7 days |
| **Week 5** | Cut writes; keep the old path as rollback for one release | Write error rate < 0.01% |
| **Week 6** | Remove the old module and its tables | No references remain |

> [!TIP]
> The adapter in week 1 is the whole trick. If callers keep calling the same interface, you can move the implementation across the network, back again, and across a region without touching a single caller.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Where is the boundary?** | By technical layer or by QPS | By data ownership, invariant, change rate, and team |
| 2 | **What happens to shared data?** | Keep one database, call it a service | One writer per table; others read a projection or call an API |
| 3 | **How do you migrate?** | Rewrite and cut over | Strangle module by module, adapter first, dual-write, compare, cut over |

> [!NOTE]
> **Interview lens:** "How would you split this monolith?" is a sequencing question. The strong answer names the first module, why it is first, what the rollback is, and what evidence would stop the migration.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>Why is throughput a bad reason to split a service?</summary>

Because a single well-tuned database handles thousands of writes per second, and most systems never reach that. Splitting for throughput adds network calls and partial failure while leaving the actual bottleneck — often a query, a lock, or a hot key — untouched. Split for independent change; scale the bottleneck directly.

</details>

<details>
<summary>What makes a table "shared"?</summary>

Any table written by more than one deployable, or read directly by a component that does not own it. Both create a joint release: a schema change requires coordinating every writer or reader. Calling the access "internal API" does not change the coupling.

</details>

<details>
<summary>What is the one sentence that captures the decision?</summary>

*A service is the smallest unit that can change, deploy, fail, and be owned independently — and the data must move with it.*

</details>

---

## Level 1 — The Forces

> 🧮 **Goal:** Replace "microservices are scalable" with five measurable forces and the arithmetic of a network hop.

### 1.1 The Five Axes

| Axis | Question | Optimizes | Breaks when ignored |
|---|---|---|---|
| **Business capability** | What does the business do? | Vocabulary and team alignment | Services named after layers |
| **Data ownership** | Who is the only writer? | Independent schema change | Shared tables, joint releases |
| **Transaction boundary** | Which invariant must be atomic? | Correctness | Cross-service transactions |
| **Change rate** | What changes together, how often? | Deploy independence | Lockstep releases |
| **Failure domain** | What should fail together? | Blast radius | Cascading failures |

**No single axis is sufficient.** A capability split with shared data is a distributed monolith. A data split with one team owning everything is a distributed monolith with extra steps. The boundary is valid when several axes agree.

### 1.2 The Arithmetic of a Hop

| Call type | Typical p99 | Notes |
|---|---:|---|
| In-process method call | **~0.1 µs** | Memory access, no serialization |
| Same-host loopback RPC | **0.2–0.5 ms** | Serialization plus syscall |
| Same-AZ gRPC | **1–3 ms** | Network plus serialization plus queueing |
| Cross-AZ in region | **1–5 ms** | Extra network leg |
| Cross-region | **40–80 ms** | Speed of light plus routing |

**Chained availability.** Five services, each at 99.95%, called synchronously:

```text
0.9995^5 = 0.997503
Unavailability = 0.2497%
Per year        = 0.002497 × 8,760 h = 21.9 hours
Single service  = 0.05% × 8,760     = 4.4 hours
```

**Chained error rate.** Each call fails 0.1% of the time:

```text
Success of 5 calls = 0.999^5 = 0.99501
Failure rate       = 0.499% — five times the per-call rate
```

That is the real cost of a synchronous chain: availability and error rate multiply, while latency adds. It is why the dependency chain limit (3–5 hops) exists.

### 1.3 Coupling Metrics

Robert Martin's metrics are old and crude, but they are better than intuition. Compute them per module on the dependency graph.

| Metric | Definition | Reading |
|---|---|---|
| **Ca** (afferent) | Modules that depend on this one | High Ca = many callers = change is risky |
| **Ce** (efferent) | Modules this one depends on | High Ce = fragile, many failure modes |
| **I** (instability) | `Ce / (Ca + Ce)` | 0 = maximally stable, 1 = maximally unstable |
| **A** (abstractness) | Abstract types ÷ total types | 0 = concrete, 1 = all interfaces |
| **D** (distance) | `|A + I − 1|` | 0 = on the main sequence, 1 = far from it |

**The main sequence** is the line where stable modules are abstract and unstable modules are concrete. The two bad zones:

| Zone | Condition | Meaning | Example |
|---|---|---|---|
| **Zone of pain** | Low I, low A | Stable and concrete: hard to change, many dependents | A shared utility library with 40 callers |
| **Zone of uselessness** | Low I, high A | Stable and abstract: nobody uses the abstraction | A plugin framework with no plugins |

> [!WARNING]
> These metrics do not detect cycles, and a cycle is the worst coupling of all. Compute the strongly connected components separately; an `ordering ↔ payments` cycle will not show up in `I` because both modules look balanced.

### Predict Before You Scroll

> **Predict:** A team extracts a `notifications` service. It has no dependents, two internal dependencies, and changes twelve times a month. Is it a good first extraction?

<details>
<summary>Reveal</summary>

Yes, and for three reasons. **No dependents (Ca = 0)** means a failure or a bad deploy cannot break anything else, so the blast radius is contained. **Twelve changes a month** means the team gets immediate relief from the monolith's release cadence. **Two internal dependencies** means the interface is small enough to move.

The counterargument is that it is a leaf, so extracting it does not reduce coupling in the core. That is true, and it is the point: the first extraction is a rehearsal on a low-risk module, not the main event. The team learns the adapter, dual-write, and cutover machinery where a mistake costs a delayed notification, not a lost order.

</details>

### 1.4 Why "One Service per Bounded Context" Is Wrong

A bounded context is a **modeling** boundary. A deployable is an **operational** boundary. They are related but not identical.

| Situation | Contexts | Services | Why |
|---|---|---|---|
| 3 teams, 11 engineers | 7 | **4** | One service per context means 1.6 engineers per service |
| 12 teams, 120 engineers | 12 | **12–20** | Team scaling justifies operational cost |
| A context with two very different load profiles | 1 | **2** | Read model scales separately from the write model |
| Two contexts that always deploy together | 2 | **1** | If they never change independently, the split is ceremony |

**The reported counterexample.** Amazon's 2023 Prime Video paper described consolidating a monitoring service from microservices plus Step Functions into a single process and cutting infrastructure cost by about 90%. The lesson is not "microservices are bad"; it is that a bounded context does not require a network boundary. See [DDD trade-offs](../ddd/08-trade-offs-and-anti-patterns.md).

> [!CAUTION]
> Justifying a service split with "microservices scale" is a red flag in an interview. The follow-up is "show me the bottleneck", and a service boundary rarely fixes a slow query or a hot key.

### Checkpoint 2 — The Forces

<details>
<summary>Why does a synchronous chain multiply unavailability?</summary>

Because every participant must be available for the whole request to succeed. If each has a 0.05% chance of being unavailable, the request succeeds only when all five are available: 0.9995^5 = 99.75%. The failure probabilities add, so the chain is less available than any single link.

</details>

<details>
<summary>What is the zone of pain and why is it bad?</summary>

A module with low instability (many dependents) and low abstractness (concrete implementation). It is heavily depended on but hard to change, so every improvement ripples through many callers. The fix is to introduce an interface or to reduce the number of dependents by moving behavior closer to them.

</details>

<details>
<summary>Why can coupling metrics miss the worst problem?</summary>

They are computed from pairwise dependencies and do not detect cycles. A cycle between two modules means neither can be understood, tested, or deployed independently, but each module's `I` can look perfectly balanced. Always compute strongly connected components alongside the metrics.

</details>

---

## Level 2 — The Decision Procedure

> 🏗️ **Goal:** Produce a service map, an ownership map, and an extraction order that a team can execute.

### 2.1 The Six Steps

1. **List the modules and their tables.** Not services yet — modules inside the current deployable.
2. **Build the dependency matrix.** Rows depend on columns. Mark every call and every direct table read.
3. **Find the strongly connected components.** Those are your unsplittable clusters until you break the cycle with an event or an inversion.
4. **Score each module** on dependents, change frequency, failure impact, and team ownership.
5. **Group into services** so that each service has one owner, one writer per table, and one transactional invariant.
6. **Order the extraction** leaves and pure providers first, the cycle last.

### 2.2 The Worked Dependency Matrix

Rows depend on columns; `T` means a direct table read as well as a call.

| | catalog | pricing | inventory | cart | ordering | payments | fulfillment | notify |
|---|---|---|---|---|---|---|---|---|
| **catalog** | — | | | | | | | |
| **pricing** | ● | — | | | | | | |
| **inventory** | ● | | — | | | | | |
| **cart** | ● | ● | ● | — | | | | |
| **ordering** | ● | ● | ● | ● | — | ● | | |
| **payments** | | | | | ● | — | | |
| **fulfillment** | | | ● | | ● | | — | |
| **notify** | ● | | | | ● | | | — |

**What the matrix shows:**

- **catalog** has `Ca = 5, Ce = 0` → `I = 0`. Maximally stable and it depends on nothing. It is a pure provider.
- **notify** has `Ca = 0, Ce = 2` → `I = 1`. Maximally unstable. Nothing breaks if it fails.
- **ordering ↔ payments** is a **cycle**. This is the strongly connected component and it must be fixed before either can be extracted.
- **cart** reads catalog, pricing, and inventory tables directly. Those are the shared tables that make extraction expensive.

### 2.3 Breaking the Cycle

The `ordering ↔ payments` cycle exists because payment results are written back into the order row synchronously. Break it by inverting one direction:

```text
Before: ordering calls payments.authorize(); payments updates orders.status
After:  ordering calls payments.authorize(); payments publishes PaymentAuthorized;
        ordering consumes the event and updates its own row
```

Now payments depends on nothing in ordering, and only ordering writes `orders`. The cycle becomes a DAG, and either side can be extracted. This is the same single-writer rule that appears in the [Amazon e-commerce case study](../ddd/09-case-study-amazon-ecommerce.md).

### 2.4 Data Ownership: The Actual Decision

| Option | Added latency | Coupling | Consistency | Use when |
|---|---:|---|---|---|
| Shared database | 0 | **Highest** | Strong | Never across contexts |
| Synchronous API call | 1–3 ms | Medium | Strong at call time | Low volume, must be fresh |
| Event-carried state transfer | 0 at read | Low | Eventual, p99 50 ms–5 s | High-volume reads, staleness acceptable |
| CDC stream from the owner | 0 at read | Low | Eventual | A legacy database you cannot change |
| Shared table replica | 0 at read | High | Eventual | Transitional only; it rots |

**The rule.** One writer per table. Every other consumer either calls the owner's API or maintains a projection from events. A read replica of someone else's database is not ownership; it is a shared schema with extra lag.

**Worked choice: cart needs price and availability.**

| Need | Freshness | Choice | Why |
|---|---|---|---|
| Price in the cart | Seconds | Synchronous quote with a TTL | The displayed price must be defensible |
| Availability badge | 10 s | Cached projection | "In stock" is a hint, not a promise |
| Price at checkout | Live | Synchronous re-quote | The charge must match what was confirmed |
| Inventory reservation | Live | Synchronous reserve | Oversell is a correctness defect |

That table is the design. It admits that two similar-looking reads get different treatments because their failure costs differ.

### Choose the Boundary

> **Question:** A `search` module reads product, price, and stock tables directly every night to build an index. It has 20M documents and 60K queries/s at peak. Where does it belong?

| Option | Boundary |
|---|---|
| **A** | Inside the Catalog service |
| **B** | A separate Search service that reads the catalog database |
| **C** | A separate Search service fed by events, owning its index |
| **D** | A read replica of the catalog database, queried directly |

<details>
<summary>Reveal the answer</summary>

**C.** Search is a read model with a different scaling profile, a different query language, and a different failure cost. It should own its index and build it from events (or CDC), never query the catalog's primary database at 60K/s.

A is wrong because it couples a 60K/s query load to the transactional database and makes ranking changes a catalog deploy. B and D are the same mistake — direct reads of another context's storage — and they turn every catalog schema change into a search outage.

The trade is freshness: the index lags by 1–5 s. That is acceptable for discovery and unacceptable for checkout, which is why checkout re-quotes live.

</details>

### Checkpoint 3 — The Procedure

<details>
<summary>Why break cycles before extracting anything?</summary>

Because a cycle means neither module can change or deploy independently, which is the entire purpose of the split. Extracting one side of a cycle produces a service that still cannot be released alone — a distributed monolith. Break the cycle with an event or an inversion first, then extract.

</details>

<details>
<summary>Why is a read replica of another service's database not acceptable ownership?</summary>

Because the schema is still shared. The replica's consumer depends on column names, types, and semantics that the owner can change at any time. It also inherits the owner's write patterns and lag. It looks decoupled and is not.

</details>

<details>
<summary>What is the test for "should this be a separate service"?</summary>

Can it change, deploy, fail, and be owned independently? If any answer is no, the split buys less than it costs. If all four are yes, the split is justified even if the traffic is small.

</details>

---

## Level 3 — A Worked Split

> 🔬 **Goal:** Sequence a real migration, with the numbers that tell you when to stop.

### 3.1 Scoring the Modules

| Module | Ca | Ce | I | Changes/month | Failure impact | Score |
|---|---:|---:|---:|---:|---|---:|
| notify | 0 | 2 | 1.00 | 12 | Low | **12.0** |
| pricing | 3 | 1 | 0.25 | 40 | High | **10.0** |
| catalog | 5 | 0 | 0.00 | 20 | High | **3.3** |
| inventory | 4 | 1 | 0.20 | 8 | High | **1.6** |
| cart | 1 | 3 | 0.75 | 15 | High | **7.5** |
| ordering | 3 | 5 | 0.63 | 25 | Critical | **6.3** |
| payments | 1 | 1 | 0.50 | 10 | Critical | **5.0** |
| fulfillment | 2 | 2 | 0.50 | 6 | Medium | **2.0** |

**Score = changes/month ÷ (Ca + 1).** It rewards modules that change often and are depended on by few others. It is a heuristic, not a law.

**Reading the scores.** `pricing` scores high because it changes forty times a month, but it has three dependents and a high failure impact, so extracting it first would be reckless. `notify` scores highest and has no dependents: it is the rehearsal. `ordering` and `payments` are the cycle and must be last.

### 3.2 The Target Map

| Service | Modules | Tables | Owner | Deploy target |
|---|---|---|---:|---|
| **Catalog** | catalog | 12 | Content team | 10×/week |
| **Checkout** | cart, ordering, payments | 18 | Checkout team | 20×/week |
| **Inventory & fulfillment** | inventory, fulfillment | 12 | Operations team | 5×/week |
| **Notifications** | notify | 5 | Platform (shared) | 20×/week |

**47 tables, 4 services, 3 owners.** Every table has exactly one writer. The checkout service is larger than the others because cart, order, and payment share one transactional invariant: an order total and its authorization must agree.

```mermaid
flowchart LR
    C[Catalog<br/>12 tables] -->|ProductPublished| K[(Event bus)]
    P[Checkout<br/>18 tables] -->|reserve| I[Inventory<br/>12 tables]
    P -->|authorize| PAY[PSP]
    P -->|OrderPlaced| K
    K -->|consume| N[Notifications<br/>5 tables]
    I -->|StockChanged| K
    K -.->|projection| C

    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef external fill:#ECEFF1,stroke:#546E7A,color:#263238
    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1

    class P,I write
    class C,N write
    class K storage
    class PAY external
```

**What to notice:** checkout calls inventory synchronously (it needs a reservation) and everything else asynchronously. The rule is not "microservices talk over events"; it is "synchronous where correctness demands an answer, asynchronous everywhere else."

### 3.3 The Extraction Sequence

| Step | Module | Why now | Rollback | Stop rule |
|---:|---|---|---|---|
| 1 | notify | Ca = 0, highest change rate | Feature flag to in-process sender | Error rate > 0.5× baseline |
| 2 | catalog | Pure provider, adapter isolates callers | Adapter routes to monolith | Read p99 +5 ms |
| 3 | inventory | Write model only; reads stay projected | Dual-write, switch reads back | Divergence > 0 in 24 h |
| 4 | break ordering ↔ payments | Cycle blocks the final split | Keep synchronous path behind a flag | Event lag > 2 s |
| 5 | cart + ordering + payments | Now a DAG | Old module remains for one release | Any duplicate charge |
| 6 | delete tables | No references remain | Restore from backup (last resort) | Any 500 on a read path |

**The dual-write comparison.** During step 3, every write goes to both stores, and a job compares 1% of records every minute:

```text
Divergence = |old_store - new_store| / sampled
Threshold  = 0 records for 7 consecutive days
At 69 writes/s average, 1% sample = 0.69 records/s
7 days = ~417,000 compared records
```

If divergence is above zero, stop. A split that ships with a reconciler is a split that has not finished.

### 3.4 The Latency Cost, Measured

| Path | Before (in-process) | After (network) | Delta |
|---|---:|---:|---:|
| Cart → price | 0.4 ms | 2.1 ms | **+1.7 ms** |
| Cart → availability | 0.3 ms | 0.4 ms (cache) | +0.1 ms |
| Checkout → reserve | 0.6 ms | 2.8 ms | **+2.2 ms** |
| Checkout → order write | 1.1 ms | 1.4 ms | +0.3 ms |
| Order → notification | 0.2 ms | async | **−0.2 ms** |
| **Checkout p99** | **118 ms** | **122 ms** | **+4 ms** |

**The result is not "faster".** The split costs 4 ms on the checkout path and buys independent deploys, independent failure, and a 20×/week release cadence for the checkout team. That is the trade, stated honestly.

> [!IMPORTANT]
> A decomposition that cannot state its cost in latency, availability, and operational headcount is not a design. It is a preference.

### 3.5 The Distributed Monolith Detector

Run this checklist after any split. Three or more signals means you have a distributed monolith.

| # | Signal | Test | Fix |
|---:|---|---|---|
| 1 | Shared database | Any table with two writers | Assign one writer; others use API or events |
| 2 | Lockstep deploys | Services that must release together | Merge them or break the contract |
| 3 | Synchronous chain > 5 | Trace one request | Parallelize, cache, or merge |
| 4 | Distributed transaction | 2PC or a saga with no compensation | Redesign the boundary |
| 5 | Shared entity library | One JAR/npm package with all DTOs | Per-service contracts, published language |
| 6 | Chatty interface | > 10 calls to render one page | Coarser API or a projection |
| 7 | One team owns all services | Org chart test | Re-org or consolidate |
| 8 | Coordinated schema change | A migration requiring N releases | Data ownership is broken |

### 3.6 When to Consolidate

The reverse migration is real and under-discussed. Consolidate when:

1. Two services always deploy together (signal 2).
2. The network cost exceeds the independence benefit — a hot loop of 20 calls per request.
3. The team cannot staff on-call for the service count.
4. A bounded context's parts share one invariant and one change rate.

**The reported case.** The Prime Video monitoring team consolidated microservices and orchestration into one process and reported roughly 90% lower infrastructure cost. The relevant detail is not the number; it is that the split had been justified by scaling a step-function workflow that did not need independent scaling.

### Interviewer Interrupt

> **Interviewer:** "You have 11 engineers and 8 modules. How many services?"

<details>
<summary>Model answer</summary>

Probably four, not eight. The constraint is ownership: 11 engineers across three teams means one to three services per team, and every service needs an on-call rotation, a deploy pipeline, and a schema. Eight services would mean less than 1.5 engineers per service, which is how you get services nobody understands.

I would group by invariant and change rate: catalog, checkout (cart, order, payment), inventory and fulfillment, and notifications. Then I would extract them in dependency order — leaves and pure providers first, the ordering–payments cycle last — with an adapter and a dual-write comparison at each step. The service count is an output of the ownership and data decisions, not an input.

</details>

### Decision Fork: Split Checkout or Keep It Whole?

> **Choose:** `cart`, `ordering`, and `payments` share a transactional invariant — the order total and its authorization must agree. Do you split them into three services?

<details>
<summary>Reveal the recommendation</summary>

Keep them in one service. The invariant crosses all three, and splitting forces either a distributed transaction or a saga for something that is currently a local commit. You would pay network latency and partial failure to protect an invariant you already enforce for free.

Split only when a real force appears: the payment integration needs a different compliance boundary, the cart read load dwarfs the write load and needs independent scaling, or a separate team takes ownership. Those are legitimate reasons. "Smaller services are better" is not.

</details>

### Debug the Design

> **Scenario:** A team splits a monolith into nine services. Each service has its own repository but they share one PostgreSQL cluster and one `shared-models` library. Deploys are coordinated every Thursday. A checkout request makes eleven synchronous calls. The team says the migration succeeded because "we have microservices now." Find the bugs.

<details>
<summary>Reveal the bugs</summary>

1. **Shared database cluster.** Separate schemas on one cluster still share connections, locks, backup windows, and failure domains. A migration on one schema can lock a shared table or exhaust connections for all.
2. **Shared models library.** Every field change is a coordinated release across nine services. This is the strongest distributed-monolith signal after the shared database.
3. **Coordinated Thursday deploys.** The services cannot change independently, which was the entire point. They are one service with nine deploy scripts.
4. **Eleven synchronous calls.** Availability multiplies: 0.9995^11 = 99.45%, about 48 hours a year. Latency adds 11–33 ms before work begins.
5. **The success criterion is wrong.** "We have microservices" is a topology claim, not an outcome. The outcome is independent change, independent failure, and a measured release cadence.

The fix is not more services. It is to assign one writer per schema, replace the shared library with published contracts, merge services that always deploy together, and cut the call chain with caching or aggregation.

</details>

### Checkpoint 4 — The Split

<details>
<summary>Why does the extraction order start with the least-depended-on module?</summary>

Because the first extraction is where the team learns the adapter, dual-write, comparison, and cutover machinery. A mistake there should cost a delayed notification, not a lost order. Once the machinery is proven, the higher-value modules can move with confidence.

</details>

<details>
<summary>Why must a split state its latency cost?</summary>

Because every network boundary adds latency and failure modes, and those costs are permanent while the benefit — independent change — is only realized if the organization actually uses it. Stating the cost forces the comparison and exposes splits that are ceremonial.

</details>

<details>
<summary>What is the strongest signal of a distributed monolith?</summary>

Coordinated deploys. If two services must release together, they are one service with two pipelines. Shared databases and shared libraries are close behind, because they create the same coordination requirement indirectly.

</details>

---

## Failure Modes

| Failure | What the team sees | Detection | Fix |
|---|---|---|---|
| **Nano-services** | 40 services, 8 engineers, nobody on-call | Services per engineer > 3 | Merge by owner and invariant |
| **Shared database** | Migrations require N releases | Two writers on one table | Assign one writer, project the rest |
| **Cycle** | Neither service can deploy alone | Strongly connected component | Invert with an event |
| **Chatty interface** | One page makes 30 calls | Trace shows > 10 spans | Aggregate API or local projection |
| **Distributed transaction** | 2PC or saga for a local invariant | Cross-service locks | Merge the boundary |
| **Version skew** | Old and new consumers disagree | Contract test failures | Published language, consumer-driven contracts |
| **Org mismatch** | One team owns nine services | Ownership map | Re-org or consolidate |
| **Premature split** | Two services, one user, no independent change | Deploy correlation ≈ 1 | Merge until a real force appears |
| **Data duplication drift** | Two stores disagree | Reconciliation job | Fix the event contract or the ordering |
| **Lost events** | Projections miss records | Lag and gap alerts | Outbox, not dual write |

### Consistency Per Operation

| Operation | Consistency | Why |
|---|---|---|
| Order write | Strong, single service | Financial record |
| Inventory reservation | Strong, single service | Oversell is a defect |
| Catalog projection | Eventual, 1–5 s | Display only |
| Search index | Eventual, 1–60 s | Discovery, not authority |
| Notification | At-least-once, deduplicated | Duplicates are tolerable, loss is not |
| Analytics | Eventual, minutes | Reporting |

### Spot the Mistake

> A candidate says: "We will split the monolith into one service per database table, so every service owns exactly one table and the data is fully isolated."

<details>
<summary>Answer</summary>

That produces **nano-services** with chatty joins. A service boundary follows an invariant and an owner, not a table. An order and its lines must be written together to keep the total consistent, so they belong to one service even though they are two tables. A product and its images may belong to one service even if it owns twelve tables.

The test is not "one table per service"; it is "can this unit change, deploy, fail, and be owned independently?" Table-per-service fails the first and third: any query spanning two tables becomes a network call, and any transaction spanning two tables becomes a saga for something that was a local commit.

</details>

---

## Decision Log

| Decision | Alternative | Why | Reverse if |
|---|---|---|---|
| Split by data ownership and change rate | Split by layer or QPS | Independence is the goal | One team owns everything and ships weekly |
| 4 services for 11 engineers | One per bounded context | On-call and ownership constraints | Headcount doubles |
| Leaves and providers extracted first | Highest-value module first | Learn on low blast radius | The high-value module is also a leaf |
| Break cycles before extraction | Extract one side anyway | A cycle prevents independent deploys | The cycle is a genuine single invariant |
| One writer per table | Shared database | Schema changes must be independent | The data is a read-only reference set |
| Synchronous reserve, async notify | All async | Correctness needs an answer | Oversell is acceptable |
| Keep cart, order, payment together | Split into three | They share one invariant | Compliance forces a boundary |
| Merge services that always co-deploy | Keep them separate | They are one service | Independent roadmaps emerge |
| Modular monolith is a valid end state | Services always | Operational cost is real | Team scaling demands isolation |

---

## The 45-Minute Whiteboard Drill

You are given a monolith with 10 modules, 3 teams, and one shared database. Propose a decomposition.

| Minutes | What to do | What the interviewer watches |
|---|---|---|
| 0–5 | Clarify scale, team size, change frequency | Do you ask about ownership before technology? |
| 5–12 | Draw the module dependency graph | Do you find the cycle? |
| 12–20 | Score modules and propose 3–5 services | Is the service count justified by teams? |
| 20–30 | Choose data ownership per shared table | Do you allow a shared database? |
| 30–38 | Sequence the extraction with rollback | Do you start with a low-risk module? |
| 38–43 | State the latency and availability cost | Do you quantify the trade? |
| 43–45 | State what would stop the migration | Do you have a reversal condition? |

**Rubric:**

| Dimension | Weak (1) | Good (3) | Strong (4) |
|---|---|---|---|
| Boundary | By layer | By capability | By data ownership, change rate, and team |
| Data | Shared database | API calls | One writer per table, projections elsewhere |
| Sequence | Big-bang rewrite | Module by module | Adapter, shadow, dual-write, compare, cut over |
| Honesty | "Microservices scale" | Mentions trade-offs | States the measured latency and availability cost |

<details>
<summary>Show the model outline</summary>

1. **Frame:** 10 modules, 47 tables, 3 teams, 11 engineers, 1 deploy/week.
2. **Graph:** catalog is a pure provider; notifications is a leaf; ordering ↔ payments is a cycle.
3. **Target:** 4 services — Catalog, Checkout, Inventory & Fulfillment, Notifications.
4. **Data:** one writer per table; checkout owns orders, inventory owns stock, catalog owns products.
5. **Cycle:** payment publishes an event; ordering consumes it and remains the only writer of order status.
6. **Sequence:** notify → catalog → inventory → break cycle → checkout → delete tables.
7. **Verification:** shadow reads, dual-write comparison, zero divergence for 7 days.
8. **Cost:** +4 ms p99 on checkout, -0.2 ms by making notification async; 99.75% chain availability.
9. **Stop rule:** revert if divergence is non-zero or read p99 regresses by more than 5 ms.
10. **Close:** "A service is the smallest unit that can change, deploy, fail, and be owned independently."

</details>

---

## Interview Simulator

### Q1. How do you decide service boundaries?

<details>
<summary>Model answer</summary>

I start from data ownership and change rate, not from QPS or layers. I list the modules and their tables, build the dependency matrix, find cycles, and group so that each service has one owner, one writer per table, and one transactional invariant. Then I check the result against team size: one to three services per team, or nobody is on call for them. The boundary is valid when change, deploy, failure, and ownership are all independent.

**What earns the point:** data ownership and the ownership constraint, not a pattern name.

</details>

### Q2. What is a distributed monolith, and how do you detect one?

<details>
<summary>Model answer</summary>

Services that must be deployed, migrated, or reasoned about together. The strongest signal is coordinated deploys. Others are a shared database, a shared models library, a synchronous chain longer than five, distributed transactions, and one team owning everything. Three or more signals means the split added cost without independence.

**What earns the point:** naming deploy coordination as the primary signal.

</details>

### Q3. How do you migrate a shared table?

<details>
<summary>Model answer</summary>

Assign a single writer, then move readers to an API or an event-fed projection. Use an adapter so callers do not change, shadow the new path, dual-write and compare until divergence is zero for a week, then cut over and keep the old path as a rollback for one release. Finally delete the old table. Never run a reconciler in production permanently; it means the migration is unfinished.

**What earns the point:** the single-writer rule and the zero-divergence gate.

</details>

### Q4. When would you merge services back together?

<details>
<summary>Model answer</summary>

When they always deploy together, when the network cost exceeds the independence benefit, when the team cannot staff on-call for the count, or when they share one invariant and one change rate. The Prime Video consolidation is the public example. Merging is not a failure; it is correcting a boundary that was drawn for the wrong reason.

**What earns the point:** treating consolidation as a legitimate design move.

</details>

### Q5. How many services should a team own?

<details>
<summary>Model answer</summary>

One to three, as a rule of thumb. The constraint is operational: each service needs a pipeline, a dashboard, an on-call, a schema, and a contract. Above three per team, the fourth gets a stale runbook and no owner. The exact number depends on the service's criticality, but the direction is that service count should follow team count, not the other way around.

**What earns the point:** the operational constraint, not a number pulled from a blog.

</details>

### Q6. How do you keep a synchronous chain from cascading?

<details>
<summary>Model answer</summary>

Give every call a deadline derived from the request budget, not a fixed default. Add a bulkhead per dependency so one slow service cannot starve the others, and cap retries with jitter and a retry budget. Where the response does not need the result, make the call asynchronous. Then measure the chain: 0.9995^5 is 99.75%, so every hop you remove is worth more than a tuning pass.

**What earns the point:** deadline propagation, bulkheads, and the availability arithmetic.

</details>

---

## Flashcards

<details>
<summary>What is the primary reason to split a service?</summary>

Independent change: a different owner, change rate, invariant, or failure domain. Throughput is rarely the reason and is often a symptom of a query or key-design problem.
</details>

<details>
<summary>What is the test for a valid boundary?</summary>

The part can change, deploy, fail, and be owned independently. If any is false, the split costs more than it returns.
</details>

<details>
<summary>What is afferent and efferent coupling?</summary>

Afferent (Ca) is the number of modules that depend on this one. Efferent (Ce) is the number this one depends on. Instability is Ce / (Ca + Ce).
</details>

<details>
<summary>What is the zone of pain?</summary>

Low instability and low abstractness: a concrete module with many dependents, so it is hard to change and expensive to leave alone.
</details>

<details>
<summary>Why do coupling metrics miss cycles?</summary>

They are computed from pairwise counts and do not detect strongly connected components. A cycle can have balanced metrics and still prevent independent deploys.
</details>

<details>
<summary>What is the availability of five 99.95% services in a chain?</summary>

0.9995^5 = 99.75%, about 22 hours a year instead of 4.4. Availability multiplies down a synchronous chain.
</details>

<details>
<summary>Why is a shared database a distributed monolith?</summary>

Because the schema is a shared contract. A migration requires coordinating every writer and reader, so the services cannot deploy independently.
</details>

<details>
<summary>What is the strongest signal of a distributed monolith?</summary>

Coordinated deploys. If services must release together, they are one service with several pipelines.
</details>

<details>
<summary>Which module do you extract first?</summary>

A leaf or pure provider with a high change rate and few dependents, so the team learns the migration machinery on a low blast radius.
</details>

<details>
<summary>What is the single-writer rule?</summary>

Exactly one service writes each table. Everyone else calls its API or maintains a projection from its events.
</details>

<details>
<summary>When is a modular monolith the right end state?</summary>

When the team cannot operate more services, or the parts never change or fail independently. A modeling boundary does not require a network boundary.
</details>

<details>
<summary>What does a split cost?</summary>

Latency per hop, multiplied unavailability, partial failure handling, version skew, and operational headcount. A split that cannot state these is a preference.
</details>

<details>
<summary>How many services per team?</summary>

One to three. Each one needs a pipeline, dashboard, on-call, schema, and contract; beyond that, ownership decays.
</details>

---

## One-Screen Cheat Card

| Layer | Choice | Key number |
|---|---|---|
| Boundary | Data ownership + change rate + team | **1 writer per table** |
| Sizing | 1–3 services per team | **4 services, 11 engineers** |
| Chain | Synchronous only where correctness needs it | **≤ 3–5 hops** |
| Availability | Multiplies down the chain | **99.95%^5 = 99.75%** |
| Latency | Same-AZ hop | **1–3 ms p99** |
| Data | API or projection, never a shared table | **0 shared tables** |
| Migration | Adapter → shadow → dual-write → compare → cut | **0 divergence for 7 days** |
| Cycle | Invert with an event before splitting | **Ordering ↔ Payments** |
| Detector | Coordinated deploys = distributed monolith | **3+ signals = stop** |
| Reverse | Merge co-deploying services | **Consolidation is valid** |

**The one sentence:** *A service is the smallest unit that can change, deploy, fail, and be owned independently — and the data must move with it.*

---

## Glossary

| Term | Meaning |
|---|---|
| **Afferent coupling (Ca)** | The number of modules that depend on this one |
| **Efferent coupling (Ce)** | The number of modules this one depends on |
| **Instability (I)** | `Ce / (Ca + Ce)`; 0 is maximally stable, 1 maximally unstable |
| **Zone of pain** | Stable and concrete: many dependents, hard to change |
| **Strongly connected component** | A set of modules with a dependency cycle; none can be extracted alone |
| **Strangler** | Replacing a system incrementally behind a stable facade |
| **Event-carried state transfer** | Publishing state changes so consumers keep a local projection |
| **Distributed monolith** | Services that must be deployed and reasoned about together |
| **Published language** | A stable, versioned contract shared between contexts |
| **Nano-service** | A service too small to own a meaningful invariant or an on-call |

---

## Teach-Back Challenge

<details>
<summary>1. Why is throughput a weak reason to split a service?</summary>

Because a single database handles thousands of writes per second, and most systems are far below that. Splitting for throughput adds hops and partial failure while leaving the real bottleneck — a query, a lock, or a hot key — in place. Split for independent change, and scale the bottleneck directly.

</details>

<details>
<summary>2. Why must a split state its latency cost?</summary>

Because the latency and failure costs are permanent, while the benefit only materializes if the organization actually deploys independently. Naming the cost forces the comparison and exposes ceremonial splits.

</details>

<details>
<summary>3. What is the extraction order and why?</summary>

Leaves and pure providers first, the strongly connected component last. The first extraction is a rehearsal on a low blast radius, and a cycle prevents independent deploys until it is broken with an event or an inversion.

</details>

<details>
<summary>4. Why is a shared table worse than a network call?</summary>

A network call is an explicit contract with a version and a failure mode. A shared table is an implicit contract on column names, types, and write patterns, and it makes every schema change a joint release. The call is visible; the table is not.

</details>

<details>
<summary>5. When is consolidation the right answer?</summary>

When services always deploy together, when the network cost exceeds the independence benefit, when the team cannot staff on-call, or when the parts share one invariant and change rate. A boundary drawn for the wrong reason should be corrected, not defended.

</details>

---

## One-Minute Recall

<details>
<summary>Reveal the numbers</summary>

1. **1–3 services per team**; the worked example is **4 services for 11 engineers**.
2. **≤ 3–5 synchronous hops**; each same-AZ hop costs **1–3 ms p99**.
3. **0.9995^5 = 99.75%**, about **22 h/year** for five chained services.
4. **0 shared tables**; one writer per table.
5. **0 divergence for 7 days** before cutting over writes.
6. **47 tables → 4 services**, checkout p99 **118 → 122 ms**.

</details>

---

## Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can build a dependency matrix
- [ ] 3 — I can propose a service map with owners
- [ ] 4 — I can defend the boundary and the data decision
- [ ] 5 — I can sequence the migration and state its cost

If you scored 3 or below, re-read Level 1 and Level 2. If you scored 4–5, run the drill on a monolith you know.

---

## Related

- [Architecture review playbook](../architecture-review-playbook.md) — how to review the resulting design
- [Bounded contexts](../ddd/02-strategic-design.md) — the modeling origin of the boundary
- [DDD with microservices and teams](../ddd/07-ddd-microservices-and-teams.md) — team topology and context mapping
- [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) — the consistency consequence of a split
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — 2PC, sagas, outbox
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — what a bad boundary looks like at 3 a.m.
- [Strangler fig](../../CloudArchitecture/patterns/strangler-fig.md) — the migration pattern in detail
- [Amazon e-commerce case study](../ddd/09-case-study-amazon-ecommerce.md) — a full context map with seven models

---

*Calibrated to: Principal Engineer decomposition reviews — 4 services for 11 engineers, 0 shared tables, a 4 ms latency cost stated up front, and a migration that can be rolled back at every step.*
