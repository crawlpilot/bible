# Architecture

> **Architecture is the set of decisions that are expensive to reverse. Everything else is implementation.**
>
> This folder is about making those decisions, defending them with numbers, and reviewing them before production teaches you the lesson.

**What lives here:** decision records, proposals, distributed-systems mechanisms, service boundaries, data design, and the method that ties them together.<br>
**What does not:** framework tutorials, cloud product catalogs, or pattern definitions without a failure mode.<br>
**Reading time:** 60 seconds to find the right document, 45 minutes to work through a track.

---

## Choose Your Depth

| If you have | Read | You will be able to |
|---|---|---|
| **⚡ 60 seconds** | [The five decisions](#the-five-decisions-that-matter-most) | Name the five choices that decide whether a design holds |
| **⏱️ 10 minutes** | [Start Here](#start-here) plus one deep dive | Find the document that answers your question |
| **🧠 45 minutes** | [The Architecture Track](#the-architecture-track) | Work through the whole method in order |

### 🧭 Your Progress

- [ ] The review playbook
- [ ] Consistency, per operation
- [ ] Quorum mechanics and failure detection
- [ ] Service boundaries
- [ ] Data shape and isolation
- [ ] Verify the claim
- [ ] Record the decision
- [ ] Work the case study

---

## Start Here

| If you are | Read | You will get |
|---|---|---|
| **Reviewing a design** | [Architecture review playbook](architecture-review-playbook.md) | A 90-minute procedure and 12 questions |
| **Splitting a monolith** | [Service decomposition](microservices/service-decomposition.md) | A boundary procedure and a migration sequence |
| **Merging services back** | [Service consolidation](microservices/service-consolidation.md) | A scorecard and a reversible merge |
| **Designing a workflow** | [Saga: orchestration vs choreography](microservices/saga-orchestration-vs-choreography.md) | The failure trace and the decision rule |
| **Designing an API boundary** | [Contract testing](microservices/contract-testing.md) | Consumer expectations, the broker, and the deploy gate |
| **Designing the edge** | [API gateway and discovery](microservices/api-gateway-and-discovery.md) | North-south vs east-west, and the blast radius |
| **Designing a schema** | [Schema and index design](db-design/schema-and-index-design.md) | Access-pattern-first design with a cost model |
| **Getting concurrency right** | [Isolation levels and write skew](db-design/isolation-levels-and-write-skew.md) | The anomaly, the level, and the retry budget |
| **Sizing connections** | [Connection pooling](db-design/connection-pooling-and-transactions.md) | Little's Law, the pooler, and the exhaustion incident |
| **Storing history** | [Event-sourced schemas](db-design/event-sourced-schemas.md) | The log as truth, projections, and erasure |
| **Changing a live table** | [The migration runbook](db-design/migration-runbook.md) | Six phases and a failed-backfill recovery |
| **Writing a decision** | [ADR index](decisions/README.md) | Six worked records and a reading order |
| **Reviewing a decision** | [ADR review and socialisation](decisions/adr-review-and-socialisation.md) | The 45-minute review and adoption without a mandate |
| **Proposing a change** | [RFC index](rfcs/README.md) | The template and a worked proposal |
| **Debugging correctness** | [Distributed systems](distributed-systems/README.md) | Consistency, consensus, and five failure scenarios |
| **Choosing a guarantee** | [CAP and PACELC](distributed-systems/cap-and-pacelc.md) | One decision table, per operation |
| **Understanding quorums** | [Quorum mechanics](distributed-systems/quorum-mechanics.md) | The overlap, the repair path, and the sloppy-quorum trap |
| **Proving the claim** | [Linearizability testing](distributed-systems/linearizability-testing.md) | Histories, fault injection, and model checking |
| **Finding a boundary** | [DDD](ddd/README.md) | Strategic and tactical design, plus a full case study |

### The Architecture Track

- [ ] [Review playbook](architecture-review-playbook.md) — how to evaluate any design
- [ ] [CAP and PACELC](distributed-systems/cap-and-pacelc.md) — the guarantee per operation
- [ ] [Consistency models](distributed-systems/consistency-models.md) — name the guarantee per call
- [ ] [Quorum mechanics](distributed-systems/quorum-mechanics.md) — what replication actually promises
- [ ] [Failure scenarios](distributed-systems/failure-scenarios.md) — five end-to-end failures
- [ ] [Linearizability testing](distributed-systems/linearizability-testing.md) — how you know
- [ ] [Service decomposition](microservices/service-decomposition.md) — where the lines go
- [ ] [Contract testing](microservices/contract-testing.md) — how the line stays compatible
- [ ] [Saga orchestration vs choreography](microservices/saga-orchestration-vs-choreography.md) — the consistency consequence
- [ ] [Isolation levels and write skew](db-design/isolation-levels-and-write-skew.md) — the invariant inside one database
- [ ] [Schema and index design](db-design/schema-and-index-design.md) — the physical cost of a model
- [ ] [The migration runbook](db-design/migration-runbook.md) — changing it without downtime
- [ ] [DDD case study](ddd/09-case-study-amazon-ecommerce.md) — the whole toolkit applied
- [ ] [Write an ADR](decisions/adr-review-and-socialisation.md) — record one decision you own

---

## The Method in One Screen

```mermaid
flowchart LR
    F[Frame<br/>scale, constraints] --> S[Scenarios<br/>with measures]
    S --> R[Rank<br/>probability x impact]
    R --> D[Decide<br/>owner and reversal]
    D --> X[Enforce<br/>fitness functions]
    X -.->|drift| F

    classDef client fill:#E3F2FD,stroke:#1E88E5,color:#0D47A1
    classDef write fill:#E8F5E9,stroke:#43A047,color:#1B5E20
    classDef read fill:#F3E5F5,stroke:#8E24AA,color:#4A148C

    class F client
    class S,D write
    class R,X read
```

**Four questions every document here should answer:**

1. **What breaks first**, and what does the user see?
2. **What is the consistency model** per operation, and what happens during a partition?
3. **What does it cost** in latency, money, and operational headcount?
4. **What would reverse the decision**, and who owns it?

A document that cannot answer these is a description, not a design.

---

## Map of the Folder

| Folder | What it owns | Documents | Flagship documents |
|---|---|---:|---|
| **[decisions/](decisions/README.md)** | The audit trail of judgment | 8 | [Observability stack](decisions/adr-observability-stack-selection.md) · [AI platform](decisions/adr-006-ai-platform-gateway-vector-store-eval.md) · [Supersession](decisions/adr-supersession-example.md) |
| **[rfcs/](rfcs/README.md)** | Proposals that need cross-team alignment | 2 | [Template](rfcs/rfc-template.md) · [Observability standardization](rfcs/rfc-001-observability-standardization.md) |
| **[distributed-systems/](distributed-systems/README.md)** | Correctness under failure | 19 | [CAP and PACELC](distributed-systems/cap-and-pacelc.md) · [Quorum mechanics](distributed-systems/quorum-mechanics.md) · [Linearizability testing](distributed-systems/linearizability-testing.md) |
| **[microservices/](microservices/README.md)** | Boundaries and workflows | 6 | [Service decomposition](microservices/service-decomposition.md) · [Contract testing](microservices/contract-testing.md) · [Service consolidation](microservices/service-consolidation.md) |
| **[db-design/](db-design/README.md)** | Physical data decisions | 8 | [Isolation levels](db-design/isolation-levels-and-write-skew.md) · [Migration runbook](db-design/migration-runbook.md) · [Schema design](db-design/schema-and-index-design.md) |
| **[ddd/](ddd/README.md)** | Modeling and boundaries | 9 | [Strategic design](ddd/02-strategic-design.md) · [Context maps](ddd/03-context-map-patterns.md) · [Amazon case study](ddd/09-case-study-amazon-ecommerce.md) |

---

## The Five Decisions That Matter Most

Across every system in this folder, the same five decisions determine whether the architecture holds.

| Decision | The question | Where it is covered |
|---|---|---|
| **Boundary** | Where does the meaning change, and who owns the data? | [Decomposition](microservices/service-decomposition.md), [Consolidation](microservices/service-consolidation.md), [DDD](ddd/02-strategic-design.md) |
| **Consistency** | What must be atomic, and what may lag? | [CAP and PACELC](distributed-systems/cap-and-pacelc.md), [Isolation levels](db-design/isolation-levels-and-write-skew.md), [Sagas](microservices/saga-orchestration-vs-choreography.md) |
| **Data shape** | What is the key, the index, and the one-way door? | [Schema design](db-design/schema-and-index-design.md), [Event sourcing](db-design/event-sourced-schemas.md) |
| **Failure** | What breaks first, and what does the user see? | [Failure scenarios](distributed-systems/failure-scenarios.md), [Quorum mechanics](distributed-systems/quorum-mechanics.md) |
| **Change** | Can it deploy and roll back independently? | [Contract testing](microservices/contract-testing.md), [Migration runbook](db-design/migration-runbook.md), [ADRs](decisions/README.md) |

**If you remember nothing else:** the boundary and the data shape are the two decisions that are hardest to reverse. Spend the review budget there.

---

## The Gap List

This folder used to carry four separate gap lists. They are consolidated here, with the status after the latest pass.

| Gap | Status | Where it now lives |
|---|---|---|
| **Contract testing with a worked breaking change** | Closed | [Contract testing](microservices/contract-testing.md) |
| **Isolation levels and write skew with a worked anomaly** | Closed | [Isolation levels](db-design/isolation-levels-and-write-skew.md) |
| **Multi-region service topology and data residency** | Closed | [Multi-region distribution](distributed-systems/multi-region-distribution.md#service-topology-and-data-residency) |
| **CAP and PACELC in one decision table** | Closed | [CAP and PACELC](distributed-systems/cap-and-pacelc.md) |
| **Quorum reads, read repair, hinted handoff** | Closed | [Quorum mechanics](distributed-systems/quorum-mechanics.md) |
| **Formal verification and linearizability testing** | Closed | [Linearizability testing](distributed-systems/linearizability-testing.md) |
| **Connection pooling and transaction lifetime** | Closed | [Connection pooling](db-design/connection-pooling-and-transactions.md) |
| **Event-sourced and append-only schemas** | Closed | [Event-sourced schemas](db-design/event-sourced-schemas.md) |
| **Migration runbook with failed-backfill recovery** | Closed | [Migration runbook](db-design/migration-runbook.md) |
| **API gateway and discovery as a standalone decision** | Closed | [API gateway and discovery](microservices/api-gateway-and-discovery.md) |
| **A worked service consolidation** | Closed | [Service consolidation](microservices/service-consolidation.md) |
| **AI platform ADRs (gateway, vector store, eval)** | Closed | [ADR-006](decisions/adr-006-ai-platform-gateway-vector-store-eval.md) |
| **A superseded-example ADR** | Closed | [Supersession example](decisions/adr-supersession-example.md) |
| **ADR review and socialisation guide** | Closed | [ADR review](decisions/adr-review-and-socialisation.md) |

### What Is Still Open

| Gap | Why it matters | Next step |
|---|---|---|
| **Multi-region cost model** | Residency and latency trades need a dollar figure, not only an RTO | Add a three-region cost comparison to the multi-region doc |
| **Schema-registry operations** | Events use compatibility modes, but no document covers running the registry | Add a registry runbook next to the event-sourcing doc |
| **Consensus beyond Raft** | Raft is covered in depth; Zab and Vertical Paxos are references only | A comparison of production consensus systems with failure traces |
| **Architecture fitness functions** | The method says "enforce", but the enforcement tooling is thin | A worked set of dependency, contract, and SLO gates |
| **Cost as an architectural attribute** | Several docs mention cost; none treats it as a first-class review dimension | A cost-review checklist with unit-economics examples |

---

## Applied Architectures

Two documents apply the whole toolkit to a real system rather than a pattern.

| Document | What it applies |
|---|---|
| [browser-use-architecture.md](browser-use-architecture.md) | Architecture of a browser automation agent: control loop, DOM abstraction, action space, isolation, and failure handling |
| [ddd/09-case-study-amazon-ecommerce.md](ddd/09-case-study-amazon-ecommerce.md) | Seven meanings of "product", a context map, aggregates, and a five-context checkout saga |

---

## Recording a Decision

Every ADR answers four questions: what forces were at play, what was decided, what became easier and harder, and what was rejected. The full template, review process, and status conventions live in [CONTRIBUTING.md](../CONTRIBUTING.md); the decision index and reading order are in [decisions/README.md](decisions/README.md).

A good ADR names the **reversal condition**. "We chose Postgres because the write volume is 200/s and the team already operates it; if writes exceed 5K/s or the working set outgrows a single primary, we revisit." That sentence is worth more than the decision itself, because it tells the next engineer when the reasoning expires.

| ADR | Decision | Status |
|---|---|---|
| [ADR-001](decisions/adr-observability-stack-selection.md) | Observability: OpenTelemetry + Grafana + Honeycomb | Accepted |
| [ADR-002](decisions/adr-kafka-parallel-consumer-lmax-rocksdb.md) | Kafka parallel consumer with LMAX Disruptor + RocksDB | Accepted |
| [ADR-003](decisions/adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) | Deployment platform: VM vs EC2 ASG vs EKS | Accepted |
| [ADR-004](decisions/adr-cicd-dora-deployment-planning.md) | CI/CD planning aligned to DORA metrics | Accepted |
| [ADR-005](decisions/adr-vela-internal-registry-secrets-manager-migration.md) | Vela pipeline + internal registry + Secrets Manager | Accepted |
| [ADR-006](decisions/adr-006-ai-platform-gateway-vector-store-eval.md) | Shared AI platform: gateway, `pgvector`, eval harness | Proposed |
| [ADR-007 / ADR-008](decisions/adr-supersession-example.md) | Redis consolidation, then split by failure domain | Supersession example |

**How a decision gets made:** the one-page proposal, the five-day comment window, the 45-minute review with the decider present, and the follow-up metric. The procedure is in [ADR review and socialisation](decisions/adr-review-and-socialisation.md).

---

## Diagram Convention

Diagrams are inline Mermaid, next to the text they explain, so they are reviewable in the same pull request as the argument. The visual grammar — the semantic color palette, the five-to-seven-node rule, and the labeling standard — is defined once in [AGENTS.md](../AGENTS.md#5-visual-grammar). Do not maintain a separate diagram folder; a diagram that is not next to its explanation is stale the day it is exported.

---

## Related

- [HLD designs](../HLD/designs/README.md) — full system designs that apply these decisions
- [LLD patterns](../LLD/design-patterns/README.md) — the implementation-level counterparts
- [Cloud architecture](../CloudArchitecture/README.md) — provider-specific realization
- [Security](../Security/README.md) — threat models and identity
- [Development](../Development/README.md) — delivery, observability, and incidents
- [LEARNING_SYSTEM.md](../LEARNING_SYSTEM.md) — how these documents are structured for three speeds

---

### Confidence Check

- [ ] 1 — I can name the five decisions that matter
- [ ] 2 — I can place a document in the right folder
- [ ] 3 — I can follow the architecture track in order
- [ ] 4 — I can defend a boundary and a consistency choice
- [ ] 5 — I can record a decision with a reversal condition

---

*Calibrated to: Principal Engineer architecture work — a boundary you can defend, a consistency model per operation, a cost you can state, and a reversal condition someone else can act on.*
