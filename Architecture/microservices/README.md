# Microservices

> **A microservice is an operational commitment, not a modeling achievement.**
>
> This folder covers the decisions that determine whether a split pays for itself: where the boundary goes, how a workflow survives partial failure, how the interface stays compatible, and when to merge back.

**Reading time:** 60 seconds for the boundary test, 45 minutes for the full path.

---

## Choose Your Depth

| If you have | Read | You will get |
|---|---|---|
| **⚡ 60 seconds** | [The boundary test](#the-boundary-test) | The one question that decides a split |
| **⏱️ 10 minutes** | [Service decomposition](service-decomposition.md) + [Contract testing](contract-testing.md) | Where the line goes and how it stays compatible |
| **🧠 45 minutes** | [The reading order](#reading-order) | Boundary, workflow, edge, compatibility, and consolidation |

### 🧭 Your Progress

- [ ] The boundary test
- [ ] Data ownership per table
- [ ] The workflow failure trace
- [ ] The interface contract
- [ ] The edge and discovery
- [ ] The consolidation scorecard

---

## The Boundary Test

> **Name the change that one service can ship without the other. If you cannot name it and date it, the boundary is not paying rent.**

Three things justify a network boundary:

| Justification | Evidence it is real |
|---|---|
| **Independent change** | Deploy histories show different cadences |
| **Independent scaling** | Load profiles differ by 5× or more |
| **Independent ownership** | Different teams, different on-call, stable contract |

If none is true, a module boundary is the better end state. The network hop is cost, not architecture.

---

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [service-decomposition.md](service-decomposition.md) | Five decomposition axes, coupling metrics, the boundary procedure, a worked 8-module split, data ownership, the distributed-monolith detector, and a six-step migration | Most splits fail on the data, not the code |
| [service-consolidation.md](service-consolidation.md) | The coupling scorecard, the merge sequence, the facade, the blast-radius trade, and a worked 14-to-13 merge | The missing half: when to merge back |
| [saga-orchestration-vs-choreography.md](saga-orchestration-vs-choreography.md) | The same five-step workflow in both styles, a payment-timeout trace, the unknown state, stuck-saga recovery, and the hybrid rule | Both styles pass the happy path; they diverge when step three fails |
| [contract-testing.md](contract-testing.md) | Consumer-driven contracts, the broker, provider states, the deploy gate, expand-contract, and a worked breaking change | Both suites can be green while the integration breaks |
| [api-gateway-and-discovery.md](api-gateway-and-discovery.md) | North-south vs east-west, the policy chain, gateway vs mesh, discovery models, staleness, and the shared-fate problem | The edge is where every policy meets every request |
| [sidecar-pattern-envoy-otel-consul.md](sidecar-pattern-envoy-otel-consul.md) | Envoy, OpenTelemetry, and Consul sidecars; lifecycle, failure modes, trade-offs | mTLS, retries, tracing, and discovery without app changes |

---

## Reading Order

1. [Service decomposition](service-decomposition.md) — decide the boundary and the data owner.
2. [Contract testing](contract-testing.md) — decide how the boundary stays compatible.
3. [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) — decide how the workflow crosses it.
4. [API gateway and discovery](api-gateway-and-discovery.md) — decide how traffic reaches it.
5. [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) — decide how the traffic is secured and observed.
6. [Service consolidation](service-consolidation.md) — decide when the boundary should go away.

That is also the order of the decisions: boundary, compatibility, consistency, edge, infrastructure — and the exit. Starting with the mesh is how teams end up with nine services and one shared database.

---

## The Three Questions

| Question | Short answer | Detail |
|---|---|---|
| How many services? | One to three per team, grouped by data ownership and invariant | [Decomposition](service-decomposition.md#14-why-one-service-per-bounded-context-is-wrong) |
| How do they talk? | Synchronous only where correctness needs an answer; events elsewhere | [Sagas](saga-orchestration-vs-choreography.md#36-the-hybrid-which-is-the-real-answer) |
| How is traffic secured? | mTLS via sidecar, identity from the platform, retries at the edge of the mesh | [Sidecar](sidecar-pattern-envoy-otel-consul.md) |

### The Fourth Question, Added in This Pass

| Question | Short answer | Detail |
|---|---|---|
| Should two of them be one? | If they co-deploy, share a table, share an owner, and share an invariant | [Consolidation](service-consolidation.md) |

---

## The Two Numbers to Remember

```text
Five chained services at 99.95% each:
  0.9995^5 = 99.75%  →  21.9 hours/year, not 4.4

Five services with a 0.1% per-call error rate:
  1 - 0.999^5 = 0.499%  →  five times the failure rate
```

Availability and error rate multiply down a synchronous chain while latency adds. Every hop you remove is worth more than a tuning pass.

```text
12 synchronous calls, each p99 = 40 ms:
  1 - 0.99^12 = 11.4%  →  the workflow's p88 is a service p99
```

---

## How to Use This Section

- Before splitting anything, build the dependency matrix and find the cycles. A cycle prevents independent deploys, which is the only reason to split.
- Name the data owner for every table. If two services write one table, the split is not finished.
- For every workflow, be able to answer: how do you find a stuck one, and what does recovery do?
- For every interface, record the consumer's expectation, not just the provider's spec.
- State the cost of the split — latency, availability, headcount — before stating the benefit.
- Treat a modular monolith as a legitimate end state. A modeling boundary does not require a network boundary.
- Review the consolidation scorecard once a year. Boundaries decay in both directions.

---

## Gap Status

| Gap | Status | Where it now lives |
|---|---|---|
| API gateway and service discovery as a standalone decision | Closed | [API gateway and discovery](api-gateway-and-discovery.md) |
| Consumer-driven contract testing with a worked breaking change | Closed | [Contract testing](contract-testing.md) |
| Multi-region service topology and data residency | Closed | [Multi-region distribution](../distributed-systems/multi-region-distribution.md#service-topology-and-data-residency) |
| A worked consolidation: merging co-deploying services | Closed | [Service consolidation](service-consolidation.md) |

### What Is Still Open

| Gap | Why it matters | Next step |
|---|---|---|
| Service mesh operations | The sidecar doc explains the pattern; the control-plane upgrade path is thin | Add a mesh upgrade and failure runbook |
| Backend-for-frontend design | The gateway doc mentions BFFs; no worked aggregation | Add a BFF-vs-generic-API comparison |
| Async API contracts | Message pacts are mentioned; no full event-contract workflow | Add a schema-registry plus message-pact walkthrough |
| Team-topology measurement | The DDD doc covers Conway; there is no metric | Add a coupling and ownership scorecard |

---

## Related

- [Architecture review playbook](../architecture-review-playbook.md) — how to review the resulting design
- [DDD with microservices and teams](../ddd/07-ddd-microservices-and-teams.md) — team topology and context mapping
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — 2PC, sagas, outbox
- [Quorum mechanics](../distributed-systems/quorum-mechanics.md) — what the data layer promises
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — duplicate charge, retry storm, poison message
- [Service mesh pattern](../../CloudArchitecture/patterns/service-mesh.md) — platform-level view
- [Zero trust](../../Security/modern-patterns/01-zero-trust-spiffe-mtls.md) — identity foundation
- [Kubernetes](../../technologies/kubernetes/README.md) — the deployment substrate

---

### Confidence Check

- [ ] 1 — I can apply the boundary test
- [ ] 2 — I can name the data owner per table
- [ ] 3 — I can trace a workflow failure
- [ ] 4 — I can specify a consumer contract
- [ ] 5 — I can defend a merge as well as a split

---

*Calibrated to: Principal Engineer service-architecture interviews — a boundary that pays rent, a contract that holds, and the judgment to merge when it does not.*
