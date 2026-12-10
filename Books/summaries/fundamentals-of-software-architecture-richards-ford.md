# Fundamentals of Software Architecture: An Engineering Approach

> **One-line tension.** Architecture interviews do not test whether you can name microservices. They test whether you can name what the system must be good at, pick a style that fits, and defend the cost you accepted.

**Book card:** Mark Richards and Neal Ford · O'Reilly, 2020 · Software architecture · **Tier A** · **60 sec / 10 min / 45 min**
**Best for:** system design interviews, architecture reviews, style selection, ADRs, fitness functions, and principal-level trade-off defense.
**Skip if:** you have not designed a basic system yet; read [Alex Xu Vol. 1](alex-xu-system-design-vol1.md) first. For module-level craft, read [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md).
**Prerequisites:** [System design fundamentals](alex-xu-system-design-vol1.md) · [DDIA](designing-data-intensive-applications-kleppmann.md) · [Service decomposition](../../Architecture/microservices/service-decomposition.md)

### Your Progress

- [ ] 60-second version
- [ ] The operating model
- [ ] The style catalog
- [ ] The toolkit
- [ ] Application drills
- [ ] Flashcards

## Choose Your Depth

| Time | Read | You will be able to |
|---|---|---|
| 60 sec | [The 60-second version](#the-60-second-version) | State the four dimensions, the two laws, and the characteristics-first method |
| 10 min | [The 10-minute tour](#the-10-minute-tour) | Extract characteristics and select a style with its trade-off profile |
| 45 min | [The 45-minute defense](#the-45-minute-defense) | Defend a style choice, an ADR, and a risk rating under follow-ups |

## The 60-Second Version

### The Problem the Book Answers

Architecture is one of the most overloaded terms in engineering. Teams argue about patterns without agreeing on what the system must be good at, then discover the operational cost after deployment. In an interview, the same failure is drawing boxes before stating a requirement.

### The Central Claim

Architecture is four things together: structure, characteristics, decisions, and design principles. Structure alone is a diagram. Every style sits on a trade-off surface, so the work is fit rather than ranking.

### The Mechanism in Three Moves

1. **Extract characteristics before choosing a style.** Name the top 3–4 of a maximum 7, and make each one measurable.
2. **Choose by quantum and team topology.** Decompose by independently deployable, functionally cohesive units, not by layer, entity, or technology.
3. **Govern with evidence.** Fitness functions make characteristics executable; ADRs record the decision, the alternatives, and the reversal condition.

### The Strongest Counterargument

The catalog dates. The ratings are judgment, not measurement, and managed cloud services blur style boundaries. The two laws survive: everything is a trade-off, and why matters more than how. Use the tables as a starting position, not a verdict.

### One Sentence

Name the characteristics, pick the style that fits them, and pay the distributed systems tax only when it buys something.

> [!IMPORTANT]
> The decision that drives the interview: characteristics first, style second, and the distributed tax stated before any service boundary is drawn.

### The Five Numbers That Matter

| Number | Value | Why it matters |
|---|---|---|
| Dimensions of architecture | 4 | Structure, characteristics, decisions, and design principles. Missing one produces a diagram, a policy, or a preference rather than an architecture. |
| Styles rated | 8 | Three monolithic and five distributed, including SOA as historical context. Each has a known trade-off profile. |
| Characteristic cap | 7 | The never-more-than-seven rule; design explicitly for the top 3–4. A system that optimizes for everything optimizes for nothing. |
| Modularity metrics | 3 | Cohesion, coupling, and connascence. They decide whether the architecture stays maintainable or becomes a distributed monolith. |
| Laws of architecture | 2 | Everything is a trade-off; why is more important than how. Every later table is an application of the first law. |

## The Book's Operating Model

```mermaid
flowchart LR
    A[Domain and requirements] -->|yield| B[Top 3-4 characteristics]
    B -->|select| C[Style and quantum boundaries]
    C -->|recorded in| D[ADRs: decision and alternatives]
    D -->|enforced by| E[Fitness functions]
    E -->|tested by| F[Risk rating and storming]
    F -->|feeds back to| B
    C -->|produces| G[Architecture that survives change]

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef storage fill:#FFF3E0,stroke:#FB8C00,color:#E65100
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C
    classDef risk fill:#FFEBEE,stroke:#E53935,color:#B71C1C

    class A,G client
    class B,C write
    class D storage
    class E read
    class F risk
```

Legend: blue is the input and the outcome, green is a design decision, orange is the durable record, purple is verification, and red is the risk review. The feedback edge is the point: risk findings reopen the characteristic list, not only the implementation.

## The 10-Minute Tour

The book supplies the vocabulary to name 20+ architecture characteristics and compare 8 styles from a neutral position. Read the four clusters in order. Each has a decision table and a collapsed reference tour that keeps every chapter, rating, and comparison from the book.

| Chapters | Cluster | Core question |
|---|---|---|
| 1–3, 18 | Foundations and choice | What is architecture, and how do I choose a style? |
| 4–8 | Characteristics and structure | What must the system be good at, and how is it measured? |
| 9–17 | The style catalog | What does each style buy, and what does it cost? |
| 19–24 | Decisions, risk, and influence | How do I record, defend, and communicate the choice? |

### Cluster 1 — Foundations and Choice

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Four dimensions | Structure, characteristics, decisions, principles | Defining architecture for a team or a review | Treating the diagram as the architecture |
| Architecture vs design | Architecture is what is expensive to reverse | Deciding who owns a decision | Escalating every design detail |
| Breadth over depth | The knowledge triangle | Principal and architect roles | Depth in one stack masquerading as breadth |
| Trade-off analysis | Options, costs, benefits, explicit decision | Every non-trivial choice | Architecture by fashion |

<details>
<summary>Reference tour — definition, architectural thinking, and modularity (Chapters 1–3)</summary>

#### The four dimensions of software architecture

```text
Software Architecture =
  Structure         (the style: microservices, layered, event-driven, ...)
+ Characteristics   (the -ilities: scalability, reliability, security, performance, ...)
+ Decisions         (the rules and constraints governing how the system must be built)
+ Design Principles (the guidelines, softer than decisions, for preferred approaches)
```

Structure without the other three is a diagram. Decisions without structure are policy without implementation.

#### The eight expectations of an architect

| Expectation | What it means in practice |
|---|---|
| Make architecture decisions | Decisions guide rather than dictate; prefer principles over prescriptions |
| Continually analyse the architecture | Architecture is not a one-time output; measure fitness continuously |
| Keep current with trends | An architect who stops learning becomes irrelevant |
| Ensure compliance | Decisions must be enforced, not only documented |
| Diverse exposure and experience | Breadth of pattern knowledge beats depth in one area |
| Have business domain knowledge | A decision that ignores business context is wrong regardless of technical merit |
| Possess interpersonal skills | Architecture that cannot be communicated does not get built |
| Understand and navigate politics | Every significant decision creates winners and losers |

#### Architecture versus design

| Dimension | Architecture | Design |
|---|---|---|
| Scope | System-level, cross-cutting | Component or class level |
| Who decides | Architect and senior engineers | Engineers |
| Reversibility | Expensive to change | Easier to change |
| Examples | Microservices over monolith; event bus versus REST | Class hierarchy, method signature, database index |

The key insight: architecture decisions are the decisions that are hard to change later. Everything else is design. The architect's job is to make the hard decisions well, not to make all decisions.

#### Architectural thinking

The knowledge triangle:

```text
         /\
        /  \   ← stuff you know deeply (technical depth)
       /    \
      /------\  ← stuff you know exists but not deeply (technical breadth)
     /        \
    /----------\  ← stuff you don't know you don't know (unknown unknowns)
```

Senior engineers maximize depth. Architects maximize breadth: enough knowledge of many technologies to make sound trade-offs without implementation expertise in each. The architect who knows one database deeply will always recommend that database.

Trade-off analysis is the core cognitive tool: identify the options, understand what each costs in complexity, latency, operational burden, and team skill, understand what each buys in the characteristics that matter, then make the trade-off explicit and defensible. The anti-pattern is architecture by fashion — microservices because everyone else chose them, Kubernetes because it is what the senior architect knows.

Business drivers translate into characteristics:

| Business concern | Architecture implication |
|---|---|
| Time-to-market pressure | Favour simple, fast-to-build styles: monolith, service-based |
| Regulatory compliance | Favour testability, auditability, data isolation |
| Rapid scale-up requirement | Favour elasticity and horizontal scalability |
| Cost optimisation | Favour operational simplicity, managed services, consolidation |
| Mergers and acquisitions | Favour modularity, clear API boundaries, independent deployability |

#### Modularity: cohesion, coupling, connascence

**Cohesion** is the degree to which elements inside a module belong together. LCOM, Lack of Cohesion in Methods, measures how many methods share fields; high LCOM suggests a split.

Cohesion types, best to worst:

| Type | Description | Example |
|---|---|---|
| Functional | All elements contribute to one well-defined task | PaymentProcessor |
| Sequential | Output of one element is input of the next | Pipeline stages |
| Communicational | All elements operate on the same data | OrderService reading and writing Order |
| Procedural | Elements must execute in sequence but share no data | Form validation steps |
| Temporal | Elements execute at the same time but are unrelated | Application startup routines |
| Logical | Grouped by category | StringUtils |
| Coincidental | No meaningful relationship | GodClass |

The architect's target is functional or communicational cohesion at minimum. Logical and coincidental cohesion are modularity failures.

**Coupling.** Afferent coupling (Ca) counts external components that depend on this component; high Ca means changes are risky. Efferent coupling (Ce) counts components this one depends on; high Ce means changes elsewhere break it.

Instability: `I = Ce / (Ca + Ce)`.

- `I = 0`: maximally stable — many depend on it, it depends on nothing.
- `I = 1`: maximally unstable — nothing depends on it, it depends on many.

The goal: stable components have low instability, volatile components have high instability. A stable component depending on a volatile one is an architecture anti-pattern.

**Connascence**, from Meilir Page-Jones, is a richer coupling vocabulary. Two components are connascent if changing one requires changing the other.

| Connascence type | Strength | Example |
|---|---|---|
| Name (CoN) | Weakest | Renaming a method forces all callers to update |
| Type (CoT) | Weak | Changing a parameter type forces all callers to update |
| Meaning (CoM) | Medium | Shared interpretation of a magic number |
| Position (CoP) | Medium | Parameter order matters |
| Algorithm (CoA) | Strong | Both sides must use the same encoding |
| Execution order (CoO) | Strong | `init()` must run before `process()` |
| Timing (CoT) | Strong | Race conditions; timing must align |
| Values (CoV) | Stronger | Multiple values must change together |
| Identity (CoI) | Strongest | Must reference the exact same object |

The principle: convert strong connascence to weak connascence. Encapsulate shared meaning into a type (CoM to CoT); replace positional arguments with named parameters or objects (CoP to CoN).

The balance is the permanent tension:

```text
High cohesion  → modules do one thing well → more modules → more inter-module coupling
Low coupling   → modules don't know each other → shared contracts are harder to enforce
```

No universal optimum exists. The right balance depends on deployment model, team topology, and change frequency. Make the balance explicit rather than search for a universal answer.

</details>

### Cluster 2 — Characteristics and Structure

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Three criteria | Non-domain, structural, critical to success | Calling something an architecture characteristic | Promoting a UX preference into a constraint |
| Implicit versus explicit | Stated requirements plus unstated expectations | Every design | Optimizing only for what the stakeholder wrote down |
| Never more than seven | Force-rank and design for the top 3–4 | Scoping a design or interview | Listing twelve priorities and choosing none |
| Fitness functions | Executable integrity checks | A characteristic is claimed | A metric with no owner or gate |
| Architecture quantum | Independently deployable, functionally cohesive unit | Drawing service boundaries | Splitting by entity or layer |

<details>
<summary>Reference tour — characteristics, measurement, scope, and components (Chapters 4–8)</summary>

#### The three criteria for an architecture characteristic

A concern qualifies only if it:

1. Specifies a non-domain design consideration.
2. Influences some structural aspect of the design.
3. Is critical or important to the application's success.

"The UI should be easy to use" is a UX concern. "The system must respond to 99% of API requests within 200ms" is an architecture characteristic: it constrains the data layer, caching strategy, and service topology.

#### Implicit versus explicit

| Type | Definition | Example |
|---|---|---|
| Explicit | Specified by stakeholders as requirements | "The system must handle 100,000 concurrent users" |
| Implicit | Rarely specified, always expected | Availability, security, data integrity |

The failure mode is designing for stated characteristics while ignoring implicit ones. A system with great elasticity that loses data has failed implicitly.

#### The taxonomy

**Operational characteristics**

| Characteristic | Definition | Key metric |
|---|---|---|
| Availability | System is operational and accessible | Uptime percentage; 99.9% is 8.7 hours of downtime per year |
| Continuity | Disaster recovery capability | RTO and RPO |
| Performance | Response time under load | p99 latency at peak QPS |
| Recoverability | Recovery speed after failure | MTTR |
| Reliability / safety | Correct operation without harm | Error rate, data correctness |
| Robustness | Handles edge cases and unexpected input | Error-handling coverage |
| Scalability | Handles increased load | Throughput at Nx load |
| Elasticity | Rapid scale up and down | Scale-out latency, cost at idle |

**Structural characteristics**

| Characteristic | Definition |
|---|---|
| Configurability | Runtime behaviour changeable without deployment |
| Extensibility | New functionality without modifying the core |
| Installability | Ease of installing to all required environments |
| Leverageability / reuse | Reuse of components across products |
| Localization | Multi-language, multi-currency, multi-timezone support |
| Maintainability | Ease of applying changes |
| Portability | Runs across multiple platforms or clouds |
| Upgradeability | Ease of upgrading from previous versions |

**Cross-cutting characteristics**

| Characteristic | Definition |
|---|---|
| Accessibility | Usability by people with disabilities |
| Archivability | Data retention and archival |
| Authentication | Verifying user identity |
| Authorization | Permission enforcement |
| Legal | Regulatory compliance |
| Privacy | Data isolation, PII handling |
| Security | System-wide attack-surface management |
| Supportability | Diagnostics, logging, observability |
| Testability | Ease of automated testing and coverage |

#### Extraction: requirements, domain, stakeholders

**Step 1: Mine the requirements.** "The system must handle peak loads of 500,000 concurrent users" implies elasticity, scalability, and performance.

**Step 2: Interrogate the domain.**

| Domain | Implied characteristics |
|---|---|
| E-commerce and payments | Availability, security, data integrity, auditability |
| Healthcare and EMR | Privacy, security, auditability, legal compliance |
| Real-time gaming | Performance with p99 under 20ms, elasticity, scalability |
| Content delivery | Availability, performance, geographic distribution |
| Internal tooling | Maintainability, testability, extensibility |

**Step 3: Interview stakeholders.** The architect surfaces the conflicts.

| Stakeholder | Typical priority |
|---|---|
| Business owner | Time-to-market, cost, reliability |
| End users | Performance, usability, availability |
| Operations and SRE | Operability, observability, recoverability |
| Security team | Security, auditability, privacy |
| Development team | Testability, maintainability, deployability |

In an interview, spend the first 5 minutes stating the characteristics explicitly: "Before I design, I want to confirm we are optimizing for availability over consistency, elastic scalability, and sub-100ms read latency at p99. Does that match?" That sentence signals principal-level thinking.

#### The never-more-than-seven rule

Never try to support more than 7 architecture characteristics at once. Every characteristic has a cost, and a system that claims to optimize for everything optimizes for nothing. Force-rank and design explicitly for the top 3–4; the rest are baseline-satisfied, not primary drivers.

#### Fitness functions

A fitness function is any mechanism that provides an objective integrity assessment of an architecture characteristic. The term comes from genetic algorithms, where the function measures how well a candidate solves the problem.

Categories:

| Category | What it tests | Example |
|---|---|---|
| Atomic | One specific aspect | Unit test for a coupling metric |
| Holistic | A combination of characteristics | Integration test simulating full load |
| Triggered | Runs on demand | Chaos experiment on deploy |
| Continual | Runs continuously in production | SLO alert on p99 latency |
| Static | Fixed pass or fail | Architecture compliance check |
| Dynamic | Variable outcome by context | Performance budget alert |
| Automated | No human intervention | CI pipeline gate |
| Manual | Human evaluation | Security architecture review |

Examples:

| Characteristic | Fitness function |
|---|---|
| Modularity (no cycles) | ArchUnit test: no circular dependencies between packages |
| Performance | CI test: p99 latency under 100ms at 10,000 RPS simulated load |
| Security | OWASP scanner on every PR; fail the build on a high-severity finding |
| Scalability | Load-test gate: 2x peak load with under 5% latency increase |
| Maintainability | Coverage gate: no merge below 80% |
| Architecture drift | ADR compliance: no service communicates outside the defined dependency graph |

Traditional governance is a document nobody reads, reviewed annually in a slide deck. Fitness-function governance is executable constraints checked on every PR and every deploy; violations are build failures, not conversation topics. The architect defines the functions, implements them in CI/CD, and maintains them — unmaintained fitness functions are the fastest route to undetected decay.

#### The architecture quantum

An architecture quantum is an independently deployable artefact with high functional cohesion that includes every structural element required for the system to function.

A monolith is one quantum. Each microservice is its own quantum. The boundary matters because different quanta can carry different characteristics: the payment quantum needs availability, auditability, and security; the recommendation quantum needs low latency and elasticity. A monolith forces one set of characteristics on all components.

In an interview, decompose by quantum: identify the independently deployable units with different operational characteristics, and let each become a service boundary.

#### Component-based thinking

A component is the physical packaging of a module. The same logical module packages differently: a Java package or C# namespace in a monolith, a service plus its database in microservices, a layer in a layered design.

Identification approaches:

- **Top-down (entity-based):** identify core entities (Order, User, Product, Payment), define components around each entity and its operations, then treat cross-entity coupling as interface contracts.
- **Bottom-up (event storming):** map business events (OrderPlaced, PaymentProcessed, InventoryReserved), identify the commands that produce them, group related commands and events into components.
- **Actor/action decomposition:** identify actors (users, external systems, time-based triggers), map their actions, group actions by shared resources and workflows.

**The entity trap** is the most common decomposition mistake: one component per database entity. Every operation then touches every component because entities reference each other, and changes ripple. The test: can each component deploy independently without changes to others?

</details>

### Cluster 3 — The Style Catalog

| Style | Partitioning | Quantum | Best for | First cost to name |
|---|---|---|---|---|
| Layered | Technical | 1 | Small systems, internal tools | Full redeploy for any change |
| Pipeline | Technical | Variable | ETL, processing pipelines | Replay from source after failure |
| Microkernel | Domain | 1+ | Product platforms, plug-ins | Core is a single process and failure domain |
| Service-based | Domain | 4–12 | Domain-complex, moderate scale | Shared database limits elasticity |
| Event-driven | Domain | Variable | High-throughput async | Hardest style to debug |
| Space-based | Domain | Variable | Extreme elastic spikes | Expensive and complex to operate |
| Microservices | Domain | N | Large orgs, independent teams | Distributed systems tax on every call |

<details>
<summary>Reference tour — layered, pipeline, microkernel, service-based (Chapters 9–13)</summary>

#### The rating convention

Each style is rated from 1 to 5 on the characteristics it is known for. The ratings below follow the book's convention and are judgments, not measurements.

#### Layered architecture

```text
┌─────────────────────────────┐
│     Presentation Layer      │  HTTP handlers, controllers, CLI
├─────────────────────────────┤
│     Business Logic Layer    │  Domain logic, use cases, rules
├─────────────────────────────┤
│     Persistence Layer       │  Data access, ORM, repository
├─────────────────────────────┤
│       Database Layer        │  Relational, document, ...
└─────────────────────────────┘
```

Strict layering allows communication only with the layer directly below. Open layering lets a layer skip downward; it is common and architecturally messy.

| Characteristic | Rating | Notes |
|---|---|---|
| Partitioning type | Technical | Layers are technical, not domain |
| Quantum | 1 (monolithic) | Single deployment unit |
| Deployability | 2/5 | Entire application redeploys for any change |
| Elasticity | 1/5 | Cannot scale individual layers independently |
| Evolutionary | 2/5 | Hard to change without ripple effects |
| Fault tolerance | 2/5 | Single deployment unit equals single failure domain |
| Modularity | 2/5 | Technical partitioning creates cross-cutting changes |
| Overall cost | 5/5 | Simplest to build and operate |
| Performance | 3/5 | No network hops; everything in-process |
| Reliability | 3/5 | No distributed systems complexity |
| Scalability | 2/5 | Scale all or nothing |
| Simplicity | 5/5 | Every engineer understands it |
| Testability | 3/5 | Mockable layers; unit plus integration |

Use it for small teams under 5 engineers, early-stage products, internal tools, well-understood domains with a low change rate, time-to-market pressure, and a single geographic deployment at moderate load. Do not use it for high elasticity, domain complexity that does not fit technical partitioning, high deployability, or multiple teams working in parallel.

#### Pipeline (pipes and filters)

```text
Source → [Filter A] → [Filter B] → [Filter C] → Sink
              Pipe        Pipe        Pipe
```

Filters are stateless processing steps. Pipes are channels, often a queue or stream. Filter types: producer (source, no input), transformer, tester (drops records failing a predicate), consumer (terminal sink).

Use cases: ETL, Unix pipelines, event processing with Kafka Streams or Flink, compilers (lex, parse, semantic analysis, codegen), image and video processing.

| Characteristic | Rating | Notes |
|---|---|---|
| Deployability | 3/5 | Each filter deployable independently |
| Elasticity | 3/5 | Scale individual filters by throughput |
| Modularity | 4/5 | Filters independently testable and replaceable |
| Simplicity | 5/5 | Data flow is easy to reason about |
| Testability | 5/5 | Each filter is a pure function |
| Fault tolerance | 2/5 | A pipeline failure requires replay from source |

#### Microkernel (plug-in)

```text
┌──────────────────────────────────────────┐
│           Core System (microkernel)      │
│  ┌────────┐  ┌───────────┐  ┌─────────┐  │
│  │Plug-in │  │ Plug-in   │  │ Plug-in │  │
│  │   A    │  │    B      │  │    C    │  │
│  └────────┘  └───────────┘  └─────────┘  │
└──────────────────────────────────────────┘
```

The core provides routing, basic workflow, and lifecycle management; it must stay minimal and stable. Plug-ins carry domain-specific extensions and are isolated from each other.

Use cases: IDEs such as VS Code and IntelliJ, browsers with extensions, tax software with jurisdiction modules, insurance claims with per-line adjudication rules, SaaS with per-tenant feature sets.

| Characteristic | Rating | Notes |
|---|---|---|
| Deployability | 4/5 | Plug-ins deploy without restarting the core |
| Extensibility | 5/5 | The core purpose of the pattern |
| Testability | 4/5 | Plug-ins testable in isolation |
| Scalability | 2/5 | The core is typically a single process |
| Fault tolerance | 2/5 | Core failure is system failure |

#### Service-based architecture

```text
         [API Gateway / UI Layer]
         /          |           \
   [Service A]  [Service B]  [Service C]
        \             |           /
         └────────────┼───────────┘
                  [Shared DB]
```

The key distinction from microservices: services share a database, trading data-consistency complexity for operational simplicity. Typically 4–12 coarse-grained services per system, versus 50–500 in microservices. Each service represents a domain concept and contains its own presentation, business, and data-access layers.

| Characteristic | Rating | Notes |
|---|---|---|
| Deployability | 4/5 | Deploy individual services, not the whole system |
| Fault tolerance | 4/5 | Service failure is isolated |
| Modularity | 4/5 | Domain rather than technical partitioning |
| Scalability | 4/5 | Scale individual services |
| Simplicity | 4/5 | Distributed but not hyper-decomposed |
| Data consistency | 4/5 | Shared database keeps ACID transactions available |
| Overall cost | 4/5 | Lower operational overhead than microservices |
| Elasticity | 2/5 | Shared database limits per-service elasticity |

Use it for domain-partitioned systems that need independent deployability and ACID transactions, teams for whom microservices overhead is prohibitive, and monolith migrations where it is often the intermediate step.

</details>

<details>
<summary>Reference tour — event-driven, space-based, SOA, microservices (Chapters 14–17)</summary>

#### Event-driven architecture

**Broker topology:** services publish to a broker; any interested service subscribes. No central coordinator, high decoupling, hard end-to-end debugging.

**Mediator topology:** an orchestrator knows the business process and calls services, collecting responses. Easier workflow management, but services couple to the mediator.

| Dimension | Broker | Mediator |
|---|---|---|
| Coupling | Low: services do not know each other | Medium: services coupled to the mediator |
| Complexity | High: distributed workflow state | Medium: workflow visible in the orchestrator |
| Error handling | Difficult: no central error state | Easier: the orchestrator can compensate |
| Performance | High: no central bottleneck | Medium: the mediator is a potential bottleneck |
| Use case fit | Fire-and-forget, notification flows | Business workflows, sagas |

Patterns inside EDA:

- **Event streaming:** events persist in an immutable log such as Kafka; consumers replay from any offset, enabling reprocessing, multiple consumer groups, and event sourcing.
- **Event queue:** events are consumed once and deleted; simpler, not replayable. RabbitMQ and SQS.
- **CQRS:** the write path emits events; the read path maintains a materialized view optimized for queries, resolving the read-versus-write optimization conflict.
- **Event sourcing:** the event log is the system of record; state is derived by replay. Complete audit trail, high complexity.

| Characteristic | Rating | Notes |
|---|---|---|
| Deployability | 4/5 | Services deploy independently |
| Elasticity | 5/5 | Each service scales to its queue depth |
| Fault tolerance | 5/5 | Events are durable in the broker; services restart independently |
| Performance | 4/5 | Asynchronous, high throughput |
| Scalability | 5/5 | Linear with producer and consumer capacity |
| Simplicity | 1/5 | Hardest style to debug and reason about |
| Testability | 2/5 | End-to-end workflows are hard to test in isolation |
| Data consistency | 2/5 | Eventual consistency; no easy transactions |

Use it for decoupled processing pipelines, high-throughput ingest, cross-domain notifications, and systems where producers and consumers must evolve independently.

#### Space-based architecture

The problem it solves: the database is usually the scalability bottleneck. Application servers scale horizontally; relational databases do not. Space-based architecture removes the database from the synchronous request path.

```text
┌──────────────────────────────────────────┐
│           Processing Unit (PU)           │
│  ┌──────────────┐  ┌──────────────────┐  │
│  │  Application │  │   In-Memory      │  │
│  │    Code      │  │   Data Grid      │  │
│  └──────────────┘  └──────────────────┘  │
└──────────────────────────────────────────┘
         ↑ PU instances start and stop dynamically
[Messaging Grid] ← distributes requests across PUs
[Data Grid / Tuple Space] ← shared distributed memory
[Async Persistence Engine] ← writes to the database asynchronously
```

Requests hit the messaging grid, which routes to available processing units. Each unit holds the full application code and a local in-memory copy of the data it needs. No synchronous database calls in the request path.

Use cases: online bidding at auction close, concert ticket sales at sale open, massively multiplayer online gaming.

| Characteristic | Rating | Notes |
|---|---|---|
| Elasticity | 5/5 | PUs start and stop dynamically; near-linear scaling |
| Scalability | 5/5 | The database bottleneck is removed from the hot path |
| Performance | 5/5 | In-memory data grid; no IO in the request path |
| Simplicity | 1/5 | Complex to build and operate |
| Data consistency | 2/5 | In-memory grids are eventually consistent |
| Overall cost | 1/5 | Large memory footprint, complex infrastructure |
| Testability | 2/5 | Hard to replicate distributed memory in tests |

#### Orchestration-driven SOA (Chapter 16)

Included for historical context: the 2000s style with a central enterprise service bus, WS-* standards, and heavyweight orchestration.

| Problem | Description |
|---|---|
| ESB as single point of failure | All services communicate through one central bus |
| Technology coupling | SOAP and WS-* created vendor lock-in |
| Reuse over function | Optimized for reuse at the cost of autonomy; services could not evolve independently |
| Heavyweight governance | Change required committee approvals and cross-team coordination |

The chapter exists so architects recognize SOA patterns in legacy systems and understand why the industry moved to microservices.

#### Microservices

Defining characteristics:

- Fine-grained services: small, focused, independently deployable.
- Service owns its data: no shared databases.
- API-only communication: REST, gRPC, or events.
- Bounded-context alignment with domain-driven design.
- Decentralized governance: each service team chooses its stack.

```text
[API Gateway]
     |
     ├── [User Service] ──── [User DB]
     ├── [Order Service] ─── [Order DB]
     ├── [Payment Service] ── [Payment DB]
     ├── [Inventory Service] ─ [Inventory DB]
     └── [Notification Service]
              ↕
         [Event Bus (Kafka)]
```

| Characteristic | Rating | Notes |
|---|---|---|
| Deployability | 5/5 | Each service deploys independently |
| Elasticity | 5/5 | Each service scales independently |
| Fault tolerance | 5/5 | One service failure does not cascade |
| Modularity | 5/5 | Maximum domain isolation |
| Scalability | 5/5 | Scale only what needs scaling |
| Evolutionary | 5/5 | Services evolve independently |
| Simplicity | 1/5 | Distributed systems complexity is maximized |
| Data consistency | 2/5 | No cross-service transactions; eventual consistency |
| Overall cost | 1/5 | Infrastructure, networking, and observability cost is high |
| Testability | 3/5 | Unit tests are easy; integration testing is hard |
| Performance | 2/5 | Network latency and serialization on every call |

**Distributed data.** The saga pattern replaces cross-service ACID transactions:

```text
Choreography:
OrderService → OrderCreated
  → InventoryService reserves stock → StockReserved
  → PaymentService charges → PaymentComplete
  → OrderService confirms
On failure: compensating transactions published in reverse

Orchestration:
SagaOrchestrator → calls InventoryService
                 → calls PaymentService
                 → handles failures with compensation calls
```

| Cross-service operation | Solution |
|---|---|
| Atomic multi-service update | Saga, choreography or orchestration |
| Read your own writes | Event sourcing plus CQRS |
| Cross-service queries | API composition or materialised views |

Genuine drivers: team topology requires independent deployability; services have radically different operational characteristics; regulatory or security isolation such as PCI scope or HIPAA boundaries; the organization is large enough to staff per-service teams with SRE coverage.

Anti-patterns: under 50 engineers, where operational overhead exceeds the benefit; startup stage, where domain boundaries are unknown; tight cross-service data consistency; no strong DevOps or platform capability; "because Netflix does it", when Netflix has 2,000+ engineers dedicated to platform infrastructure.

</details>

### Cluster 4 — Decisions, Risk, and Influence

| Idea | Mechanism | Use when | Misuse |
|---|---|---|---|
| Style selection | Domain, characteristics, structural drivers, team topology | Every architecture choice | Starting from a favorite pattern |
| ADRs | Context, decision, consequences, alternatives | A decision is significant and cross-cutting | A decision log nobody updates |
| Risk matrix | Impact times likelihood, scored 1–9 | Prioritizing mitigation | Scoring everything high |
| C4 model | Four levels of audience-specific diagrams | Communicating to a specific audience | One diagram for every audience |
| Negotiation | Trade-off conversation, not veto | A decision constrains someone | Architecture by fiat or by consensus |

<details>
<summary>Reference tour — style selection, ADRs, risk, diagrams, teams, negotiation, career (Chapters 18–24)</summary>

#### Choosing a style (Chapter 18)

**Step 1: Identify the domain.**

| Domain type | Likely primary characteristics | Starting style |
|---|---|---|
| Simple internal tool | Cost, simplicity, maintainability | Layered |
| Data pipeline | Throughput, modularity, testability | Pipeline |
| Extensible product | Extensibility, configurability | Microkernel |
| Domain-complex system, medium scale | Deployability, modularity, data consistency | Service-based |
| High-throughput async system | Scalability, elasticity, fault tolerance | Event-driven |
| Extreme elastic scale, unpredictable | Elasticity, performance, scalability | Space-based |
| Large org, independent teams | Deployability, evolutionary, fault tolerance | Microservices |

**Step 2: Apply the dominant characteristics.** Need ACID across domain entities eliminates microservices, or accepts saga complexity. Need elastic scaling to 10x peak eliminates layered. Need under 50ms end-to-end latency makes event-driven risky because async latency is unpredictable. Need independence for more than 10 teams eliminates layered and service-based.

**Step 3: Consider structural drivers.** Monolith versus distributed depends on operational capability: distributed systems require DevOps, CI/CD, distributed tracing, and a service mesh. Domain versus technical partitioning depends on whether change is domain-driven or technical. The data model decides whether a shared database is required, which favours service-based, or can be partitioned, which enables microservices.

**Step 4: Consider organization topology.** Conway's Law: the design mirrors the communication structure of the organization. Design for the team topology you have.

| Team topology | Aligned architecture |
|---|---|
| Single full-stack team | Layered or modular monolith |
| Multiple product teams | Service-based |
| Platform plus product teams | Microservices |
| Multiple independent business units | Federated microservices with an API gateway |

Style comparison:

| Style | Partitioning | Quantum | Deployability | Elasticity | Simplicity | Cost | Best for |
|---|---|---|---|---|---|---|---|
| Layered | Technical | 1 | 2/5 | 1/5 | 5/5 | 5/5 | Small systems, internal tools |
| Pipeline | Technical | Variable | 3/5 | 3/5 | 5/5 | 4/5 | ETL, processing pipelines |
| Microkernel | Domain | 1+ | 4/5 | 2/5 | 4/5 | 4/5 | Product platforms, plug-in systems |
| Service-based | Domain | 4–12 | 4/5 | 2/5 | 4/5 | 4/5 | Domain-complex, moderate scale |
| Event-driven | Domain | Variable | 4/5 | 5/5 | 1/5 | 3/5 | High-throughput async |
| Space-based | Domain | Variable | 3/5 | 5/5 | 1/5 | 1/5 | Extreme elastic spike traffic |
| Microservices | Domain | N | 5/5 | 5/5 | 1/5 | 1/5 | Large orgs, independent teams |

#### Architecture decisions (Chapter 19)

A decision qualifies as architectural when it is significant in cost or risk, cross-cutting, and not delegable to one developer without losing system coherence.

| Anti-pattern | Description | Fix |
|---|---|---|
| Groundhog Day | The same decision is made repeatedly because no record exists | Use ADRs |
| Email-driven architecture | Decisions live in threads nobody can find | Put ADRs in the repository |
| Architecture by accident | No decisions are made; the system evolves by whoever writes code | Make decisions explicit and early |

The ADR format:

```markdown
# ADR-001: Use PostgreSQL as the primary datastore

## Status
Accepted (2024-03-15)

## Context
We need to store user profiles, order history, and payment records.
We require ACID transactions across these entities.
The team has strong SQL expertise but no NoSQL experience.
Expected initial load: 10,000 users, <1,000 writes/day.

## Decision
Use PostgreSQL 15 with read replicas for reporting workloads.

## Consequences
+ ACID transactions across all domain entities
+ Strong team expertise; low learning curve
+ Rich query capabilities for reporting
- Limited horizontal write scalability; mitigatable with sharding
- If load grows to millions of writes/day, revisit this decision

## Alternatives Considered
- DynamoDB: rejected for team skill gap and limited query flexibility
- MongoDB: rejected for lack of ACID multi-document transactions
- CockroachDB: viable; rejected for operational complexity at team size
```

Collaboration versus autonomy:

| Decision type | Who decides | Process |
|---|---|---|
| Architecture style | Architect plus senior engineers | RFC and consensus |
| Technology selection | Architect plus team leads | Evaluation and ADR |
| Integration patterns | Architect | Guideline document |
| Component structure | Team | Code review |
| Implementation details | Developer | No formal process |

The architect who decides everything is a bottleneck and demotivates the team; the architect who decides nothing creates chaos. Architects own style and technology; teams own implementation inside those constraints.

#### Analyzing architecture risk (Chapter 20)

Rate every component on impact if it fails (1 to 3) and likelihood of failure (1 to 3). The risk score is impact times likelihood.

```text
Risk score:
1–2 → low risk (green)
3–4 → medium risk (yellow)
6–9 → high risk (red)
```

Assess each characteristic the system depends on: availability, where is the single point of failure; scalability, where is the bottleneck at 10x load; security, what is the attack surface; data integrity, where can data be lost or corrupted.

**Risk storming** is collaborative: each participant scores components independently, the team discusses divergent scores because high variance means unaligned understanding, mitigations are identified for high-risk areas, and risks are documented and tracked.

For behavioral questions, the matrix produces a structured story: rate each component, identify the payment integration as high risk because a failure stops revenue, then describe the mitigation.

#### Diagramming and presenting (Chapter 21)

The C4 model has four levels:

```text
Level 1: Context   → Who uses the system? Which external systems? Audience: executives, PMs.
Level 2: Container → What are the deployable units? Audience: technical leadership.
Level 3: Component → What are the building blocks inside each container? Audience: developers.
Level 4: Code      → Class-level detail, generated from code rather than drawn.
```

Use Level 1 for executive presentations, Level 2 for system design interviews, and Level 3 for engineering design reviews.

| Anti-pattern | Why it fails |
|---|---|
| The wall of boxes | No hierarchy; the audience cannot find an entry point |
| Arrows without labels | Relationship type is ambiguous |
| Missing data-flow direction | Unclear which system initiates |
| Technology logos as primary information | Style over substance; dates poorly |
| One diagram for all audiences | The executive drowns in Level 3 detail |

| Audience | What they care about | Correct level |
|---|---|---|
| CEO or CPO | Business outcomes, risk, cost, timeline | C4 Level 1, business language |
| VP Engineering | Team topology, operational risk, investment | C4 Level 1–2, cost and team impact |
| Staff engineers | Trade-offs, technology, failure modes | C4 Level 2–3, technical depth |
| Development team | Component structure, API contracts, guidance | C4 Level 3, concrete and actionable |

#### Making teams effective (Chapter 22)

Most architects impose process: review requirements, review boards, approval gates. The better frame is outcome: what behaviour change is wanted, and what is the minimum process that produces it? The checklist test: if the team follows the checklist and still produces bad outcomes, the checklist is wrong; if the team ignores it and produces good outcomes, it is unnecessary.

Three modes of engagement:

| Mode | When to use | Risk |
|---|---|---|
| Leader, decision-maker | Crisis, ambiguity, the team needs direction | Creates dependency |
| Coach, guide and question-asker | The team has capability but needs direction | Slower in the short term |
| Participant, equal contributor | The team is strong and you have domain expertise | Authority can suppress disagreement |

Team topologies:

| Team type | Architect's role |
|---|---|
| Stream-aligned | Define API contracts; ensure characteristics are met |
| Platform | Define the internal developer platform; reduce cognitive load |
| Enabling | Upskill stream-aligned teams; temporary engagement |
| Complicated subsystem | Own deeply technical components; expose an API |

#### Negotiating and leading (Chapter 23)

Negotiation exists because decisions constrain others. Architects who cannot negotiate produce architecture by consensus, the lowest common denominator, or by fiat, which produces resentment and covert non-compliance.

With developers, the mistake is "you can't use that". The correct move is a trade-off conversation: what problem are you solving, what are the alternatives, what does it cost if this needs specialist support in 2 years when the expert leaves?

With business stakeholders, the mistake is "it can't be done in 3 weeks", which sounds like obstruction. The correct move is a choice: "We can deliver X in 3 weeks if we accept these risks or this debt. Or we can deliver a version that handles the core use case in 3 weeks and the full version in 2 months. Which trade-off do you want?" Stakeholders can decide when given the information.

Four tactics:

1. **Demonstrate, don't tell.** A prototype beats an argument.
2. **Use business language.** "This choice creates a $500k technical debt we pay over the next 18 months" lands better than "the coupling metric is too high".
3. **Find the shared goal.** Both parties want the system to succeed; negotiate from there.
4. **Know when to concede.** Architecture purity is never worth the relationship cost when the technical risk is low.

#### Career path (Chapter 24)

| Career stage | Focus |
|---|---|
| Junior engineer | Deep depth in one stack; build intuition |
| Senior engineer | Deep depth in 2–3 areas; beginning breadth |
| Staff or principal engineer | Breadth first; depth only where strategically necessary |
| Architect | Breadth is the job; depth in 1–2 signature areas |

The senior-to-architect transition requires a deliberate shift from depth investment to breadth investment. It feels wrong to engineers who built careers on depth, and it is the right move.

The 20-minute rule: spend 20 minutes per day deliberately building breadth — read a tech blog, try a tutorial in an unfamiliar language, read an open-source ADR. At 20 minutes per day for a year that is 120 hours; the engineer who does it for 5 years has a compounding advantage.

#### Master trade-off reference

| Requirement | Favoured style | Reason |
|---|---|---|
| ACID transactions across the domain | Service-based | Shared database enables cross-service ACID |
| Extreme elastic scale | Space-based or microservices | Database removed from the hot path, or per-service scaling |
| Async high throughput | Event-driven | Decoupled producers and consumers |
| Plug-in extensibility | Microkernel | Core plus plug-in isolation |
| Data pipeline | Pipeline | Stateless filter composition |
| Team independence, more than 8 teams | Microservices | Independent deployability per team |
| Time-to-market pressure | Layered or service-based | Low operational complexity |
| Regulatory data isolation | Microservices | Physical service and database boundary |

The distributed systems tax, paid on every distributed choice:

| Cost | Impact |
|---|---|
| Network latency | Milliseconds per hop, multiplied across service chains |
| Serialisation overhead | JSON or protobuf encode and decode on every call |
| Distributed tracing | Cannot debug without correlation IDs and tracing infrastructure |
| Data consistency | No ACID; choose saga or accept eventual consistency |
| Operational complexity | N services means N pipelines, N observability configs, N runbooks |
| Failure modes multiply | Partial failures, split brain, and network partitions become real |

The interview rule: before recommending microservices, enumerate the tax. If the benefits do not outweigh it for this system, recommend service-based or a modular monolith.

#### Interview application

The first 5 minutes of any system design interview:

```text
1. Clarify functional requirements: what the system does.
2. Identify architecture characteristics: availability (99.99% or 99.9%?),
   scale (100k or 100M users?), CAP position, latency (real-time under
   50ms or near-real-time under 1s?).
3. Name the top 3 characteristics explicitly.
4. Select a style from the characteristics and the decision matrix.
5. Then draw the system.
```

Candidates who skip to boxes are senior engineers. Candidates who extract characteristics first and select a style from them are principal engineers.

The trade-off answer structure for "why X over Y":

```text
Context:   Which characteristics matter most here?
Options:   What were the realistic choices?
Costs:     What does X cost in operations, consistency, latency, team complexity?
Benefits:  What does X give that Y cannot?
Decision:  X is right because [primary characteristic] outweighs [primary cost].
Revisit:   If [assumption] changes, reconsider Y.
```

This is the structure the book teaches in Chapter 18 and Chapter 19. It is what principal-level interviewers listen for.

</details>

## The Toolkit

| Framework | Use when | Do not use when | Failure mode |
|---|---|---|---|
| Characteristic extraction | Starting any design or review | The requirements are already fixed and measurable | Listing twelve priorities and designing for none |
| Never-more-than-seven | Scoping a design or an interview | The constraint is regulatory and non-negotiable | Ignoring a required compliance characteristic |
| Fitness function | A characteristic is claimed but unverified | The metric cannot be measured reliably | A gate nobody maintains, which hides decay |
| Architecture quantum | Drawing service boundaries | The deployment unit is fixed by regulation | Splitting by entity and calling it a service |
| ADR | A decision is significant and hard to reverse | The choice is a reversible implementation detail | Recording the decision without alternatives or consequences |
| Risk matrix and storming | Prioritizing mitigation across a design | The team has no shared component model | Scoring everything high, which ranks nothing |
| Style comparison matrix | Choosing among styles | A hard constraint already eliminates the field | Treating judgment ratings as measurements |

### Choose the Style

> **Question:** A payments-adjacent order system needs ACID transactions across orders, inventory, and payments. Six product teams must deploy independently. Two services need GPU inference. Which starting style is the best fit?

| Option | Choice |
|---|---|
| **A** | Layered monolith: simplest to operate and fastest to build |
| **B** | Service-based with a shared database and 4–12 domain services |
| **C** | Fine-grained microservices with a database per service and sagas |
| **D** | Space-based architecture with an in-memory data grid |

<details>
<summary>Reveal the answer</summary>

**B, with a planned split for the GPU services.** The dominant constraints are ACID across three domain entities and independent deployment for six teams. A shared database keeps transactions simple and the service count stays at 4–12, which is the book's explicit middle ground. C is defensible only if the teams can absorb saga complexity and eventual consistency; six teams and payments data make that expensive. A fails the team-independence and GPU requirements. D solves a traffic-spike problem the scenario does not state and adds large operational cost.

**What earns the point:** naming ACID and team topology as the driving characteristics, and treating microservices as a later split rather than a starting point.

</details>

## Apply It

**Answer skeleton:** name the domain → rank the top 3–4 characteristics → choose a style and quantum → state the costs and the reversal condition.

### Scenario 1 — The Regulated Marketplace

> **Predict:** A marketplace must isolate payment data for PCI scope, support 8 independent product teams, and keep checkout strongly consistent. A candidate proposes microservices everywhere. What do you recommend?

<details>
<summary>Reveal the model answer</summary>

Split only where the constraint demands it. Payment data needs a physical service and database boundary for PCI isolation; that is a genuine microservices driver. Checkout needs ACID across order, inventory, and payment, which argues for a service-based core with a shared database, or a small number of services with sagas if the teams can carry the complexity.

Eight teams justify independent deployability for the product surfaces, not 50 entity services. Name the distributed tax for each boundary: network latency, eventual consistency, tracing, and N runbooks. Set the quantum per deployable unit and give each its own characteristics.

Reversal condition: if checkout write volume outgrows a shared database, revisit with partitioning before adding more services.

**What earns the point:** using the constraint to place the boundary and refusing a uniform architecture.

</details>

### Scenario 2 — The Datastore ADR

> **Predict:** A team chooses PostgreSQL for a new service. The staff engineer asks for the decision record. What must the ADR contain to be useful in 18 months?

<details>
<summary>Reveal the model answer</summary>

Status and date, context, the decision, consequences with both signs, and the alternatives with the reason each was rejected. The context must carry the assumptions that make the decision valid: ACID across entities, team SQL expertise, expected load of 10,000 users and under 1,000 writes per day, and reporting reads.

The consequences must name the weak point: limited horizontal write scalability, mitigatable with sharding, and the load threshold that forces a revisit. Alternatives should include the realistic contenders and the specific disqualifier — skill gap, missing multi-document transactions, operational complexity at team size.

**What earns the point:** writing the reversal condition and the rejected alternatives, not only the choice.

</details>

### Scenario 3 — The Risk Storm

> **Predict:** A design review has 12 components and no shared view of risk. How do you run the session so it produces decisions rather than opinions?

<details>
<summary>Reveal the model answer</summary>

Have each participant score every component independently on impact (1–3) and likelihood (1–3) before discussion. Compute impact times likelihood and show the spread. Divergent scores are the finding: they mean the team does not share the same failure model.

Focus the discussion on the 6–9 band and on components with high variance. For each, ask the characteristic question: where is the single point of failure, where is the 10x bottleneck, what is the attack surface, where can data be lost? Assign a mitigation, an owner, and a fitness function that would detect recurrence.

**What earns the point:** using variance as evidence and converting the top risks into tracked mitigations.

</details>

## The 45-Minute Defense

### Checkpoint 1 — The Definition

<details>
<summary>What are the four dimensions of architecture, and what happens when one is missing?</summary>

Structure, characteristics, decisions, and design principles. Structure alone is a diagram with no constraints. Characteristics alone are goals with no mechanism. Decisions alone are policy with no implementation. Principles alone are preferences with no enforcement. Architecture is the combination, and the practical test is reversibility: architectural decisions are the ones that are expensive to change later.

</details>

### Checkpoint 2 — Characteristics

<details>
<summary>Why the never-more-than-seven rule, and why design for only three or four?</summary>

Every characteristic has a cost, and characteristics conflict: elasticity fights simplicity, security fights time-to-market, consistency fights availability. A list of twelve priorities gives the team no basis for a trade-off, so each decision becomes a local argument. Force-ranking the top three or four makes the conflicts explicit and lets the rest be baseline-satisfied. The rule is a decision-forcing device, not a limit on ambition.

</details>

### Checkpoint 3 — Modularity

<details>
<summary>What does an instability score of 0 or 1 mean, and what is the anti-pattern?</summary>

`I = Ce / (Ca + Ce)`. A score of 0 means many components depend on this one and it depends on none: maximally stable, so changes to it are risky and it should be hard to break. A score of 1 means nothing depends on it and it depends on many: maximally unstable, so it should absorb change. The anti-pattern is a stable component depending on a volatile one, which transmits every change in the volatile component to everything that depends on the stable one.

</details>

### Checkpoint 4 — Styles and Tax

<details>
<summary>When is service-based the right answer over microservices, and when is it not?</summary>

Service-based fits when the domain is partitioned, independent deployment matters, and ACID transactions are required across entities. The shared database keeps consistency cheap and the service count stays at 4–12, so operational overhead is manageable. It stops fitting when the shared database becomes the scalability bottleneck, when regulatory isolation requires separate data stores, or when the organization is large enough that per-service teams and independent release cadences outweigh the coordination savings.

</details>

### Interview Simulator

#### Question 1 — How do you choose an architecture style?

<details>
<summary>Model answer</summary>

I start with the domain and the requirements, then extract the architecture characteristics that actually constrain the design. I rank them and keep the top three or four, because a list of twelve priorities decides nothing. Then I check the structural drivers: monolith or distributed given the team's operational capability, domain or technical partitioning given the change pattern, and whether the data model allows partitioning. Finally I check team topology, because Conway's Law means the design will mirror it anyway. Only then do I name a style and its costs.

</details>

**What earns the point:** characteristics first, then constraints, then a style with its tax stated.

#### Question 2 — Monolith or microservices for a 40-engineer company?

<details>
<summary>Model answer</summary>

At 40 engineers I would default to a modular monolith or service-based architecture. The book's own anti-pattern list puts microservices below 50 engineers, because the operational overhead exceeds the benefit: N pipelines, N observability configs, distributed tracing, and sagas. Microservices become justified when independent deployability is a real coordination bottleneck, when services need radically different operational profiles, or when regulation requires physical isolation. I would identify the one or two boundaries that meet that bar and split only those.

</details>

**What earns the point:** naming the threshold and the specific conditions that override it.

#### Question 3 — How do you know the architecture is still working?

<details>
<summary>Model answer</summary>

Every claimed characteristic needs a fitness function. Modularity gets an ArchUnit cycle test; performance gets a CI gate at p99 under 100ms at 10,000 RPS; security gets an OWASP scan that fails the build on high severity; scalability gets a load test at 2x peak with under 5% latency increase; drift gets an ADR compliance check. The key is that these run automatically and are maintained. A characteristic with no executable check is a hope, and an unmaintained check is worse than none because it hides decay.

</details>

**What earns the point:** concrete checks tied to characteristics, plus the maintenance caveat.

#### Question 4 — Tell me about an architecture decision you reversed.

<details>
<summary>Model answer</summary>

Use the ADR structure. Context: we chose a shared database with service-based architecture to keep ACID across orders and inventory at 10,000 users. Decision: five domain services on one database. Consequences: simple transactions, but the database became the write bottleneck at peak. Trigger: write latency breached the p99 budget during a sale event, which was the documented revisit condition. Reversal: we partitioned the inventory writes and kept the shared database for the rest, rather than splitting every service. The lesson is that the reversal condition in the ADR is what made the decision reversible in time.

</details>

**What earns the point:** a documented trigger, a measured symptom, and a minimal reversal rather than a rewrite.

#### Question 5 — How do you communicate architecture to executives and to engineers?

<details>
<summary>Model answer</summary>

Same system, different C4 level. Executives get Level 1: who uses it, which external systems, what business outcome and risk. VPs get Level 1–2 with cost, team topology, and operational risk. Staff engineers get Level 2–3 with trade-offs, failure modes, and technology choices. The team gets Level 3 with component structure and API contracts. The failure I avoid is one diagram for all audiences; it either drowns the executive or bores the engineer.

</details>

**What earns the point:** audience-specific abstraction levels rather than more or less detail on the same picture.

### Decision Fork

> **Choose:** Six teams, ACID requirements, and a shared database that is approaching its write limit. Do you split into microservices now, or keep service-based and partition the database?

<details>
<summary>Reveal the recommendation</summary>

Keep service-based and address the measured bottleneck first. The shared database is the constraint, not the service boundaries; partitioning or read replicas may restore headroom at a fraction of the cost. A microservices split adds sagas, eventual consistency, tracing, and N operational surfaces, and it does not by itself fix a write-hot key.

Split when the teams' release cadence is the actual bottleneck, when a service needs regulatory isolation, or when a component needs a radically different operational profile such as GPU inference. The reversal condition is a measured coordination cost that partitioning cannot fix.

</details>

### Spot the Mistake

> **Scenario:** A candidate opens with "I'll use microservices because they scale", draws 40 entity services, lists availability, scalability, security, testability, and cost as equal priorities, and says the design is complete because each service has a database.

<details>
<summary>Reveal the errors</summary>

1. **Style before characteristics.** No requirement justifies the style; "they scale" is a slogan, not a characteristic.
2. **Entity trap.** Forty services mapped to database tables mean every operation touches several services and changes ripple.
3. **No priority ranking.** Five equal priorities give no basis for a trade-off and violate the never-more-than-seven discipline.
4. **No distributed tax.** Sagas, eventual consistency, tracing, and N runbooks are unstated costs.
5. **No fitness functions or ADRs.** Nothing verifies the claims or records why the boundaries exist.

</details>

### Interviewer Interrupt

> **Interviewer:** "Your matrix gives microservices 5/5 for scalability and 1/5 for simplicity. Which one wins?"

<details>
<summary>Model answer</summary>

Neither wins in general; the system's top characteristics decide. If elastic scale and independent deployability are the constraints that pay for the product, the simplicity cost is the price of admission and I state it explicitly. If time-to-market and a small team dominate, the same rating makes microservices the wrong choice. The matrix is a comparison device, not a scoreboard, and the ratings are the authors' judgment rather than measurements.

</details>

### Teach-Back

> **Explain the architecture quantum without using the word "service".**

<details>
<summary>Model answer</summary>

A quantum is the smallest unit that can be deployed on its own and still does one coherent job, with everything it needs to run. A monolith is one quantum because the whole application ships together. A decomposed system has several, and each can carry its own operational promises: the payment unit needs auditability and availability, the recommendation unit needs low latency. That is why the boundary matters: a single deployment unit forces one set of promises on every part, while separate units let each part be measured against its own.

</details>

### One-Minute Recall

<details>
<summary>Four dimensions, eight styles, seven characteristics, three metrics, two laws</summary>

Four dimensions: structure, characteristics, decisions, design principles. Eight styles: layered, pipeline, microkernel, service-based, event-driven, space-based, SOA (historical), microservices. Seven: the maximum number of characteristics to support, with 3–4 designed explicitly. Three metrics: cohesion, coupling with `I = Ce/(Ca+Ce)`, connascence with nine types. Two laws: everything is a trade-off; why is more important than how.

</details>

## Failure Modes

| Misapplication | What happens | Fix |
|---|---|---|
| Choosing a style before characteristics | The design optimizes for a pattern, not for the system | Extract and rank characteristics first |
| Treating the star ratings as measurements | A judgment table becomes false precision in a review | State the rating source and test the characteristic with a fitness function |
| One component per entity | Every operation touches several components and changes ripple | Decompose by quantum and cohesion, not by table |
| Claiming every characteristic as a priority | No trade-off can be made and nothing is optimized | Force-rank the top 3–4 |
| Adopting microservices under 50 engineers | Operational overhead exceeds the benefit | Modular monolith or service-based first |
| Skipping the distributed tax | Latency, consistency, and debugging costs appear after launch | Enumerate the tax before the boundary |
| Writing ADRs without alternatives | The record justifies a decision instead of explaining it | Include options, costs, and the reversal condition |
| Fitness functions with no owner | The gate rots and architecture drift goes undetected | Assign an owner and review the checks quarterly |

## Flashcards

<details>
<summary>1. What are the four dimensions of software architecture?</summary>

Structure, architecture characteristics, decisions, and design principles. Structure alone is a diagram; all four together are architecture.

</details>

<details>
<summary>2. What are the two laws of software architecture?</summary>

Everything is a trade-off, and why is more important than how. An architect who can articulate trade-offs is more valuable than one who knows every pattern.

</details>

<details>
<summary>3. What makes a decision architectural?</summary>

It is significant in cost or risk, cross-cutting across components or teams, and not delegable to one developer without losing system coherence.

</details>

<details>
<summary>4. What are the three criteria for an architecture characteristic?</summary>

It specifies a non-domain design consideration, it influences a structural aspect of the design, and it is critical to the application's success.

</details>

<details>
<summary>5. What is the never-more-than-seven rule?</summary>

Support at most seven architecture characteristics at once, and design explicitly for the top three or four. Every characteristic has a cost; a system optimizing for everything optimizes for nothing.

</details>

<details>
<summary>6. What is an architecture quantum?</summary>

An independently deployable artefact with high functional cohesion that includes every structural element required for the system to function. Different quanta can carry different characteristics.

</details>

<details>
<summary>7. What is the instability formula, and what does it mean?</summary>

`I = Ce / (Ca + Ce)`. Zero means maximally stable: many depend on it, it depends on nothing. One means maximally unstable: nothing depends on it, it depends on many. Stable components should not depend on volatile ones.

</details>

<details>
<summary>8. What is connascence?</summary>

A coupling vocabulary from Meilir Page-Jones: two components are connascent if changing one requires changing the other. The nine types run from name and type, the weakest, to identity, the strongest.

</details>

<details>
<summary>9. What is a fitness function?</summary>

Any mechanism that gives an objective integrity assessment of an architecture characteristic, such as an ArchUnit cycle test, a p99 load gate, or an SLO alert. It makes a characteristic executable.

</details>

<details>
<summary>10. What is the entity trap?</summary>

Decomposing into one component per database entity. Because entities reference each other, every operation touches many components and changes ripple across the system.

</details>

<details>
<summary>11. Service-based versus microservices in one line?</summary>

Service-based uses 4–12 coarse-grained services with a shared database, keeping ACID cheap. Microservices use fine-grained services with a database each, buying independent scale and deployment at the cost of sagas and eventual consistency.

</details>

<details>
<summary>12. What are the two event-driven topologies?</summary>

Broker: services publish and subscribe through a broker, low coupling, hard end-to-end debugging. Mediator: an orchestrator owns the workflow, easier error handling, services coupled to the mediator.

</details>

<details>
<summary>13. What does the risk matrix score, and what are the bands?</summary>

Impact (1–3) multiplied by likelihood (1–3). Scores of 1–2 are low, 3–4 medium, and 6–9 high. Risk storming uses divergent scores as evidence of unaligned understanding.

</details>

<details>
<summary>14. What are the four C4 levels?</summary>

Context for executives, Container for technical leadership, Component for developers, and Code generated from source rather than drawn. Use Level 2 for system design interviews.

</details>

<details>
<summary>15. What is the 20-minute rule?</summary>

Spend 20 minutes per day deliberately building technical breadth. That is 120 hours a year, and five years of it produces a compounding advantage over depth alone.

</details>

## One-Screen Cheat Card

```text
┌──────────────────────────────────────────────────────────────────────┐
│ FUNDAMENTALS OF SOFTWARE ARCHITECTURE — ONE SCREEN                   │
├──────────────────────────────────────────────────────────────────────┤
│ LAWS        Everything is a trade-off. Why beats how.                │
│ DEFINITION  Structure + Characteristics + Decisions + Principles     │
│             Architectural = expensive to reverse.                    │
├──────────────────────────────────────────────────────────────────────┤
│ CHARACTERS  3 criteria: non-domain, structural, critical.            │
│             Explicit vs implicit. Cap at 7; design for top 3–4.      │
│             Fitness functions make them executable.                  │
├──────────────────────────────────────────────────────────────────────┤
│ MODULARITY  Cohesion: functional best, coincidental worst.           │
│             Coupling: Ca, Ce, I = Ce/(Ca+Ce); stable must not        │
│             depend on volatile.                                      │
│             Connascence: 9 types, name weakest to identity strongest.│
│             Quantum = deployable + functionally cohesive.            │
├──────────────────────────────────────────────────────────────────────┤
│ STYLES      Layered 2/5 deploy, 5/5 cost · Pipeline 5/5 test         │
│             Microkernel 5/5 extensibility · Service-based 4/5 ACID   │
│             Event-driven 5/5 scale, 1/5 simplicity                   │
│             Space-based 5/5 elasticity, 1/5 cost                     │
│             Microservices 5/5 deploy, 1/5 simplicity and cost        │
├──────────────────────────────────────────────────────────────────────┤
│ DECISIONS   ADR: status · context · decision · consequences ·        │
│             alternatives · revisit trigger.                          │
│             Risk = impact (1–3) x likelihood (1–3); 6–9 is high.     │
│             C4: context, container, component, code.                 │
├──────────────────────────────────────────────────────────────────────┤
│ TAX         Latency · serialization · tracing · consistency ·        │
│             N pipelines and runbooks · multiplied failure modes.     │
│             State the tax before drawing the boundary.               │
└──────────────────────────────────────────────────────────────────────┘
```

## Read or Skip?

| Read if | Skip if |
|---|---|
| You are preparing for a principal-level system design interview and need style trade-offs | You need module-level design craft; read [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) |
| You must choose between monolith, service-based, event-driven, and microservices with a defensible rationale | You need distributed data mechanics such as replication, quorums, and consensus; read [DDIA](designing-data-intensive-applications-kleppmann.md) |
| You need ADRs, fitness functions, and risk storming as governance tools | You need a code-level patterns catalog; use the [design patterns](../../LLD/design-patterns/README.md) section |

## Related

| Document | Connection |
|---|---|
| [A Philosophy of Software Design](a-philosophy-of-software-design-ousterhout.md) | The module-level craft underneath every architecture decision |
| [Designing Data-Intensive Applications](designing-data-intensive-applications-kleppmann.md) | The distributed data mechanics behind saga, consistency, and partition trade-offs |
| [Implementing Domain-Driven Design](implementing-domain-driven-design-vernon.md) | Bounded contexts as the domain counterpart to the architecture quantum |
| [Software Architect Elevator](software-architect-elevator-hohpe.md) | Communicating architecture across business and engineering audiences |
| [Enterprise Integration Patterns](enterprise-integration-patterns-hohpe-woolf.md) | Messaging patterns for event-driven and pipeline styles |
| [The Art of Scalability](art-of-scalability-abbott-fisher.md) | The AKF scale cube and organizational scaling behind style choice |
| [Service decomposition](../../Architecture/microservices/service-decomposition.md) | Applying quantum and bounded-context boundaries in practice |
| [ADR collection](../../Architecture/decisions/README.md) | Worked decision records in this repository's format |

## Confidence Check

- [ ] 1 — I recognize the four dimensions and two laws
- [ ] 2 — I can explain characteristics, quantum, and modularity metrics
- [ ] 3 — I can draw the characteristics-first selection model
- [ ] 4 — I can choose a style and state its tax
- [ ] 5 — I can defend an ADR and a risk rating under follow-ups
