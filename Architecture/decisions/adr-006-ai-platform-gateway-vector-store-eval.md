# ADR-006: Shared AI Platform — Gateway, Vector Store, and Evaluation

**Title**: Adopt a shared AI gateway, a Postgres-native vector store, and a versioned evaluation harness for all product LLM features
**Status**: Proposed
**Date**: 2026-02-10
**Authors**: [Principal Engineer], [AI Platform Lead]
**Reviewers**: [VP Engineering], [Security Lead], [Data Protection Officer], [Finance]
**Deciders**: [VP Engineering], [CTO]
**Supersedes**: none
**Related**: [ADR-001](adr-observability-stack-selection.md), [RFC-001](../rfcs/rfc-001-observability-standardization.md)

---

## Context

Six product teams are building LLM features: support summarisation, catalog enrichment, search ranking, checkout assistance, internal knowledge search, and a sales assistant. Each team started independently, and the estate now has:

| Dimension | Current state |
|---|---|
| Model providers | 3 (one primary, two for fallback and one open-weight host) |
| SDKs and retry logic | 6 separate implementations |
| API keys | 14 keys, 9 with production access, no per-team quota |
| Spend visibility | Monthly invoice only; no per-feature attribution |
| Prompt and response logging | 3 teams log, 3 do not; no shared redaction |
| PII handling | Each team interprets the policy; one team sends customer email to a provider |
| Vector search | 2 teams on a managed vector database, 2 on `pgvector`, 2 with no retrieval |
| Evaluation | Ad hoc notebooks; no regression gate; no golden set |
| Incident history | 2 provider outages caused feature outages; 1 prompt change caused a 12% quality drop with no detection |

The business wants three things the current model cannot deliver:

1. **Cost control per feature.** Finance cannot attribute the $180K/year model spend to a team or a product surface.
2. **One data-protection story.** Security cannot approve a new feature without reviewing six independent integrations.
3. **Quality regression detection.** A prompt or model change ships without a measurement, so quality drops are discovered by customers.

The constraint is organisational as much as technical: there is no mandate to stop teams from calling providers directly, and a central platform that slows delivery will be routed around.

---

## Decision

Adopt a **thin shared platform** with three components, each independently replaceable.

### 1. AI gateway

A single egress point for model calls, deployed as a stateless service behind the existing edge.

| Capability | Behaviour |
|---|---|
| **Unified API** | OpenAI-compatible chat and embedding endpoints; provider-specific features behind an opt-in pass-through |
| **Provider routing** | Primary, fallback, and open-weight routes by model name and tenant policy |
| **Quotas** | Token and request budgets per team and per feature, enforced locally with a shared counter |
| **Cost attribution** | Every call tagged with `team`, `feature`, `environment`, and `prompt_version` |
| **Caching** | Exact-match response cache; semantic cache only for low-risk, non-personalised prompts |
| **Redaction** | PII detection and redaction before egress; configurable per data class |
| **Logging** | Prompt, response, token counts, latency, and model version, with a retention policy |
| **Resilience** | Timeouts, bounded retries, circuit breaking per provider |

The gateway does **not** own prompt templates, business logic, or retrieval. Those stay with the product team.

### 2. Vector store

Use **PostgreSQL with `pgvector`** as the default, with a managed vector database as an approved exception.

| Requirement | Target |
|---|---|
| Corpus | 20M chunks, 1,536 dimensions, float32 |
| Raw vector storage | 20M × 1,536 × 4 B = **122.9 GB** |
| HNSW link overhead | ~128 B per vector at `M = 16` = **2.6 GB** |
| Total index footprint | **~125 GB**, before payload and WAL |
| Query rate | 1,000 QPS at p99 under 50 ms |
| Recall target | ≥ 0.95 at k = 10 on the golden set |
| Freshness | New documents searchable within 5 minutes |

The default is `pgvector` because the platform already operates PostgreSQL, the corpus fits on one primary with a read replica, and transactional consistency between documents and embeddings is free. A dedicated vector database is approved when the corpus exceeds roughly 100M chunks, when the query rate exceeds 5,000 QPS, or when the team needs a retrieval feature `pgvector` does not provide.

### 3. Evaluation harness

A versioned, offline-first harness with an online feedback loop.

| Layer | What it does | Gate |
|---|---|---|
| **Golden set** | 500 labelled cases per feature, versioned in the repo | Required before launch |
| **Offline eval** | Retrieval recall, answer correctness, groundedness, refusal rate | Regression gate in CI |
| **LLM-as-judge** | Scaled scoring with a human-calibrated rubric | Judge agreement ≥ 0.8 with humans |
| **Online metrics** | Thumbs, edits, escalation rate, latency, cost per request | Dashboard and alert |
| **Shadow traffic** | New prompt or model on a sample of live traffic | Required for model changes |

A prompt or model change that fails the regression gate does not ship, unless the owner records an explicit exception with the expected trade-off.

---

## Alternatives Considered

### Option A: Let each team integrate directly

| Dimension | Assessment |
|---|---|
| Delivery speed | Fastest initially |
| Cost visibility | None; invoice only |
| Security review | Six reviews, inconsistent controls |
| Quality | No shared measurement |
| Failure isolation | Good; one team's outage stays local |
| Verdict | Rejected; the coordination cost is already visible in two incidents |

### Option B: Build a full ML platform

| Dimension | Assessment |
|---|---|
| Capability | Training, serving, registry, feature store, gateway, eval |
| Time to value | 9–12 months |
| Team required | 6–8 engineers |
| Fit | Far beyond the current need, which is inference and evaluation |
| Verdict | Rejected for now; revisit if the company trains or fine-tunes models |

### Option C: Single-provider lock-in

| Dimension | Assessment |
|---|---|
| Simplicity | One SDK, one contract, one integration |
| Cost | Best unit price at volume |
| Risk | Outage, price change, model deprecation, data terms |
| Migration cost | High; prompts and features are provider-specific |
| Verdict | Rejected; two provider outages in six months is enough evidence |

### Option D: Self-host an open-weight model

| Dimension | Assessment |
|---|---|
| Marginal cost | Lowest at very high volume |
| Quality | Below the frontier model for the hardest features |
| Operational cost | GPU capacity, serving, upgrades, on-call |
| Verdict | Approved as a route for low-risk, high-volume classification, not as the default |

---

## Consequences

### Positive

- One place to enforce quotas, redaction, and retention.
- Per-feature cost attribution from the first call.
- A single security review for new features, with an exception path.
- Quality regressions caught in CI rather than by customers.
- Provider failover without changing product code.

### Negative

- The gateway is on the request path, so its availability becomes a platform SLO.
- A shared gateway concentrates risk: a bad policy push affects every feature.
- Teams lose some provider-specific flexibility; the pass-through is an escape hatch, not the default.
- The evaluation harness adds a launch gate and a maintenance burden.
- `pgvector` requires careful index tuning and memory planning at 20M vectors.

### Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Gateway becomes a bottleneck | Medium | High | Stateless, horizontally scaled; filter budget; separate pools per route class |
| Teams bypass the gateway | High | Medium | Make the gateway the easiest path; exception process; egress controls |
| Vector index exceeds memory | Medium | High | Half-precision or binary quantization; partition by tenant; managed exception |
| Judge is miscalibrated | Medium | Medium | Human calibration set; agreement threshold; periodic re-calibration |
| Provider changes terms or pricing | Medium | High | Two providers plus an open-weight route; abstraction at the gateway |
| Cost grows faster than usage | Medium | High | Per-feature budgets; cache hit rate; model routing by task difficulty |

---

## Reversal Conditions

This decision should be revisited if any of the following becomes true:

1. **Corpus exceeds 100M chunks** or query rate exceeds 5,000 QPS sustained — evaluate a dedicated vector database.
2. **The gateway adds more than 20 ms p99** to model calls — simplify the filter chain or split the gateway by route class.
3. **More than 30% of model calls use the provider-specific pass-through** — the abstraction is not earning its keep; revisit the unified API.
4. **A team can demonstrate a feature the gateway cannot support without a bypass** — add the capability or grant a time-boxed exception.
5. **The company begins training or fine-tuning models** — the platform scope changes; revisit Option B.

---

## Implementation Plan

| Phase | Weeks | Deliverable | Exit criterion |
|---|---:|---|---|
| 1 | 1–3 | Gateway with two providers, quotas, cost tags | One feature migrated, cost attributed |
| 2 | 4–6 | Redaction and retention policy | Security sign-off |
| 3 | 6–10 | `pgvector` baseline and retrieval eval | Recall ≥ 0.95 on two features |
| 4 | 8–12 | Eval harness and CI gate | One feature gated, judge agreement ≥ 0.8 |
| 5 | 12–16 | Remaining features migrated | 80% of calls through the gateway |

**Adoption without a mandate.** The gateway must be cheaper and faster to use than a direct integration: one key, one SDK, quotas that prevent surprise bills, and a dashboard that teams want. A platform adopted by policy alone is bypassed within a quarter.

---

## Success Metrics

| Metric | Baseline | Target | Source |
|---|---|---:|---|
| Model spend attributed to a team | 0% | 100% | Gateway tags |
| Features with a CI quality gate | 1 of 6 | 6 of 6 | CI configuration |
| P99 gateway overhead | n/a | < 20 ms | Gateway metrics |
| PII redaction coverage | 3 of 6 teams | 100% of egress | Gateway logs |
| Provider outage impact | 2 feature outages | 0 (failover) | Incident records |
| Cache hit rate | 0% | 15–25% | Gateway metrics |
| Cost per successful request | Unknown | Measured and trending down | Billing plus gateway |

---

## Review Questions

<details>
<summary>Why not make the gateway mandatory on day one?</summary>

Because a mandatory platform with no adoption path creates shadow integrations. The gateway has to be the path of least resistance — one key, one SDK, quotas that protect teams from surprise bills, and a cost dashboard they want. Egress controls and an exception process come after the value is demonstrated, not before.

</details>

<details>
<summary>Why pgvector rather than a dedicated vector database at 20M chunks?</summary>

Because 20M × 1,536 × 4 B is about 123 GB, which fits on one primary with a replica, and the platform already operates PostgreSQL. Transactional consistency between documents and embeddings comes for free. A dedicated store is justified at roughly 100M chunks, 5,000 QPS, or a retrieval feature `pgvector` lacks.

</details>

<details>
<summary>What makes the evaluation gate credible?</summary>

A versioned golden set, a judge calibrated against human labels with an agreement threshold, and a regression gate that blocks a merge. Without calibration the judge is an opinion; without a gate the evaluation is a report nobody reads. The exception process is what keeps the gate from being bypassed silently.

</details>

<details>
<summary>What is the strongest argument against this ADR?</summary>

That the gateway concentrates risk and slows teams down, and that six independent integrations with a shared logging standard might be cheaper. The counter is the two provider outages, the unattributed $180K spend, and the security review backlog. If those costs were smaller, Option A would be defensible.

</details>

---

## Cross-References

- [ADR-001: Observability stack](adr-observability-stack-selection.md) — the telemetry the gateway feeds
- [RFC-001: Observability standardization](../rfcs/rfc-001-observability-standardization.md) — the precedent for a shared standard
- [ADR review and socialisation](adr-review-and-socialisation.md) — how this proposal is reviewed
- [Event-sourced schemas](../db-design/event-sourced-schemas.md) — evaluation and feedback as append-only facts
- [Schema and index design](../db-design/schema-and-index-design.md) — vector index cost model
- [Contract testing](../microservices/contract-testing.md) — the gateway API as a contract
- [Architecture review playbook](../architecture-review-playbook.md) — the review questions this ADR must survive

---

*Status note: Proposed. The decision is not final until the review in [the ADR guide](adr-review-and-socialisation.md) closes and the security sign-off in Phase 2 is recorded.*
