# Service Consolidation: Merging Back

> **A split is a bet that two things change independently. Sometimes the bet loses.**
>
> The industry has a hundred playbooks for breaking a monolith and almost none for admitting that two services should be one. This is the missing half of the decision.

**Scale of the worked example:** 14 services · 9 teams · 12 deploys/day · 12 RPCs per checkout<br>
**Target:** Principal / Staff Engineer — platform strategy, cost, reliability, org design<br>
**Decision:** whether to merge, what boundary survives, and how to sequence it<br>
**Reading time:** 60 seconds · 10 minutes · 45 minutes<br>
**Prerequisites:** [Service decomposition](service-decomposition.md) · [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) · [Contract testing](contract-testing.md) · [DDD with microservices and teams](../ddd/07-ddd-microservices-and-teams.md)

> [!NOTE]
> **How to read the numbers.** The service count, RPC count, and availability figures are **stated assumptions** for a commerce platform. The arithmetic is the point; substitute your own measurements before making a decision.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The 30-second version](#the-30-second-version) | Name the signals for a merge |
| **⏱️ 10 minutes** | [Level 1](#level-1--the-coupling-evidence) + [Level 2](#level-2--the-merge-procedure) | Run the scorecard and the sequence |
| **🧠 45 minutes** | The full page + [the worked merge](#32-the-worked-merge) | Defend the boundary that survives |

### 🧭 Your Progress

- [ ] 30-second version
- [ ] The coupling evidence
- [ ] The consolidation scorecard
- [ ] The merge procedure
- [ ] The worked merge
- [ ] When not to merge
- [ ] Interview simulator
- [ ] Flashcards

---

## The 30-Second Version

**Problem.** A service split is justified by independent change, independent scaling, or independent ownership. When none of those materialise, the split is pure cost: every request pays a network hop, every deploy needs coordination, every incident spans two on-call rotations, and every transaction becomes a saga. The organisation keeps paying because "microservices" is the stated direction.

**Solution.** Measure the coupling. If two services share a data owner, an invariant, a team, and a deploy cadence, they are one service with a network boundary. Merge them behind a facade, move the calls in-process, combine the data ownership, and delete the old deployable. Keep the module boundary; remove the network one.

**Hardest part.** The merge is a migration, not a code move. Data ownership, transactions, retries, auth, and observability all change. A big-bang merge replaces one distributed failure mode with one very large blast radius.

**One sentence.** *A boundary must pay rent in independent change, independent scaling, or independent ownership — or it is just latency with a team name.*

> [!IMPORTANT]
> Consolidation is not a retreat from modularity. The module boundary, the data ownership rule, and the interface contract all survive. What disappears is the network hop, the separate deployable, and the duplicate operational surface.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Co-deploy rate | **92%** | The two services almost never ship independently |
| Synchronous RPCs per checkout | **12** | Each adds latency and a partial-failure branch |
| Availability, 5 chained at 99.95% | **99.75%** | 21.9 h/year, not 4.4 |
| Requests above per-service p99 | **11.4%** | `1 - 0.99^12`; the workflow p88 is a service p99 |
| Services after consolidation | **14 → 6** | Fewer deployables, same module boundaries |

---

## The Big Picture

```mermaid
flowchart LR
    A[cart-service] -->|RPC 8 ms| B[checkout-service]
    B -->|RPC| C[pricing-service]
    B -->|RPC| D[inventory-service]
    B -->|RPC| E[payment-service]
    A -.->|merge| F[checkout module<br/>cart + checkout]
    B -.->|merge| F
    F -->|RPC| C
    F -->|RPC| D
    F -->|RPC| E

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A,B client
    class F write
    class C,D,E read
```

**What to notice:** the merge removes one hop and one deployable, not the other boundaries. Pricing, inventory, and payment each keep a separate reason to exist: different read patterns, different data ownership, different compliance scope.

### Follow One Checkout Request

| Time | What happens | Where |
|---|---|---|
| **T+0** | Client calls checkout | Edge |
| **T+4 ms** | checkout calls cart to read the basket | RPC |
| **T+12 ms** | checkout calls pricing for the total | RPC |
| **T+20 ms** | checkout calls inventory to reserve | RPC |
| **T+188 ms** | inventory retries a timed-out reservation | RPC |
| **T+196 ms** | checkout calls payment | RPC |
| **T+240 ms** | Response returns; p99 budget is 300 ms | Client |
| **T+240 ms** | Two of the four calls were cart and pricing, both same-team, both co-deployed | Observation |

**What to notice:** the first two hops are between services that ship together, share a data owner, and are owned by one team. They are network boundaries without an independent-change reason.

### The Three Hard Problems

| # | Problem | The naive answer | The principal answer |
|---|---|---|---|
| 1 | **Which services?** | The smallest ones | The ones with shared data, invariant, team, and cadence |
| 2 | **How to merge?** | Copy the code into one repo | Facade, in-process calls, data ownership, then delete |
| 3 | **What survives?** | Nothing; it is a monolith | Module boundary, contract, data rule, and tests |

> [!NOTE]
> **Interview lens:** the interviewer is testing whether you can argue **against** a pattern you also recommend. A candidate who can say "this split is not paying for itself, and here is the scorecard" is showing judgment that a pattern recital cannot.

### Checkpoint 1 — The 60-Second Test

<details>
<summary>What is the strongest single signal that two services should merge?</summary>

They almost always deploy together. If 92% of changes to one require a change to the other, independent deployability — the main reason to split — does not exist. Co-change is the behaviour; co-deploy is the evidence.

</details>

<details>
<summary>Why is a shared database a merge signal rather than a design choice?</summary>

Because it means the services do not own their data independently. If two services write one table, they share an invariant and a schema, and the network boundary cannot enforce anything the database does not already couple. Either split the data or merge the services; the middle state is a distributed monolith.

</details>

<details>
<summary>What is the one-sentence test for a boundary?</summary>

Name the change that one side can ship without the other. If you cannot name it and date it, the boundary is not paying rent.

</details>

---

## Level 1 — The Coupling Evidence

### 1.1 The Consolidation Scorecard

Score each candidate pair. Five or more points is a merge candidate; three or four is a review; two or fewer is a real boundary.

| Signal | Points | How to measure |
|---|---:|---|
| Co-deploy rate above 80% | 2 | Deploy logs: changes touching both services |
| Same team owns both | 2 | Org chart and on-call rotation |
| Shared table or schema | 2 | Foreign keys, cross-service writes |
| Synchronous call on the critical path | 1 | Call graph and trace |
| Invariant spans both (transaction or saga) | 2 | A workflow with compensation |
| One request needs 3+ calls between them | 1 | Trace span count |
| Different scaling profile | −2 | Load shape and capacity plan |
| Different compliance scope | −3 | Data classification and audit |
| Different release cadence with real independence | −2 | Deploy frequency and change history |
| Different availability target | −1 | SLO documents |

### 1.2 The Arithmetic

```text
Availability of a synchronous chain:
  5 services at 99.95% each
  0.9995^5 = 0.997502  ->  99.75%
  downtime = 0.2498% x 8,760 h = 21.9 h/year

  After merging two hops:
  0.9995^3 = 0.998501  ->  99.85%
  downtime = 0.1499% x 8,760 h = 13.1 h/year

  One less hop saves 8.8 h/year of expected downtime.
```

```text
Latency of a fan-out:
  12 synchronous calls, each p99 = 40 ms
  P(all under 40 ms) = 0.99^12 = 0.886
  P(at least one over 40 ms) = 11.4%

  The workflow's p88 is the per-service p99.
```

```text
Deploy coordination:
  12 deploys/day
  92% touch both services
  coordinated deploys = 11/day
  coordination cost = 11 x 20 min = 3.7 engineer-hours/day
```

The arithmetic is the argument. A boundary that costs 8.8 hours of availability, 11 coordinated deploys a day, and a slice of every request's latency must buy something more than a diagram.

### 1.3 The Distributed Monolith Detector

| Symptom | What it means |
|---|---|
| Two services deployed together | The boundary is not independent |
| One request crosses the same pair 3+ times | Chatty interface; the data wants to be local |
| A saga with two steps and one compensation | A transaction split by a network |
| Shared database or table | Data ownership never moved |
| One team on call for both | Ownership never split |
| Contract changes every sprint | The interface is not stable enough to be a boundary |
| The services scale together | No independent capacity reason |

### Checkpoint 2 — The Arithmetic

<details>
<summary>Why does merging two of five services improve availability by less than the naive "one less hop" intuition?</summary>

Because availability multiplies, so removing one factor from a product of five improves the result by the size of that factor, not by a fixed amount. `0.9995^4 / 0.9995^5 = 1/0.9995 ≈ 1.0005`, so the improvement is about 0.05 percentage points per hop at this reliability. The bigger wins come from removing the **retry and failure branches** around the hop, which the multiplication does not model.

</details>

<details>
<summary>At 12 calls with a 40 ms p99, why is 11.4% the right number?</summary>

Because the probability that all 12 calls are under their individual p99 is `0.99^12`, assuming independence. The complement, 11.4%, is the share of requests where at least one call exceeds 40 ms. That is why a workflow built from p99-compliant services has a much worse tail than any individual service.

</details>

---

## Level 2 — The Merge Procedure

### 2.1 The Sequence

```text
1. Measure        co-deploy, call graph, shared tables, on-call
2. Decide         which pair, and which boundary survives
3. Facade         route the calls through one in-process interface
4. Move calls     replace the RPC with a function call, behind a flag
5. Move data      one owner, one schema, one migration
6. Delete         remove the old deployable and its pipeline
7. Verify         latency, availability, deploy frequency, pages
```

### 2.2 The Facade First

Before moving code, put an interface in front of the calls:

```text
Before:
  checkout ---RPC---> cart

After:
  checkout ---> CartPort (in-process interface)
                   |-- RPC adapter (flag on)
                   |-- local adapter (flag off)
```

The facade lets you switch the transport per request, compare results, and roll back without a code revert. It also forces the interface to be explicit, which is the part that survives the merge.

### 2.3 Moving the Data

| Option | Mechanism | When |
|---|---|---|
| **Same database, separate schemas** | One cluster, two schemas, one owner | The merge is about deployables, not storage |
| **Same database, same schema** | Tables combined | The invariant is a join or a transaction |
| **Keep separate databases** | Calls stay remote | The data genuinely has different scaling or compliance |

The merge is not complete while two services write one table. Pick an owner and move the writes, or keep the databases separate and accept the RPC.

### 2.4 What Changes Operationally

| Concern | Before | After |
|---|---|---|
| Deploy | Two pipelines, coordinated | One pipeline |
| On-call | Two rotations | One rotation, one runbook |
| Auth | Service-to-service identity | In-process call, one identity |
| Retries | Per hop | One policy at the edge of the module |
| Tracing | Two spans, a network hop | One span, or a local child span |
| Capacity | Two autoscaling policies | One, sized for both workloads |
| Failure domain | Two blast radii, plus the network | One blast radius |

> [!WARNING]
> The merged service inherits the **union of the blast radii**. If the cart code can exhaust the connection pool, it now takes checkout down with it. That is the cost of consolidation, and it must be mitigated with bulkheads, separate pools, and circuit breakers inside the module — the same tools, now applied in-process.

### Checkpoint 3 — The Design

<details>
<summary>Why use a facade before moving code?</summary>

Because it makes the transport swappable. You can route 1% of traffic through the local adapter, compare latency and results, and roll back with a flag rather than a deploy. It also exposes the real interface, which is the boundary that survives the merge.

</details>

<details>
<summary>What is the biggest operational risk of a merge?</summary>

The blast radius. Two failure domains become one, so a resource leak or a bad deploy in the merged code affects both workloads. The mitigation is internal isolation: separate connection pools, bulkheads, timeouts, and circuit breakers per module, plus a deploy that can still be rolled back independently at the code level.

</details>

---

## Level 3 — The Deep Dives

### 3.1 When Not to Merge

| Reason to stay split | Why it survives the scorecard |
|---|---|
| **Different compliance scope** | PCI, PHI, or residency boundaries are not organisational preferences |
| **Different scaling profile** | A search service at 10× the CPU of checkout should scale separately |
| **Genuine independent change** | Different release cadence with measured independence |
| **Different availability target** | A 99.99% service should not inherit a 99.9% neighbour's failures |
| **Different technology constraint** | A GPU inference service and a CRUD API |
| **A real team boundary with a stable contract** | Two teams that ship independently and rarely coordinate |

The scorecard is a guide, not a rule. A negative signal can outweigh several positive ones.

### 3.2 The Worked Merge

**The estate.** 14 services, 9 teams. Checkout path: `cart`, `checkout`, `pricing`, `inventory`, `payment`.

**The evidence.**

| Pair | Co-deploy | Same team | Shared table | Critical path | Invariant | Score |
|---|---:|---:|---:|---:|---:|---:|
| cart + checkout | 92% | Yes | Yes | Yes | Yes (reservation) | **8** |
| checkout + pricing | 40% | No | No | Yes | No | 1 |
| checkout + inventory | 25% | No | No | Yes | Yes (saga) | 3 |
| checkout + payment | 10% | No | No | Yes | No (PCI) | −2 |

**The decision.** Merge `cart` and `checkout`. Keep `pricing` (different read pattern, 10× QPS, separate cache), `inventory` (different data owner, separate consistency requirement), and `payment` (compliance boundary).

**The sequence.**

1. Facade `CartPort` in checkout, with RPC and local adapters.
2. Route 1% of traffic locally; compare latency and cart contents.
3. Move cart tables into the checkout schema; one writer.
4. Route 100% locally; keep the RPC adapter for a week.
5. Delete the cart deployable and its pipeline.
6. Merge the on-call rotations and runbooks.

**The result.**

| Metric | Before | After |
|---|---:|---:|
| Services | 14 | 13 |
| Checkout p99 | 240 ms | 212 ms |
| Checkout-path availability | 99.75% | 99.80% |
| Coordinated deploys/day | 11 | 4 |
| On-call rotations for the path | 3 | 2 |
| Pages/month from cart-checkout interaction | 9 | 0 |

The service count moved by one. The operational improvement came from removing a boundary that was never independent, not from a dramatic reduction in service count.

### 3.3 The Module Boundary That Survives

```text
checkout-service
  /cart        module: Cart, CartRepository, CartPolicy
  /checkout    module: Checkout, OrderRepository, CheckoutPolicy
  /shared      module: Money, CustomerId
```

| Rule | Enforcement |
|---|---|
| Cart code cannot import checkout internals | Architecture test or module linter |
| One module owns each table | Schema ownership test |
| Cross-module calls go through a published interface | Interface review |
| Each module has its own metrics and logs | Naming convention |
| A module can be extracted again | The facade is still there |

The facade is what makes the merge reversible. If the modules diverge later, the local adapter becomes an RPC adapter again, and the boundary returns without a rewrite.

### 3.4 The Consolidation Programme

A single merge is a project. A programme needs a rule.

```text
Quarter 1: score all pairs, merge the top two
Quarter 2: merge the next three, measure the change
Quarter 3: stop; review the scorecard for the remaining candidates
```

| Stage | What to measure | Success looks like |
|---|---|---|
| Score | Co-deploy, shared tables, on-call | A ranked list with evidence |
| Merge one pair | Latency, availability, deploy count | One fewer hop, no incident |
| Merge the next | Same metrics, plus team load | Compounding improvement |
| Stop | Marginal candidates | The scorecard says two points or fewer |

**The stop rule matters.** A consolidation programme that never stops becomes a monolith rewrite. The scorecard is the brake.

### Checkpoint 4 — The Deep Dive

<details>
<summary>Why is the service count a poor success metric for consolidation?</summary>

Because the benefit comes from removing **unjustified** boundaries, not from reducing a number. Merging two tiny services that genuinely scale independently makes the system worse. The metrics that matter are coordinated deploys, path latency, availability, pages, and cognitive load — not the count.

</details>

<details>
<summary>What makes a merge reversible?</summary>

The facade. If the in-process adapter can be swapped back to an RPC adapter without rewriting the callers, the merge is a transport decision rather than an architectural commitment. That also makes the module boundary testable: if it cannot be extracted, it was never a boundary.

</details>

<details>
<summary>How do you prevent the merged service from becoming a new monolith?</summary>

Module boundaries with enforced imports, one owner per table, published interfaces, and per-module observability. The merge removes the network hop, not the discipline. If the team cannot enforce module boundaries in one process, it could not enforce service boundaries across processes either — it just paid more for the illusion.

</details>

---

## Failure Modes: What the User Sees

| Failure | What the user sees | Detection | Recovery | Prevention |
|---|---|---|---|---|
| **Big-bang merge** | A long freeze, then a broad outage | Deploy freeze, error spike | Roll back the deployable | Facade and phased traffic |
| **Shared table remains** | Two writers, silent conflicts | Write conflict metrics | Pick an owner, migrate | Data ownership in the plan |
| **Blast radius grows** | A cart bug takes down checkout | Correlated errors | Bulkheads, rollback | Internal isolation |
| **Module boundary erodes** | The code becomes entangled | Import graph, review | Architecture tests | Enforced modules |
| **Team loses ownership** | Nobody knows who owns the merged code | On-call confusion | One owner, one runbook | Ownership before merge |
| **Merge for the wrong reason** | Slower delivery, no benefit | Deploy frequency, lead time | Re-split behind the facade | Scorecard evidence |

**The pattern:** a bad merge looks like a monolith with extra steps. The user sees a broader outage and slower delivery, not a cleaner architecture.

---

## At 10× Scale

| Bottleneck | Symptom | Fix |
|---|---|---|
| **Blast radius** (first) | One module's bug affects all traffic | Bulkheads, separate pools, cell-based deploys |
| Deploy size | The merged service deploys slowly | Module-level feature flags; independent release trains |
| Team ownership | One team owns too much | Split the team, not necessarily the service |
| Build time | CI exceeds the feedback loop | Incremental builds; module caching |
| Coupling regrowth | Modules import each other | Architecture tests, regular scorecard review |

**The first bottleneck is the blast radius.** Consolidation removes a network failure domain and creates a shared process failure domain; isolation inside the process is the price of the merge.

---

## Common Mistakes

| Mistake | Why it fails | Fix |
|---|---|---|
| Merging by service count | The number is not the goal | Merge by scorecard evidence |
| Big-bang code move | Large blast radius, no rollback | Facade and phased traffic |
| Keeping the RPC after the merge | The hop remains without the benefit | Move calls in-process |
| Forgetting the data | Two writers in one table | One owner, one migration |
| Merging across compliance scopes | Audit failure | Keep the boundary |
| No module enforcement | A new monolith | Architecture tests |
| Never stopping | A rewrite by another name | A stop rule on the scorecard |

### Spot the Mistake

> A candidate merges five services into one in a single sprint because they share a database. What did they miss?

<details>
<summary>Answer</summary>

Sharing a database is a signal to merge the **data ownership**, not necessarily all five deployables. Pricing, inventory, and payment may have different scaling, compliance, and availability needs that outweigh the shared database. The candidate also skipped the facade and the phased migration, so the merge has a five-service blast radius and no rollback. The correct move is to score each pair, merge the ones with shared ownership and cadence, and keep the ones with negative signals.

</details>

---

## Decision Log

| Decision | Chosen | Rejected | Reversal condition |
|---|---|---|---|
| Merge cart + checkout | Yes, score 8 | Keep separate | Cart's scaling diverges 5× from checkout |
| Keep pricing separate | Yes, score 1 | Merge | Pricing stops being a shared read-heavy service |
| Keep payment separate | Yes, compliance | Merge | Never while PCI scope applies |
| Transport | Facade, then in-process | Direct code move | The modules diverge and need extraction |
| Module enforcement | Import tests and table ownership | Convention only | The team cannot maintain the tests |
| Programme stop | Scorecard ≤ 2 | Merge until one service | A new coupling signal appears |

**The one-way door:** the data merge. Once two schemas share a table, the ownership boundary is gone until a migration restores it.

---

## The 45-Minute Drill

| Minute | Task | Output |
|---:|---|---|
| 0–5 | Score the top five pairs | A ranked table |
| 5–15 | Pick the merge and the boundary that survives | One decision |
| 15–25 | Write the facade and traffic plan | Three steps |
| 25–35 | Write the data migration | Owner and sequence |
| 35–45 | Write the success metrics and the stop rule | Five metrics |

**Rubric:** 1 — knows why a merge can be right. 2 — scores the pairs. 3 — designs the facade. 4 — handles data and blast radius. 5 — measures and stops.

<details>
<summary>Model outline</summary>

Pair: cart + checkout, score 8. Keep pricing, inventory, payment. Facade: `CartPort` with RPC and local adapters; 1% local, compare, 100%, delete the old service. Data: move cart tables into the checkout schema with one writer. Metrics: p99 down 28 ms, availability up 0.05 points, coordinated deploys 11 to 4, pages 9 to 0. Stop rule: no pair above 4 points.

</details>

---

## Interview Simulator

### Q1. "When would you merge two microservices?"

<details>
<summary>Model answer</summary>

When the split is not paying for itself. I would measure co-deploy rate, shared tables, whether one team owns both, whether an invariant spans them, and whether they scale differently. If they ship together, share data, and share an owner, the network boundary is cost without benefit. I would merge behind a facade, move the calls in-process, consolidate the data ownership, and keep the module boundary.

</details>

**What earns the point:** the evidence, not a philosophy.

### Q2. "Doesn't merging increase the blast radius?"

<details>
<summary>Model answer</summary>

Yes, and that is the main cost. Two failure domains become one process, so a leak in one module can take down both. I mitigate it with internal isolation: separate connection pools, bulkheads, timeouts, and circuit breakers per module, plus a deploy that can be rolled back at the code level. The trade is a smaller **network** failure surface for a larger **process** failure surface, and it is worth it when the network boundary was never independent.

</details>

**What earns the point:** naming the cost and the mitigation, not pretending it is free.

### Q3. "How do you merge without a big-bang rewrite?"

<details>
<summary>Model answer</summary>

A facade first: an in-process interface with two adapters, RPC and local. Route a small percentage through the local adapter, compare latency and results, then move the data ownership, then route 100%, then delete the old deployable. Every step is reversible with a flag. The facade also becomes the module boundary that survives.

</details>

**What earns the point:** the phased sequence and the reversible transport.

### Q4. "What would stop you from merging?"

<details>
<summary>Model answer</summary>

A compliance boundary, a genuinely different scaling profile, a different availability target, or measured independent change. Payment is the obvious one: PCI scope is not an organisational preference. A search service at 10× the CPU of checkout should scale separately even if the teams are friendly. The scorecard has negative signals for exactly these cases.

</details>

**What earns the point:** negative signals and a concrete example.

### Q5. "How do you know the merge worked?"

<details>
<summary>Model answer</summary>

Path p99, availability, coordinated deploys per day, pages from the interaction, and on-call load. In the worked example, p99 fell 28 ms, availability rose 0.05 points, coordinated deploys fell from 11 to 4, and the interaction pages went to zero. Service count is not the metric; the operational coupling is.

</details>

**What earns the point:** operational metrics, not the service count.

### Interviewer Interrupt

> **Interviewer:** "Our CTO says microservices are the strategy. How do you argue for a merge?"

<details>
<summary>Model answer</summary>

I would not argue against microservices; I would argue for the boundary test. A service boundary is justified by independent change, scaling, or ownership. I would bring the co-deploy rate, the shared table, the on-call overlap, and the latency cost of the hop, and show that this particular pair has none of the three. The proposal is to keep the module boundary and remove the network one, which is consistent with the strategy rather than against it.

</details>

---

## Flashcards

<details>
<summary>What is the strongest signal that two services should merge?</summary>

They almost always deploy together. Independent deployability is the main reason to split.
</details>

<details>
<summary>What four things must two services share to justify a merge?</summary>

A data owner, an invariant, a team, and a deploy cadence.
</details>

<details>
<summary>What is a distributed monolith?</summary>

Services with network boundaries but shared data, coupled deploys, and one owner — the costs of distribution without the benefits.
</details>

<details>
<summary>What is the facade pattern in a merge?</summary>

An in-process interface with two adapters, RPC and local, so the transport can be switched per request and rolled back.
</details>

<details>
<summary>What is the main cost of a merge?</summary>

A larger blast radius: two failure domains become one process.
</details>

<details>
<summary>How do you mitigate the blast radius?</summary>

Bulkheads, separate connection pools, timeouts, circuit breakers, and module-level rollback.
</details>

<details>
<summary>What survives a merge?</summary>

The module boundary, the data ownership rule, the interface contract, and the tests.
</details>

<details>
<summary>Why is service count a poor success metric?</summary>

Because the benefit is removing unjustified boundaries, not reducing a number. Two independent services should stay split.
</details>

<details>
<summary>What is the stop rule for a consolidation programme?</summary>

Stop when no candidate pair scores above the threshold — typically four points on the scorecard.
</details>

<details>
<summary>What is the arithmetic cost of five chained services at 99.95%?</summary>

99.75% availability, or 21.9 hours a year, versus 4.4 hours for one service.
</details>

<details>
<summary>Why does 12 calls at p99 40 ms mean 11.4% of requests exceed 40 ms?</summary>

Because `1 - 0.99^12 = 11.4%`; at least one call is over its p99.
</details>

<details>
<summary>When should you keep separate databases after a merge?</summary>

When the data has different scaling, compliance, or availability requirements, and the RPC cost is acceptable.
</details>

---

## One-Screen Cheat Card

```text
BOUNDARY TEST
  name the change one side ships without the other
  if you cannot, it is not a boundary

SCORECARD
  +2 co-deploy > 80%
  +2 same team
  +2 shared table
  +2 invariant spans both
  +1 sync call on critical path
  +1 3+ calls between them
  -2 different scaling
  -3 different compliance
  -2 real independent cadence
  -1 different availability target

ARITHMETIC
  5 at 99.95% = 99.75% = 21.9 h/year
  3 at 99.95% = 99.85% = 13.1 h/year
  12 calls, p99 40 ms -> 11.4% over 40 ms

SEQUENCE
  facade -> local adapter -> data ownership -> 100% -> delete

COST
  blast radius grows
  mitigate with bulkheads and pools

METRICS
  p99, availability, coordinated deploys, pages
  not service count

STOP
  no pair above 4 points
```

---

## Glossary

| Term | Meaning |
|---|---|
| **Consolidation** | Merging services that do not justify an independent boundary |
| **Distributed monolith** | A system with network boundaries but coupled data, deploys, and ownership |
| **Co-deploy rate** | The share of changes that require deploying both services |
| **Facade** | An interface that hides whether a call is local or remote |
| **Bulkhead** | Isolating a resource pool so one module cannot exhaust another's |
| **Blast radius** | The set of users and features affected by a failure |
| **Modular monolith** | One deployable with enforced internal module boundaries |
| **Stop rule** | The threshold at which a consolidation programme ends |

---

## One-Minute Recall

1. What is the strongest merge signal?
2. What four things must be shared?
3. What is the availability of five chained 99.95% services?
4. What is the main cost of a merge?
5. What is the first step of the sequence?
6. What is the success metric?

<details>
<summary>Answers</summary>

1. Co-deploy rate above 80%. 2. Data owner, invariant, team, deploy cadence. 3. 99.75%, or 21.9 hours a year. 4. A larger blast radius. 5. The facade with two adapters. 6. Operational coupling: p99, availability, coordinated deploys, pages.

</details>

### Teach-Back Challenge

Explain to a CTO, without notes, why merging two services can make the platform more reliable.

<details>
<summary>Model answer</summary>

The two services ship together almost every time, share a database, and are owned by one team, so the network boundary between them is not buying independent change. It is buying a network hop, a second failure mode, and a second on-call rotation. Every checkout request pays that hop, and the availability of the chain is the product of its parts: five services at 99.95% is 99.75%, not 99.95%. Merging the two that were never independent removes a hop and a rotation while keeping the module boundary and the data ownership rule inside one process. It does increase the blast radius, so we isolate the modules with separate pools and circuit breakers. The result is fewer coordinated deploys, lower p99, and fewer pages, not a return to a monolith.

</details>

### Confidence Check

- [ ] 1 — I recognize the terms
- [ ] 2 — I can explain the scorecard
- [ ] 3 — I can design the merge sequence
- [ ] 4 — I can defend the blast-radius trade
- [ ] 5 — I can argue both sides of a split

---

## Related

- [Service decomposition](service-decomposition.md) — the other half of the decision
- [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) — the workflow a merge may remove
- [Contract testing](contract-testing.md) — the interface that survives
- [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) — the infrastructure a merge reduces
- [DDD with microservices and teams](../ddd/07-ddd-microservices-and-teams.md) — team topology
- [Architecture review playbook](../architecture-review-playbook.md) — the review that asks for the scorecard

---

*Calibrated to: Principal Engineer platform interviews — the boundary test, the scorecard, the facade, and the blast radius you accept for one less hop.*
