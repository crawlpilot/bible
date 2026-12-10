# RFC-001: Standardize Service Telemetry on OpenTelemetry

**Status**: Draft
**Author(s)**: [Principal Engineer]
**Reviewers**: [SRE Lead], [Platform Engineering Lead], [Security Lead]
**Deciders**: [VP Engineering]
**Target Date**: 2026-07-01

## Problem

Our services emit telemetry through a mix of vendor-specific agents, bespoke logging libraries, and incomplete trace instrumentation. The result is inconsistent signal quality across the platform:

- Some services emit structured logs but no spans
- Some services emit spans but do not propagate trace context across boundaries
- Alerting is inconsistent because metric names and labels vary by team
- Incident response takes longer because the on-call engineer must translate between several telemetry tools

At the current scale, this creates an operational tax every time we debug a production issue or onboard a new service.

## Motivation

We need a standard telemetry model that reduces vendor lock-in, improves debuggability, and makes it possible to reuse dashboards, alerts, and runbooks across teams.

Without standardization, we keep paying the cost of one-off observability integration work for each new service and each new vendor decision.

## Goals

- Standardize all new services on OpenTelemetry for metrics, logs, and traces
- Ensure trace context propagates across HTTP and messaging boundaries
- Make dashboards and alerts portable across backends
- Reduce service-specific observability setup work for platform and product teams

## Non-Goals

- Replacing every existing observability backend immediately
- Redesigning service-specific business metrics
- Changing incident management process in this RFC

## Detailed Design

### Architecture

Each service will use OpenTelemetry SDKs or auto-instrumentation where appropriate. Telemetry will flow through a Collector layer before being exported to backend systems.

```
Service SDK / Auto-instrumentation
        │
        ▼
OpenTelemetry Collector
        │
   ┌─────┼───────────┐
   ▼     ▼           ▼
Metrics  Logs      Traces
```

### Data Flow

1. Services emit spans, metrics, and structured logs using OpenTelemetry APIs.
2. The Collector enriches telemetry with resource attributes and redacts sensitive fields.
3. Metrics are exported to the metrics backend.
4. Logs are exported to the log backend with shared correlation identifiers.
5. Traces are exported to the trace backend, preserving traceparent headers across services.

### Interfaces / APIs

- HTTP services must forward `traceparent` and `tracestate`
- Messaging producers must inject trace context into message headers
- Consumers must extract trace context before processing work
- Shared libraries should expose one default telemetry configuration per language runtime

### Operational Considerations

- The Collector must be deployed redundantly so it does not become a single point of failure
- Sampling rules must preserve error and slow traces
- Sensitive fields must be stripped before export outside approved environments
- Dashboards should be labeled consistently so teams can reuse them without local rewrites

## Trade-offs

| Dimension | Benefit | Cost |
|-----------|---------|------|
| Standardization | Shared conventions across teams and services | Requires migration work in existing services |
| Vendor neutrality | Easier backend replacement later | Some vendor-specific features become less accessible |
| Better incident response | Consistent trace and metric correlation | Collector and SDK configuration adds operational surface area |
| Security | Sensitive field redaction can be centralized | Misconfiguration in the pipeline can still leak data if not reviewed |

## Alternatives Considered

### Option A: Keep Vendor-Specific Agents

This preserves current investments, but it keeps telemetry fragmented and makes long-term migration expensive.

### Option B: Rebuild the Observability Stack Around a Single Vendor

This simplifies short-term adoption but increases lock-in and makes future backend changes expensive.

## Rollout Plan

1. Pilot OTel in one customer-facing service and validate trace propagation end to end.
2. Add shared libraries and configuration for the rest of the Java and Python services.
3. Migrate dashboards and alerts for the highest-traffic services first.
4. Decommission legacy agents only after validation metrics are met for at least two release cycles.

## Success Metrics

- 100% of new services use OpenTelemetry by default
- 90% of production incidents have a directly linked trace within 5 minutes
- Platform teams spend less time creating one-off observability setup per service

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Collector misconfiguration drops telemetry | Run collectors redundantly and monitor export error rate |
| Migration work slows product delivery | Roll out by service tier and phase migrations across releases |
| Teams adopt OTel inconsistently | Provide shared starter libraries and review checklists |

---

## Checkpoint — The RFC Test

<details>
<summary>Why is the Collector a separate layer rather than an SDK exporter?</summary>

Because it centralises the decisions that should not be reimplemented per service: resource attributes, redaction, sampling, batching, and routing to backends. It also gives one place to change an exporter when a backend changes, without redeploying every service. The cost is an extra hop and a component that must be redundant, because if it drops telemetry the signal is lost before any backend sees it.

</details>

<details>
<summary>Why does the rollout keep legacy agents until two release cycles pass?</summary>

Because trace propagation is only proven by real traffic across service boundaries, and a single release does not exercise every path. Two cycles give the pilot time to encounter a messaging consumer, a retry, and an error path, which are where context is usually dropped. Decommissioning early removes the fallback exactly when the new path is least proven.

</details>

<details>
<summary>What makes the success metric falsifiable?</summary>

"90% of production incidents have a directly linked trace within 5 minutes" can be measured from incident records and trace IDs, and it can fail. "Better observability" cannot. The metric also forces the design to cover the error path, because incidents are where the link matters and where sampling is most likely to have dropped the trace.

</details>

---

## Interview Simulator

### Q1. "Why standardise telemetry across teams?"

<details>
<summary>Model answer</summary>

Because the cost is not the agent, it is the translation. When metric names, labels, and trace propagation differ per team, every incident starts with the on-call engineer working out which tool and which naming convention applies. A shared standard makes dashboards, alerts, and runbooks portable, and it reduces the per-service integration work to configuration. The trade is migration effort and less freedom to pick a vendor-specific feature.

</details>

**What earns the point:** the operational tax, not "consistency is good".

### Q2. "What is the hardest part of this rollout?"

<details>
<summary>Model answer</summary>

Trace context propagation across messaging boundaries. HTTP is well served by `traceparent`, but producers must inject the context into message headers and consumers must extract it before doing work. A single async hop that drops the header breaks the trace, and that hop is often owned by a different team. The rollout has to include a conformance test for producers and consumers, not only for HTTP services.

</details>

**What earns the point:** the async boundary and the ownership.

### Q3. "How do you migrate without slowing product delivery?"

<details>
<summary>Model answer</summary>

By tier and by release. The pilot proves the pattern on one customer-facing service; the shared libraries make adoption a dependency upgrade rather than a project; then the highest-traffic services migrate first because they produce the most signal. Legacy agents stay until the metrics are met for two cycles, so there is no flag day. The product teams do not stop; the observability change rides along with their normal releases.

</details>

**What earns the point:** phased, riding existing releases.

### Q4. "What risk does centralised redaction introduce?"

<details>
<summary>Model answer</summary>

It concentrates the security control and its failure. If the Collector's redaction rule is wrong, sensitive fields leave the environment from every service at once, and the blast radius is the whole platform. That is why the redaction configuration needs review, tests with known-sensitive fixtures, and a deny-by-default posture for fields that are not explicitly allowed.

</details>

**What earns the point:** concentration of a security control.

---

## Flashcards

<details>
<summary>What is the status of RFC-001?</summary>

Draft, targeting 2026-07-01.
</details>

<details>
<summary>What are the three telemetry signals?</summary>

Metrics, logs, and traces.
</details>

<details>
<summary>What headers carry trace context over HTTP?</summary>

`traceparent` and `tracestate`.
</details>

<details>
<summary>What must a messaging producer do?</summary>

Inject trace context into the message headers.
</details>

<details>
<summary>What must a messaging consumer do?</summary>

Extract the trace context before processing the message.
</details>

<details>
<summary>What sampling rule does the RFC require?</summary>

Preserve error and slow traces.
</details>

<details>
<summary>What is the first rollout step?</summary>

Pilot OTel in one customer-facing service and validate end-to-end trace propagation.
</details>

<details>
<summary>When are legacy agents decommissioned?</summary>

After validation metrics are met for at least two release cycles.
</details>

<details>
<summary>What is the incident metric?</summary>

90% of production incidents have a linked trace within 5 minutes.
</details>

<details>
<summary>What is the main operational risk?</summary>

A Collector misconfiguration drops telemetry; mitigate with redundancy and export-error monitoring.
</details>

---

## One-Minute Recall

1. What are the three signals?
2. What headers propagate context?
3. What is the pilot step?
4. What is the incident success metric?
5. What must be redundant?

<details>
<summary>Answers</summary>

1. Metrics, logs, traces. 2. `traceparent` and `tracestate`. 3. OTel in one customer-facing service with end-to-end validation. 4. 90% of incidents with a linked trace within 5 minutes. 5. The Collector.

</details>

### Confidence Check

- [ ] 1 — I can state the problem with evidence
- [ ] 2 — I can draw the telemetry flow
- [ ] 3 — I can name the trade-offs
- [ ] 4 — I can defend the rollout sequence
- [ ] 5 — I can define a falsifiable success metric
