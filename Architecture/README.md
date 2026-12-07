# Architecture

> **Architecture is the set of decisions that are expensive to reverse. Everything else is implementation.**
>
> This folder is about making those decisions, defending them with numbers, and reviewing them before production teaches you the lesson.

**What lives here:** decision records, proposals, distributed-systems mechanisms, service boundaries, data design, and the method that ties them together.<br>
**What does not:** framework tutorials, cloud product catalogs, or pattern definitions without a failure mode.<br>
**Reading time:** 60 seconds to find the right document, 45 minutes to work through a track.

---

## Start Here

| If you are | Read | You will get |
|---|---|---|
| **Reviewing a design** | [Architecture review playbook](architecture-review-playbook.md) | A 90-minute procedure and 12 questions |
| **Splitting a monolith** | [Service decomposition](microservices/service-decomposition.md) | A boundary procedure and a migration sequence |
| **Designing a workflow** | [Saga: orchestration vs choreography](microservices/saga-orchestration-vs-choreography.md) | The failure trace and the decision rule |
| **Designing a schema** | [Schema and index design](db-design/schema-and-index-design.md) | Access-pattern-first design with a cost model |
| **Writing a decision** | [ADR index](decisions/README.md) | Five worked records and a reading order |
| **Proposing a change** | [RFC index](rfcs/README.md) | The template and a worked proposal |
| **Debugging correctness** | [Distributed systems](distributed-systems/README.md) | Consistency, consensus, and five failure scenarios |
| **Finding a boundary** | [DDD](ddd/README.md) | Strategic and tactical design, plus a full case study |

### 🧭 The Architecture Track

- [ ] [Review playbook](architecture-review-playbook.md) — how to evaluate any design
- [ ] [Consistency models](distributed-systems/consistency-models.md) — name the guarantee per operation
- [ ] [Failure scenarios](distributed-systems/failure-scenarios.md) — five end-to-end failures
- [ ] [Service decomposition](microservices/service-decomposition.md) — where the lines go
- [ ] [Saga orchestration vs choreography](microservices/saga-orchestration-vs-choreography.md) — the consistency consequence
- [ ] [Schema and index design](db-design/schema-and-index-design.md) — the physical cost of a model
- [ ] [DDD case study](ddd/09-case-study-amazon-ecommerce.md) — the whole toolkit applied
- [ ] [Write an ADR](decisions/README.md) — record one decision you own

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

| Folder | What it owns | Flagship documents |
|---|---|---|
| **[decisions/](decisions/README.md)** | The audit trail of judgment | [Observability stack](decisions/adr-observability-stack-selection.md) · [Deployment platform](decisions/adr-vm-vs-ec2-asg-vs-eks-deployment-platform.md) · [Kafka parallel consumer](decisions/adr-kafka-parallel-consumer-lmax-rocksdb.md) |
| **[rfcs/](rfcs/README.md)** | Proposals that need cross-team alignment | [Template](rfcs/rfc-template.md) · [Observability standardization](rfcs/rfc-001-observability-standardization.md) |
| **[distributed-systems/](distributed-systems/README.md)** | Correctness under failure | [Consistency models](distributed-systems/consistency-models.md) · [Raft](distributed-systems/raft-consensus.md) · [Failure scenarios](distributed-systems/failure-scenarios.md) |
| **[microservices/](microservices/README.md)** | Boundaries and workflows | [Service decomposition](microservices/service-decomposition.md) · [Sagas](microservices/saga-orchestration-vs-choreography.md) · [Sidecar pattern](microservices/sidecar-pattern-envoy-otel-consul.md) |
| **[db-design/](db-design/README.md)** | Physical data decisions | [Schema and index design](db-design/schema-and-index-design.md) · [Optimistic locking](db-design/optimistic-locking.md) · [Row-level locking](db-design/row-level-locking.md) |
| **[ddd/](ddd/README.md)** | Modeling and boundaries | [Strategic design](ddd/02-strategic-design.md) · [Context maps](ddd/03-context-map-patterns.md) · [Amazon case study](ddd/09-case-study-amazon-ecommerce.md) |

---

## The Five Decisions That Matter Most

Across every system in this folder, the same five decisions determine whether the architecture holds.

| Decision | The question | Where it is covered |
|---|---|---|
| **Boundary** | Where does the meaning change, and who owns the data? | [Decomposition](microservices/service-decomposition.md), [DDD](ddd/02-strategic-design.md) |
| **Consistency** | What must be atomic, and what may lag? | [Consistency models](distributed-systems/consistency-models.md), [Sagas](microservices/saga-orchestration-vs-choreography.md) |
| **Data shape** | What is the key, the index, and the one-way door? | [Schema design](db-design/schema-and-index-design.md) |
| **Failure** | What breaks first, and what does the user see? | [Failure scenarios](distributed-systems/failure-scenarios.md) |
| **Change** | Can it deploy and roll back independently? | [Review playbook](architecture-review-playbook.md), [ADRs](decisions/README.md) |

**If you remember nothing else:** the boundary and the data shape are the two decisions that are hardest to reverse. Spend the review budget there.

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

*Calibrated to: Principal Engineer architecture work — a boundary you can defend, a consistency model per operation, a cost you can state, and a reversal condition someone else can act on.*
