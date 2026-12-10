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
| 60 sec | [The 60-second version](#the-60-second-version) | Name the three axes and the order to apply them |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Map a bottleneck to an axis and its cost |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend the sequencing under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Growth arrives before the architecture is ready. Most teams treat scalability as a performance ticket — add a cache, add a replica — then meet the next wall two weeks later. The book's claim is that scaling is a small set of structural decisions with a defensible order.

### The Central Claim

Three axes cover every scaling move: clone the application (X), split it by function (Y), or partition its data (Z). The axes multiply, so three independent 10× moves compound to 1,000×. The binding constraint is usually the organization, not the code.

### The Mechanism in Three Moves

1. **Name the bottleneck.** Compute, deployment coupling, or data volume. Each maps to one axis.
2. **Take the cheapest axis first.** X, then Y, then Z. Each step converts a hardware cost into a permanent operational one.
3. **Reshape the org at the same time.** Conway's Law makes the architecture mirror the communication structure whether you plan it or not.

### The Strongest Counterargument

The book is a management text with a technology section, and its 20 laws are heuristics, not measurements. Two systems at identical QPS can need different axes. The cube tells you where to look; it does not supply the threshold. Measure before the third axis.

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
| Keys moved when a shard joins | 1/N | Consistent hashing moves a fraction; modulo hashing moves nearly all of them. |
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

Legend: blue is the input, green is the cheap moves, red is the axis decision, orange is the structural move, purple is governance. Notice the two exits from the decision node — Y and Z are alternatives chosen by what remains saturated, not a sequence.

## The 10-Minute Tour

### Cluster 1 — The Scale Cube

| Axis | Move | Apply when | First failure |
|---|---|---|---|
| X | Clone the app behind a load balancer; externalize sessions | The tier is stateless or read-heavy | The shared database saturates |
| Y | Split by verb, noun, or team boundary | Deploy cadence, SLAs, or reliability targets diverge | Distributed transactions and tracing |
| Z | Partition by hash, range, geography, or segment | Data or write throughput exceeds one node | Cross-shard scatter-gather |

<details>
<summary>Reference detail — the three axes, their limits, and the combinations</summary>

**X-axis, horizontal duplication.** Clone the application N times behind a load balancer. Requires session externalization (Redis, DynamoDB) and no sticky sessions; the balancer distributes round-robin or by least-connections. It does not reduce database load, code complexity, or cache-coherence work — a distributed cache is still required. Start every "scale to 10×" answer here: a stateless tier buys 10× application throughput within minutes.

**Y-axis, functional decomposition.** Split by verb (read service vs write service, CQRS), by noun or domain (user, order, inventory), or by team boundary. Apply when the monolith is a deployment bottleneck, when functions have different scaling or reliability needs, or when the team has outgrown one codebase.

| Benefit | Cost |
|---|---|
| Independent deployment | Distributed transactions (saga) |
| Independent scaling | Network latency between services |
| Fault isolation | Discovery and coordination overhead |
| Team autonomy | Harder data consistency |
| Smaller blast radius | Distributed tracing required |

**Z-axis, data partitioning.** Split data into non-overlapping partitions so each instance owns a subset of customers, products, or requests.

| Strategy | Property |
|---|---|
| Hash: `shard_id = hash(customer_id) % N` | Even spread when key cardinality is high |
| Range: A–M, N–Z | Fast range queries; hotspot-prone |
| Geography: EU shard, US shard | Latency and data-residency benefits |
| Segment: free tier vs paid tier | Isolation for premium customers |

Apply when the dataset exceeds one node, when tenant isolation is required, when residency rules apply (GDPR), or when the database is the bottleneck after X. Costs: cross-shard scatter-gather, complex resharding, and active hotspot monitoring. Consistent hashing is preferred: adding or removing a shard moves only 1/N of keys, and virtual nodes even out the distribution. A 500M-user table can run on 16 physical shards with 256 virtual nodes.

| Combination | When to use | Example |
|---|---|---|
| X | Early scale, one team, stateless app | Startup at 1M users |
| XY | Many teams, different SLAs | Product at 10M users |
| XZ | Heavy write throughput on one function | Metrics ingestion |
| YZ | Domain services with sharded stores | E-commerce at 100M users |
| XYZ | Full enterprise scale | FAANG-level system |

</details>

### Cluster 2 — People and Process Scale First

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Conway's Law | The architecture mirrors the communication structure | Choosing Y-axis boundaries | Proposing microservices to a single five-person team |
| Org shape | Product teams own a vertical slice; platform ships tooling as a product | Every reorg | A platform team that acts as gatekeeper |
| Rollout ladder | Dark launch, canary at 1–5%, rings to 100% | Any user-facing change | A big-bang release |
| Incident loop | MTTR over MTBF; each P1 produces an ADR | After every incident | Blameless post-mortems with no decision record |

<details>
<summary>Reference detail — org structures, culture, rollouts, incidents</summary>

**The trinity of scale:** every scaling problem touches people, process, or technology. A solution that ignores organizational dysfunction fails.

**Conway's Law:** organizations that design systems are constrained to produce designs that copy their own communication structures. The inverse is usable: restructure into autonomous product teams first if you want microservices. If the org is one monolithic team, a monolith is the correct system.

| Structure | Strength | Scaling risk |
|---|---|---|
| Functional, centralized platform | Consistency, shared standards | Every team waits on the platform |
| Feature teams with embedded specialists | Fast delivery | Fragmentation, inconsistent standards |
| Matrix | Flexibility | Ambiguous ownership, slow decisions |
| Product teams with embedded platform engineers | Autonomy plus consistency | Requires strong internal API contracts |

The principal engineer writes the vision teams can execute independently, writes RFCs that cut coordination, spots organizational coupling that mirrors technical coupling, defines internal API contracts, and owns the scalability review.

**Culture of availability:** blameless post-mortems; on-call for a service you did not write forces documentation; chaos engineering at low blast radius; SRE ownership so the people who ship also operate.

| Technique | Mechanism | Use when |
|---|---|---|
| Dark launch | Run the new path, discard the result | Validate behavior before exposure |
| Canary | Route 1–5% of traffic to the new version | Catch errors with limited impact |
| Feature flag | Toggle per user or cohort at runtime | A/B tests, gradual rollout, kill switch |
| Blue-green | Two environments, switch at the load balancer | Zero-downtime deploy with instant rollback |
| Rings | Employees, then 1%, 10%, 100% | Staged validation |

**Incidents:** P0 is business-critical (all-hands), P1 is significant user impact (on-call plus lead), P2 is degraded experience (on-call), P3 is minor. Invest in detection and auto-remediation rather than failure elimination. Every incident that exposes an architectural weakness produces an ADR.

**Agile at scale:** sprint cadence cannot hold a multi-quarter platform rewrite, so plan at the program or quarterly level; architecture decisions need budgeted spike time, not story points; technical debt belongs on the roadmap as first-class work.

</details>

### Cluster 3 — Technology in Escalation Order

| Lever | Mechanism | Use when | Misuse |
|---|---|---|---|
| Cache ladder | CDN, gateway, in-process LRU, Redis at 1–10 ms | Read:write exceeds 10:1 | Caching without an invalidation rule |
| Database ladder | Index, replica, pool, bigger box, cache, CQRS, Y, Z, NoSQL | The database is the bottleneck | Jumping to sharding first |
| Async | Queue every write the user does not wait for | Fan-out, slow downstreams | At-least-once without idempotency |
| Cloud | Stateless nodes, autoscale on CPU above 70% or queue depth | Demand is elastic | Stateful nodes behind a load balancer |
| Observability | Metrics, logs, traces; RED and USE | Before the first incident | Dashboards without SLOs |

<details>
<summary>Reference detail — caching, database scaling, async, cloud, SLO math</summary>

**Caching:** cache at every layer where the read:write ratio exceeds 10:1. The ladder is CDN (Cache-Control, ETags, TTL), API gateway or reverse proxy (Nginx, Varnish), in-process cache (LRU, bounded), distributed cache (Redis, Memcached, 1–10 ms), then the database as the read of last resort.

| Strategy | Mechanism | Best for |
|---|---|---|
| TTL | Expire after N seconds | Tolerable staleness |
| Write-through | Write cache and database together | Strong consistency |
| Write-back | Write cache, flush asynchronously | High writes, loss tolerable |
| Cache-aside | Read the database on a miss, populate | Most systems |
| Read-through | Cache fetches transparently on a miss | Simpler application code |

A stampede is N simultaneous misses on one hot key. Fix it with probabilistic early expiration (recompute slightly before TTL, probability proportional to recompute time), a mutex so one request fetches, or a background refresh.

**Database ladder, in order:** query optimization and indexes; one to five read replicas (about 80% of read load); connection pooling (PgBouncer, ProxySQL); vertical scaling, temporary and costly; caching layer; CQRS; functional decomposition; sharding; and only then RDBMS to NoSQL.

| Criterion | SQL | NoSQL |
|---|---|---|
| Relationships | Complex joins | Simple documents or key-value |
| Schema | Stable | Flexible |
| Consistency | ACID | Eventual acceptable |
| Queries | Ad hoc, analytical | Predictable, narrow |
| Scale mode | Replicas plus sharding | Native horizontal writes |
| Transactions | Multi-table | Single-document atomicity |

Sharding-key selection is the most consequential decision. High cardinality spreads load; low correlation with hotspots keeps every write off the newest shard; immutability avoids moving records; query alignment keeps the common query on one shard.

**Async:** synchronous calls chain latency, cascade failures, and couple availability. Use async for write paths the user does not wait on, for fan-out, and where partial failure must not roll back the transaction.

| Guarantee | Systems | Rule |
|---|---|---|
| At-most-once | SNS, UDP | May lose; never duplicates |
| At-least-once | SQS, Kafka, RabbitMQ | Consumer must be idempotent |
| Exactly-once | Kafka transactions | Producer and consumer coordination |

Backpressure: autoscale consumers on queue depth, rate-limit producers, dead-letter messages past the retry count. Circuit breaker: above a threshold such as 50% errors over 10 s, open for a cool-down near 30 s, then probe with one request.

**Cloud:** statelessness is the prerequisite for elasticity. Scale out at CPU above 70%, memory above 80%, queue depth above a threshold, or P99 above the SLA; scale in below 30% CPU for ten consecutive minutes with a cool-down. Prefer scale-out: it is faster, reversible, and cheaper per unit.

| Dimension | Active-active | Active-passive |
|---|---|---|
| Latency | Nearest region | Cross-region for primary reads |
| RTO | Near zero | Minutes (DNS TTL plus health checks) |
| Writes | Conflict resolution required | Single write master |
| Cost | 2× compute always on | Smaller standby |
| Complexity | High | Low |

Use active-passive by default. Use active-active only where a sub-second RTO is a business requirement, such as payment authorization or real-time bidding.

**Observability:** metrics for trends, logs for a moment, traces for a request. RED covers rate, errors, duration. USE covers utilization, saturation, errors. An SLI is the metric, an SLO is the target, an SLA is the contract. The error budget is 1 minus the SLO: 99.9% allows 8.77 hours per year, and a spent budget freezes features until reliability work lands.

</details>

### Reference tour — laws, trade-offs, chapters

<details>
<summary>Abbott's 20 laws of scalability</summary>

| # | Law | Practice |
|---:|---|---|
| 1 | Don't overengineer | The simplest solution that works scales best; 1K events/day does not need Kafka. |
| 2 | Design scale in from the start | Retrofitting costs about 10×. |
| 3 | Simplify to scale | Every component is a failure domain and an operations burden. |
| 4 | Reduce DNS lookups | 20–200 ms per uncached lookup; pool connections, cache DNS. |
| 5 | Reduce objects per page | Bundle assets, use HTTP/2, lazy-load below the fold. |
| 6 | Use CDNs aggressively | Static assets, edge caching, edge compute. |
| 7 | Avoid sessions | JWT or Redis; any server handles any request. |
| 8 | Use asynchronous communication | Queue every write that needs no immediate answer. |
| 9 | Implement loose coupling | Events, versioned APIs, async messaging. |
| 10 | Scale out, not up | N small instances beat one large one. |
| 11 | Use multiple data centers | One data center is one failure domain; active-passive at minimum. |
| 12 | Implement rollback at every layer | Code, database migration, configuration. |
| 13 | Segment your customers | Swim lanes so one noisy tenant cannot sink the rest. |
| 14 | Use commodity hardware | Tolerate failure in software instead of buying reliability. |
| 15 | Have a scalability review process | An RFC checklist, not an ad hoc opinion. |
| 16 | Monitor and alarm on everything | Alert on SLO burn rate, not raw thresholds. |
| 17 | Optimize transaction cost | At 100M users, 10% fewer queries is material infrastructure spend. |
| 18 | Reduce customer-specific data in transactions | Keep tenant configuration out of the hot path. |
| 19 | Scale in at least three dimensions | A one-axis system always hits a limit. |
| 20 | Design for failure | Define the fallback for every component. |

</details>

<details>
<summary>The eight trade-offs and their deciding factors</summary>

| Trade-off | Position | Deciding factor |
|---|---|---|
| Sync vs async | Async for writes the user does not watch | Milliseconds need sync; seconds allow async |
| Monolith vs microservices | Start monolithic; decompose on pressure | Team above 10, independent cadence, different scaling profiles |
| SQL vs NoSQL | Choose by access pattern and consistency | Joins and ACID point to SQL; key-value write scale points to NoSQL |
| Cache-aside vs read-through | Cache-aside by default | The application controls population: cache-aside. Infrastructure does: read-through |
| Active-active vs active-passive | Passive by default | Sub-second RTO, as in payments, forces active-active |
| Push vs pull | Poll for low frequency, push for real time | Chat needs WebSocket; email can poll |
| Shared database vs database per service | Database per service for autonomy | Services must evolve and deploy independently |
| Strong vs eventual consistency | Strong for money, eventual for feeds | The cost of serving stale data |

</details>

<details>
<summary>Chapter reference — eleven chapters</summary>

| Chapter | Idea | Takeaway |
|---|---|---|
| 1 Scalability concepts | Growth without proportional cost | Define current, 12-month, and 10× targets first |
| 2 Roles and structures | Org structure is often the real constraint | Map the org chart before the codebase |
| 3 Processes | Deployment frequency predicts engineering health | Phased rollout makes risk linear in percentage |
| 4 Scale Cube | The three axes | See Cluster 1 |
| 5 Fault tolerance | MTTR matters more than MTBF | Every component needs a degraded mode |
| 6 Caching | Layer the cache | See Cluster 3 |
| 7 Database scaling | Escalate in order | See Cluster 3 |
| 8 Async messaging | Queues decouple time, space, and failure | Idempotency keys from day one |
| 9 Lifecycle | The pipeline is a scaling asset | Expand, migrate, contract |
| 10 Cloud | Provision to demand, not peak | Write the scaling trigger explicitly |
| 11 Observability | Measure before you manage | See Cluster 3 |

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Scale Cube | Any "scale X" question | You have no load numbers | Treated as a checklist instead of a search order |
| Database ladder | The database is saturated | The app tier is the bottleneck | Sharding before indexing |
| Rollout ladder | Any user-facing change | The change is a config toggle | Big-bang release |
| Error budget | Reliability investment needs a business case | The SLO has never been measured | Budget spent silently |
| Post-mortem to ADR | An incident exposed a design weakness | The cause was one human error | Blameless theater |
| Capacity plan | Before a launch or a peak event | Demand is flat | Peak provisioned for average |

## Apply It

### Scenario — the write-bound user table

> **Predict:** The user table is at 90% write capacity with 500M rows. The app tier runs at 30% CPU. Which axis, and why not X?

<details>
<summary>Reveal the model answer</summary>

Z. Cloning the app does nothing for write throughput because every clone writes to the same primary, and splitting by function helps only if a distinct write path exists to isolate. Shard by `user_id` with consistent hashing, 16 physical shards and 256 virtual nodes, so writes spread evenly and capacity can be added without a full reshard. State the cost: cross-shard queries become scatter-gather, and resharding needs a monitored migration.

</details>

### Spot the Mistake

> **Scenario:** A candidate shards an events table by `created_at`, keeps sticky sessions so users stay on one node, and plans to add capacity with `hash(id) % N`.

<details>
<summary>Reveal the errors</summary>

1. **Shard key:** a timestamp puts every new write on the newest shard, violating both the low-correlation and immutability criteria. Use a high-cardinality, immutable key such as `user_id` or `event_id`.
2. **Sticky sessions:** they break X-axis scaling and turn a node failure into lost state. Externalize the session.
3. **Modulo hashing:** `% N` remaps almost every key when N changes. Consistent hashing with virtual nodes moves only 1/N.
4. **Query alignment:** no query was named, so the design cannot be checked against the most frequent access path.

</details>

## The 45-Minute Defense

### Checkpoint — Reads or writes?

<details>
<summary>A service is read-bound at 20K reads/s. The candidate adds shards. What is wrong?</summary>

Read replicas, not shards. Replicas add read capacity without changing the data model or the query paths. Sharding is right only when one node cannot hold the data or absorb the write throughput, and it costs cross-shard queries and resharding work. The order is optimize, cache, replica, decompose, shard.

</details>

### Interview Simulator

#### Question — "Traffic is going to 10×. Walk me through it."

<details>
<summary>Model answer</summary>

First I find the saturated resource, because the axis follows the bottleneck. If the app tier is hot, X: clone it behind a load balancer and move sessions to Redis, which buys 10× throughput in minutes. If teams are blocked on deploys or one function needs a different SLA, Y: split User, Catalog, Order, and Notification, each owning its API, store, and pipeline. If writes or storage exceed one node, Z: shard by `user_id` with consistent hashing. Then I name what each axis costs — sessions and cache coherence for X, sagas and tracing for Y, scatter-gather and resharding for Z — and set the SLO and error budget that decide when the next axis is worth it.

</details>

**What earns the point:** mapping the bottleneck to the axis, giving the order, and naming the cost of each move.

## Failure Modes of Applying the Book

| Misapplication | What happens | Fix |
|---|---|---|
| Sharding before indexing | Partition complexity with the same slow query | Walk the database ladder in order |
| Splitting services to fix a people problem | Ownership stays ambiguous and latency rises | Fix team boundaries first; Conway cuts both ways |
| Adding nines without a cost case | 10× the spend for minutes of availability | Price the downtime, then choose the SLA |
| Caching with no invalidation rule | Stale reads surface in the incident channel | Write the invalidation path with the cache |
| Treating X as the whole answer | The shared database saturates next | Plan Y and Z when the primary saturates |
| Alerting on raw thresholds | Pager noise hides the real SLO burn | Alert on burn rate and use error budgets |

## Flashcards

<details>
<summary>1. What are the three axes of the Scale Cube?</summary>

X clones the application horizontally, Y splits it by function, and Z partitions the data. They multiply, so three 10× moves compound to 1,000×.

</details>

<details>
<summary>2. Why does X-axis scaling stop working?</summary>

Every clone still writes to the same database, so the primary saturates. X also does not reduce code complexity or cache-coherence work.

</details>

<details>
<summary>3. When do you choose Y over Z?</summary>

Y when the constraint is organizational or per-function — deploy cadence, SLAs, reliability targets. Z when one node cannot hold the data or absorb the write throughput.

</details>

<details>
<summary>4. Why is consistent hashing preferred for sharding?</summary>

Adding or removing a shard moves only 1/N of keys instead of remapping almost all of them. Virtual nodes even out the distribution.

</details>

<details>
<summary>5. What does the error budget do?</summary>

It is 1 minus the SLO — 8.77 hours per year at 99.9%. A spent budget freezes new features until reliability work lands, which aligns development and operations.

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
| You are preparing org-design and capacity-planning answers | You want a pure technology reference with benchmarks |
| You need the vocabulary to challenge a premature sharding proposal | You already run the Scale Cube instinctively and need new material |

## Related

| Document | Connection |
|---|---|
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | The Z-axis in depth: replication, partitioning, consistency |
| [The Staff Engineer's Path](the-staff-engineers-path-reilly.md) | Organizational design for the people half of the book |
| [Staff Engineer (Larson)](staff-engineer-larson.md) | The principal engineer's operating context |
| [HLD designs](../../HLD/designs/) | Apply the cube as the framing for every design |
| [HLD trade-offs](../../HLD/trade-offs/) | Cite Abbott's position in trade-off entries |
| [Distributed systems](../../Architecture/distributed-systems/) | CAP trade-offs that every Z-axis decision carries |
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
