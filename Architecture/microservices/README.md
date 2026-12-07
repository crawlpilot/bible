# Microservices

> **A microservice is an operational commitment, not a modeling achievement.**
>
> This folder covers the two decisions that determine whether a split pays for itself: where the boundary goes, and how a workflow survives partial failure across it.

## Documents

| File | What it covers | Why it matters |
|---|---|---|
| [service-decomposition.md](service-decomposition.md) | Five decomposition axes, coupling metrics, the boundary procedure, a worked 8-module split, data ownership options, the distributed-monolith detector, and a six-step migration sequence | Most splits fail on the data, not the code; this is the procedure that keeps one writer per table |
| [saga-orchestration-vs-choreography.md](saga-orchestration-vs-choreography.md) | The same five-step workflow in both styles, a trace of one payment timeout through each, the unknown state, stuck-saga recovery, and the hybrid rule | Both styles pass the happy path; they diverge on the day step three fails |
| [sidecar-pattern-envoy-otel-consul.md](sidecar-pattern-envoy-otel-consul.md) | Sidecar architecture with Envoy (traffic), OpenTelemetry (telemetry), and Consul (discovery and identity); lifecycle, failure modes, and trade-offs | Explains how mTLS, retries, tracing, and discovery work without changing application code |

## Reading Order

1. [Service decomposition](service-decomposition.md) — decide the boundary and the data owner.
2. [Saga orchestration vs choreography](saga-orchestration-vs-choreography.md) — decide how the workflow crosses the boundary.
3. [Sidecar pattern](sidecar-pattern-envoy-otel-consul.md) — decide how the traffic is secured and observed.

That is also the order of the decisions: boundary, then consistency, then infrastructure. Starting with the mesh is how teams end up with nine services and one shared database.

## The Three Questions

| Question | Short answer | Detail |
|---|---|---|
| How many services? | One to three per team, grouped by data ownership and invariant | [Decomposition](service-decomposition.md#14-why-one-service-per-bounded-context-is-wrong) |
| How do they talk? | Synchronous only where correctness needs an answer; events everywhere else | [Sagas](saga-orchestration-vs-choreography.md#36-the-hybrid-which-is-the-real-answer) |
| How is traffic secured? | mTLS via sidecar, identity from the platform, retries at the edge of the mesh | [Sidecar](sidecar-pattern-envoy-otel-consul.md) |

## The Two Numbers to Remember

```text
Five chained services at 99.95% each:
  0.9995^5 = 99.75%  →  21.9 hours/year, not 4.4

Five services with a 0.1% per-call error rate:
  1 - 0.999^5 = 0.499%  →  five times the failure rate
```

Availability and error rate multiply down a synchronous chain while latency adds. Every hop you remove is worth more than a tuning pass.

## How to Use This Section

- Before splitting anything, build the dependency matrix and find the cycles. A cycle prevents independent deploys, which is the only reason to split.
- Name the data owner for every table. If two services write one table, the split is not finished.
- For every workflow, be able to answer: how do you find a stuck one, and what does recovery do?
- State the cost of the split — latency, availability, headcount — before stating the benefit.
- Treat a modular monolith as a legitimate end state. A modeling boundary does not require a network boundary.

## Gap List

- API gateway and service discovery as a standalone decision, beyond the sidecar treatment
- Consumer-driven contract testing with a worked breaking change
- Multi-region service topology and data residency
- A worked consolidation: merging co-deploying services back into one

## Related

- [Architecture review playbook](../architecture-review-playbook.md) — how to review the resulting design
- [DDD with microservices and teams](../ddd/07-ddd-microservices-and-teams.md) — team topology and context mapping
- [Distributed transactions](../distributed-systems/distributed-transactions.md) — 2PC, sagas, outbox
- [Failure scenarios](../distributed-systems/failure-scenarios.md) — duplicate charge, retry storm, poison message
- [Service mesh pattern](../../CloudArchitecture/patterns/service-mesh.md) — platform-level view
- [Zero trust](../../Security/modern-patterns/01-zero-trust-spiffe-mtls.md) — identity foundation
- [Kubernetes](../../technologies/kubernetes/README.md) — the deployment substrate
