# The Art of Scalability

> **One-line tension.** Every system eventually hits a wall, and the fix is never a single axis: clone it, split it, or shard it — in that order, and only as far as the bottleneck requires.

**Book card:** Martin L. Abbott and Michael T. Fisher · 2nd edition, 2015 (Addison-Wesley) · Scalability, architecture, engineering leadership · **Tier C** · **60 sec / 10 min / 45 min**
**Best for:** Any "how would you scale X?" answer, org-design questions, and capacity trade-offs.
**Skip if:** You need replication and consensus internals; read [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md).
**Prerequisites:** [CAP and PACELC](../../Architecture/distributed-systems/cap-and-pacelc.md) · [Partitioning strategies](../../Architecture/distributed-systems/partitioning-strategies.md) · [URL shortener](../../HLD/designs/url-shortener.md)

### Your Progress

- [ ] 60-second version
- [ ] The Scale Cube
- [ ] People and process
- [ ] The toolkit
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | Name the three axes and the order |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Map a bottleneck to an axis and its cost |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend the sequencing under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Growth arrives before the architecture is ready. Teams treat scalability as a performance ticket, then meet the next wall. The book's claim is that scaling is a small set of structural decisions with a defensible order.

### The Central Claim

Three axes cover every scaling move: clone the application (X), split it by function (Y), or partition its data (Z). The axes multiply, so three 10× moves compound to 1,000×. The binding constraint is usually the organization, not the code.

### The Mechanism in Three Moves

1. **Name the bottleneck.** Compute, deployment coupling, or data volume — each maps to one axis.
2. **Take the cheapest axis first.** X, then Y, then Z. Each step converts a hardware cost into a permanent operational one.
3. **Reshape the org at the same time.** Conway's Law makes the architecture mirror the communication structure whether you plan it or not.

### The Strongest Counterargument

The book is a management text with a technology section, and its 20 laws are heuristics, not measurements. Two systems at identical QPS can need different axes. The cube tells you where to look, not where the threshold is.

### One Sentence

Clone, split, shard — in that order, at the cheapest axis that clears the bottleneck, with the org designed to match.

> [!IMPORTANT]
> The cube is a search order, not a checklist. Spend X before Y and Y before Z, because each axis buys capacity with operational complexity that never goes back.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---:|---|
| Axes | 3 | X, Y, Z. Naming the axis is the first sentence of a credible scaling answer. |
| Allowed downtime at 99.99% | 52 minutes/year | The four-nines budget. Each extra nine costs roughly 10× in infrastructure and operations. |
| Downtime cost | ~$114K/hour | Direct revenue for a $1B/year business ($1B / 8,760 h). Use it to fund or reject HA work. |
| Keys moved when a shard joins | 1/N | Consistent hashing moves a fraction; modulo hashing moves nearly all. |
| Combined capacity | 1,000× | Three independent 10× axes multiplied, not added. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Growth hits a limit] --> B[Optimize and cache]
    B --> C[X: clone stateless tier]
    C --> D{What is still saturated?}
    D -->|teams or SLAs| E[Y: split by function]
    D -->|data or writes| F[Z: shard by key]
    E --> G[SLO, review, error budget]
    F --> G

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A client
    class B,C write
    class D risk
    class E,F storage
    class G read
```

Legend: blue input, green cheap moves, red axis decision, orange structural move, purple governance. The two exits are alternatives, not a sequence — the saturated resource picks the axis.

## The 10-Minute Tour

### Cluster 1 — The Scale Cube

| Axis | Move | Apply when | First failure |
|---|---|---|---|
| X | Clone the app behind a load balancer; externalize sessions | The tier is stateless or read-heavy | The shared database saturates |
| Y | Split by verb, noun, or team boundary | Deploy cadence, SLAs, or reliability targets diverge | Distributed transactions and tracing |
| Z | Partition by hash, range, geography, or segment | Data or write throughput exceeds one node | Cross-shard scatter-gather |

<details>
<summary>Reference detail — the axes, their limits, and the combinations</summary>

**X.** N clones behind a load balancer, round-robin or least-connections. Requires session externalization (Redis, DynamoDB) and no sticky sessions. It does not reduce database load, code complexity, or cache-coherence work.

**Y.** Split by verb (read vs write, CQRS), by noun or domain, or by team boundary. Apply when the monolith blocks deploys, or when functions have different scaling or reliability needs.

| Benefit | Cost |
|---|---|
| Independent deployment | Distributed transactions (saga) |
| Independent scaling | Network latency |
| Fault isolation | Discovery and coordination |
| Team autonomy | Harder consistency |
| Smaller blast radius | Distributed tracing |

**Z.** Each instance owns a subset of customers, products, or requests.

| Strategy | Property |
|---|---|
| Hash: `shard_id = hash(customer_id) % N` | Even spread when key cardinality is high |
| Range: A–M, N–Z | Fast range queries; hotspot-prone |
| Geography: EU shard, US shard | Latency and data residency |
| Segment: free vs paid tier | Isolation for premium customers |

Apply when data exceeds one node, tenant isolation is required, residency rules apply (GDPR), or the database saturates after X. Costs: scatter-gather, resharding, hotspot monitoring. Consistent hashing moves only 1/N of keys when a shard joins; virtual nodes even out the ring, so 500M users fit on 16 shards with 256 virtual nodes.

| Combination | When to use | Example |
|---|---|---|
| X | Early scale, one team | Startup at 1M users |
| XY | Many teams, different SLAs | Product at 10M users |
| XZ | Heavy writes on one function | Metrics ingestion |
| YZ | Domain services, sharded stores | E-commerce at 100M users |
| XYZ | Enterprise scale | FAANG-level system |

</details>

### Cluster 2 — People and Process Scale First

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Conway's Law | Architecture mirrors the communication structure | Choosing Y-axis boundaries | Microservices for a five-person team |
| Org shape | Product teams own a vertical slice; platform ships tooling as a product | Every reorg | Platform as gatekeeper |
| Rollout ladder | Dark launch, canary at 1–5%, rings to 100% | Any user-facing change | Big-bang release |
| Incident loop | MTTR over MTBF; each P1 produces an ADR | After every incident | Blameless post-mortems with no decision record |

<details>
<summary>Reference detail — structures, culture, rollouts, incidents</summary>

**Trinity of scale:** every scaling problem touches people, process, or technology.

**Conway's Law:** organizations that design systems are constrained to produce designs that copy their own communication structures. The inverse is usable — restructure into autonomous product teams first if you want microservices. If the org is one monolithic team, a monolith is correct.

| Structure | Strength | Scaling risk |
|---|---|---|
| Functional, centralized platform | Consistency, shared standards | Every team waits on the platform |
| Feature teams, embedded specialists | Fast delivery | Fragmentation, inconsistent standards |
| Matrix | Flexibility | Ambiguous ownership, slow decisions |
| Product teams, embedded platform engineers | Autonomy plus consistency | Needs strong internal API contracts |

The principal engineer sets a vision teams can execute alone, writes RFCs that cut coordination, spots organizational coupling that mirrors technical coupling, defines internal API contracts, and owns the scalability review. Deployment frequency is a leading indicator of engineering health.

**Culture:** blameless post-mortems; on-call for a service you did not write forces documentation; chaos engineering at low blast radius; SRE ownership so the people who ship also operate.

| Technique | Mechanism | Use when |
|---|---|---|
| Dark launch | Run the new path, discard the result | Validate before exposure |
| Canary | Route 1–5% of traffic to the new version | Catch errors early |
| Feature flag | Toggle per user or cohort at runtime | A/B tests, kill switch |
| Blue-green | Two environments, switch at the load balancer | Zero downtime, instant rollback |
| Rings | Employees, then 1%, 10%, 100% | Staged validation |

**Incidents:** P0 business-critical (all-hands), P1 significant user impact (on-call plus lead), P2 degraded experience (on-call), P3 minor. Invest in detection and auto-remediation over failure elimination; every incident that exposes a design weakness produces an ADR.

**Agile at scale:** sprint cadence cannot hold a multi-quarter rewrite, so plan quarterly; architecture needs budgeted spike time; technical debt belongs on the roadmap as first-class work.

</details>

### Cluster 3 — Technology in Escalation Order

| Lever | Mechanism | Use when | Misuse |
|---|---|---|---|
| Cache ladder | CDN, gateway, in-process LRU, Redis at 1–10 ms | Read:write exceeds 10:1 | Caching with no invalidation rule |
| Database ladder | Index, replica, pool, bigger box, cache, CQRS, Y, Z, NoSQL | The database is the bottleneck | Sharding first |
| Async | Queue every write the user does not wait for | Fan-out, slow downstreams | At-least-once without idempotency |
| Cloud | Stateless nodes; autoscale on CPU above 70% or queue depth | Demand is elastic | Stateful nodes behind a load balancer |
| Observability | Metrics, logs, traces; RED and USE | Before the first incident | Dashboards without SLOs |

<details>
<summary>Reference detail — caching, databases, async, cloud, SLO math</summary>

**Caching.** CDN (Cache-Control, ETags, TTL), gateway (Nginx, Varnish), in-process (LRU, bounded), distributed (Redis, Memcached, 1–10 ms), then the database as the read of last resort.

| Strategy | Mechanism | Best for |
|---|---|---|
| TTL | Expire after N seconds | Tolerable staleness |
| Write-through | Cache and database together | Strong consistency |
| Write-back | Cache now, flush asynchronously | High writes, loss tolerable |
| Cache-aside | Read the database on a miss, populate | Most systems |
| Read-through | Cache fetches transparently on a miss | Simpler code |

A stampede is N simultaneous misses on one hot key. Fix it with probabilistic early expiration (recompute just before TTL, probability proportional to recompute time), a mutex so one request fetches, or a background refresh.

**Database ladder, in order:** indexes and query optimization; one to five read replicas (about 80% of read load); connection pooling (PgBouncer, ProxySQL); vertical scaling, temporary and costly; caching; CQRS; functional decomposition; sharding; then RDBMS to NoSQL.

| Criterion | SQL | NoSQL |
|---|---|---|
| Relationships | Complex joins | Documents or key-value |
| Schema | Stable | Flexible |
| Consistency | ACID | Eventual acceptable |
| Queries | Ad hoc, analytical | Predictable, narrow |
| Scale mode | Replicas plus sharding | Native horizontal writes |
| Transactions | Multi-table | Single-document |

Sharding-key selection is the most consequential decision: high cardinality spreads load; low hotspot correlation keeps writes off the newest shard; immutability avoids moving records; query alignment keeps the common query on one shard.

**Async.** Synchronous calls chain latency, cascade failures, and couple availability. Use async for writes the user does not wait on, for fan-out, and where partial failure must not roll back the transaction.

| Guarantee | Systems | Rule |
|---|---|---|
| At-most-once | SNS, UDP | May lose; never duplicates |
| At-least-once | SQS, Kafka, RabbitMQ | Consumer must be idempotent |
| Exactly-once | Kafka transactions | Producer and consumer coordination |

Backpressure: autoscale consumers on queue depth, rate-limit producers, dead-letter past the retry count. Circuit breaker: above a threshold such as 50% errors over 10 s, open for a cool-down near 30 s, then probe once.

**Cloud.** Statelessness is the prerequisite for elasticity. Scale out at CPU above 70%, memory above 80%, queue depth above a threshold, or P99 above the SLA; scale in below 30% CPU for ten consecutive minutes with a cool-down. State the trigger, for example queue depth above 1,000 for two minutes. Prefer scale-out — faster, reversible, cheaper per unit.

| Dimension | Active-active | Active-passive |
|---|---|---|
| Latency | Nearest region | Cross-region for primary reads |
| RTO | Near zero | Minutes (DNS TTL plus health checks) |
| Writes | Conflict resolution required | Single write master |
| Cost | 2× compute always on | Smaller standby |
| Complexity | High | Low |

Use active-passive by default; active-active only where sub-second RTO is a business requirement, such as payments.

**Observability.** Metrics for trends, logs for a moment, traces for a request. RED is rate, errors, duration. USE is utilization, saturation, errors. SLI is the metric, SLO the target, SLA the contract. Error budget is 1 minus the SLO: 99.9% allows 8.77 hours per year, and a spent budget freezes features until reliability work lands. A zero-downtime migration uses expand, migrate, contract.

</details>

<details>
<summary>Abbott's 20 laws of scalability</summary>

| # | Law | Practice |
|---:|---|---|
| 1 | Don't overengineer | The simplest working solution; 1K events/day needs no Kafka. |
| 2 | Design scale in from the start | Retrofitting costs about 10×. |
| 3 | Simplify to scale | Every component is a failure domain. |
| 4 | Reduce DNS lookups | 20–200 ms per uncached lookup. |
| 5 | Reduce objects per page | Bundle, HTTP/2, lazy-load. |
| 6 | Use CDNs aggressively | Static, edge cache, edge compute. |
| 7 | Avoid sessions | JWT or Redis; no sticky state. |
| 8 | Use asynchronous communication | Queue writes with no immediate answer. |
| 9 | Implement loose coupling | Events, versioned APIs. |
| 10 | Scale out, not up | N small instances beat one large. |
| 11 | Use multiple data centers | One data center is one failure domain. |
| 12 | Implement rollback at every layer | Code, migration, configuration. |
| 13 | Segment your customers | Swim lanes for noisy tenants. |
| 14 | Use commodity hardware | Tolerate failure in software. |
| 15 | Have a scalability review process | An RFC checklist, not an opinion. |
| 16 | Monitor and alarm on everything | Alert on SLO burn rate. |
| 17 | Optimize transaction cost | 100M users: 10% fewer queries is material spend. |
| 18 | Reduce customer data in transactions | Tenant config out of the hot path. |
| 19 | Scale in at least three dimensions | One axis always hits a limit. |
| 20 | Design for failure | Define the fallback for every component. |

</details>

<details>
<summary>The eight trade-offs</summary>

| Trade-off | Position | Deciding factor |
|---|---|---|
| Sync vs async | Async when the user does not wait | Milliseconds sync; seconds async |
| Monolith vs microservices | Monolith first; split on pressure | Team above 10; independent cadence; different scaling |
| SQL vs NoSQL | By access pattern and consistency | Joins and ACID vs key-value write scale |
| Cache-aside vs read-through | Cache-aside by default | App controls population vs infrastructure |
| Active-active vs active-passive | Passive by default | Sub-second RTO, as in payments |
| Push vs pull | Poll low frequency, push real time | Chat needs WebSocket; email can poll |
| Shared database vs database per service | Database per service | Independent deploy and schema ownership |
| Strong vs eventual consistency | Strong for money, eventual for feeds | The cost of serving stale data |

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Scale Cube | Any "scale X" question | You have no load numbers | Checklist instead of search order |
| Database ladder | The database is saturated | The app tier is the bottleneck | Sharding before indexing |
| Rollout ladder | Any user-facing change | The change is a config toggle | Big-bang release |
| Error budget | Reliability needs a business case | The SLO was never measured | Budget spent silently |
| Post-mortem to ADR | An incident exposed a design weakness | The cause was one human error | Blameless theater |

## Apply It

### Scenario — the write-bound user table

> **Predict:** The user table is at 90% write capacity with 500M rows. The app tier runs at 30% CPU. Which axis, and why not X?

<details>
<summary>Reveal the model answer</summary>

Z. Cloning the app does nothing for writes because every clone hits the same primary. Shard by `user_id` with consistent hashing, 16 physical shards and 256 virtual nodes, so writes spread evenly and capacity grows without a full reshard. Name the cost: cross-shard queries become scatter-gather, and resharding needs a monitored migration.

</details>

### Spot the Mistake

> **Scenario:** A candidate shards events by `created_at`, keeps sticky sessions, and plans to add capacity with `hash(id) % N`.

<details>
<summary>Reveal the errors</summary>

1. **Shard key:** a timestamp puts every new write on the newest shard, breaking the low-correlation and immutability criteria. Use an immutable high-cardinality key.
2. **Sticky sessions:** they break X-axis scaling and turn a node failure into lost state. Externalize the session.
3. **Modulo hashing:** `% N` remaps almost every key when N changes. Consistent hashing moves only 1/N.
4. **Query alignment:** no query was named, so the design cannot be checked against the common path.

</details>

## The 45-Minute Defense

### Checkpoint — Reads or writes?

<details>
<summary>A service is read-bound at 20K reads/s. The candidate adds shards. What is wrong?</summary>

Read replicas, not shards. Replicas add read capacity without changing the data model or query paths. Sharding is right only when one node cannot hold the data or absorb the write throughput, and it costs scatter-gather and resharding. The order is optimize, cache, replica, decompose, shard.

</details>

### Interview Simulator

#### Question — "Traffic is going to 10×. Walk me through it."

<details>
<summary>Model answer</summary>

First I find the saturated resource, because the axis follows the bottleneck. If the app tier is hot, X: clone it behind a load balancer and move sessions to Redis, which buys 10× throughput in minutes. If teams are blocked on deploys or one function needs a different SLA, Y: split User, Catalog, Order, and Notification, each owning its API, store, and pipeline. If writes or storage exceed one node, Z: shard by `user_id`. Then I name the cost of each move — sessions for X, sagas and tracing for Y, scatter-gather for Z — and set the SLO and error budget that decide when the next axis pays.

</details>

**What earns the point:** mapping the bottleneck to the axis, giving the order, and naming the cost of each move.

## Failure Modes of Applying the Book

| Misapplication | What happens | Fix |
|---|---|---|
| Sharding before indexing | Partition complexity with the same slow query | Walk the ladder in order |
| Splitting services to fix a people problem | Ownership stays ambiguous and latency rises | Fix team boundaries first |
| Adding nines without a cost case | 10× the spend for minutes of availability | Price the downtime, then choose |
| Caching with no invalidation rule | Stale reads surface in the incident channel | Write the invalidation path first |
| Treating X as the whole answer | The shared database saturates next | Plan Y and Z when the primary fills |
| Alerting on raw thresholds | Pager noise hides the real SLO burn | Alert on burn rate |

## Flashcards

<details>
<summary>1. What are the three axes of the Scale Cube?</summary>

X clones the application, Y splits it by function, Z partitions the data. They multiply, so three 10× moves compound to 1,000×.

</details>

<details>
<summary>2. Why does X-axis scaling stop working?</summary>

Every clone still writes to the same database, so the primary saturates. X also does not reduce code complexity or cache-coherence work.

</details>

<details>
<summary>3. When do you choose Y over Z?</summary>

Y when the constraint is organizational or per-function: deploy cadence, SLAs, reliability targets. Z when one node cannot hold the data or absorb the writes.

</details>

<details>
<summary>4. Why is consistent hashing preferred for sharding?</summary>

Adding or removing a shard moves only 1/N of keys instead of remapping almost all of them. Virtual nodes even out the distribution.

</details>

<details>
<summary>5. What does the error budget do?</summary>

It is 1 minus the SLO — 8.77 hours per year at 99.9%. A spent budget freezes features until reliability work lands, which aligns development and operations.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ THE ART OF SCALABILITY — ONE SCREEN                                  │
├──────────────────────────────────────────────────────────────────────┤
│ 3 AXES   X clone · Y split by function · Z shard by data             │
│ ORDER    optimize → cache → replica → decompose → shard              │
│ MATH     X × Y × Z; three 10× axes = 1,000×                          │
├──────────────────────────────────────────────────────────────────────┤
│ X        stateless tier + load balancer + external sessions          │
│          cost: shared database saturates                             │
│ Y        split by verb, noun, or team boundary                       │
│          cost: sagas, latency, tracing                               │
│ Z        hash, range, geography, or segment                          │
│          cost: scatter-gather, resharding, hotspots                  │
├──────────────────────────────────────────────────────────────────────┤
│ NUMBERS  99.99% = 52 min/year · $1B/yr ≈ $114K/hour                  │
│          extra nine ≈ 10× cost · consistent hashing moves 1/N        │
├──────────────────────────────────────────────────────────────────────┤
│ PEOPLE   Conway's Law is a constraint; product teams own a slice     │
│ PROCESS  dark launch → canary 1–5% → rings → 100%                    │
│          MTTR over MTBF; every P1 produces an ADR                    │
│ OBSERVE  RED for services · USE for resources · SLO burn rate        │
│ WARNING  every component is a failure domain; write the fallback     │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You want a repeatable structure for any "scale X" question | You need storage-engine or consensus internals; read [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You are preparing org-design and capacity answers | You want a technology reference with benchmarks |
| You need language to challenge a premature sharding proposal | You already apply the cube instinctively |

## Related

| Document | Connection |
|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | The Z-axis in depth: replication, partitioning, consistency |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | Organizational design for the people half of the book |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The principal engineer's operating context |
| [HLD designs](../../HLD/designs/) | Apply the cube as the framing for every design |
| [HLD trade-offs](../../HLD/trade-offs/) | Cite Abbott's position in trade-off entries |
| [Distributed systems](../../Architecture/distributed-systems/) | The CAP trade-off every Z-axis decision carries |
| [Architecture decisions](../../Architecture/decisions/) | The post-mortem to ADR pipeline |
| [Development processes](../../Development/processes/) | Incident management and on-call |
| [CI/CD](../../Development/ci-cd/) | Feature flags, canary, blue-green |
| [Principal engineer skills](../../Leadership/principal-engineer-skills/) | Aligning the org to the target architecture |

## Confidence Check

- [ ] 1 — I recognize the three axes
- [ ] 2 — I can explain why X runs out first
- [ ] 3 — I can draw the operating model
- [ ] 4 — I can pick an axis for a real bottleneck and name its cost
- [ ] 5 — I can defend the sequencing against a premature-sharding proposal
