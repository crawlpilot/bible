# 01 — The AI Engineering Stack

> **Key insight.** An AI product is not a model plus a UI. It is a distributed system whose central component is a non-deterministic, versioned, per-token-billed dependency. Principal-level design starts by wrapping that dependency in contracts, measurements, and containment.

---

## The Model Is a Dependency, Not the System

A useful mental shift: treat the model the way you treat a third-party payment processor.

| Property | Payment processor | LLM provider |
|---|---|---|
| Interface | Typed API, stable schema | Natural language + JSON mode, loosely typed |
| Determinism | Deterministic for a given idempotency key | Non-deterministic even at temperature 0 |
| Failure mode | Timeout, decline, partial failure | Timeout, refusal, hallucination, malformed output, silent quality change |
| Versioning | API version pinned | Model alias can change under you |
| Cost | Per transaction | Per token, input and output priced differently |
| Correctness | Binary (authorized / not) | Distributional (usually right, sometimes confidently wrong) |
| Debuggability | Request ID + status code | Request ID + full prompt/response trace |

You would never ship a payment integration without idempotency keys, retries, reconciliation, and an audit log. The same rigour applies here — plus evaluation, because the model can be *wrong* rather than merely *failed*.

---

## The Stack

```mermaid
flowchart TB
    subgraph Product
        UI[Product surface<br/>chat, API, workflow, copilot]
    end

    subgraph Orchestration
        WF[Workflow / agent loop<br/>state machine, step limits]
        CTX[Context assembly<br/>retrieval, memory, tools]
    end

    subgraph ModelLayer[Model layer]
        GW[AI gateway<br/>routing, quotas, cache, fallback]
        P1[Provider A]
        P2[Provider B]
        P3[Self-hosted]
    end

    subgraph Trust
        IN[Input guardrails<br/>injection, PII, policy]
        OUT[Output guardrails<br/>schema, safety, citation]
        HITL[Human review<br/>approval, escalation]
    end

    subgraph Measurement
        EV[Eval service<br/>offline + online]
        OB[Observability<br/>traces, tokens, cost, latency]
        EX[Experimentation<br/>A/B, canary, shadow]
    end

    subgraph Platform
        VDB[(Vector store)]
        DB[(Operational DB)]
        Q[Queue / stream]
        FS[(Object store)]
        CACHE[(Redis)]
    end

    UI --> IN --> WF
    WF <--> CTX
    CTX <--> VDB
    CTX <--> DB
    WF --> GW --> P1 & P2 & P3
    GW --> OUT --> UI
    OUT --> HITL
    WF -.-> Q
    WF -.-> FS
    GW -.-> CACHE
    WF -.-> OB
    OUT -.-> EV
    EV -.-> EX
    EX -.-> GW
```

### Layer responsibilities

| Layer | Owns | Does **not** own | Typical failure |
|---|---|---|---|
| **Product surface** | UX, streaming, feedback capture, accessibility | Prompt logic, retries | Bad UX hides good model output |
| **Orchestration** | State machine, step limits, timeouts, branching, idempotency | Model choice policy | Infinite loops, lost state |
| **Context** | Retrieval, ranking, memory, tool results, token budget | Authorization decisions | Stale or poisoned context |
| **Model layer** | Routing, quotas, caching, provider failover, version pinning | Business logic | Provider outage, silent upgrade |
| **Trust** | Input/output validation, policy, human approval | Model quality | Injection, data leak, unsafe action |
| **Measurement** | Golden sets, graders, traces, dashboards, experiments | Product decisions | No one knows quality changed |
| **Platform** | Storage, queues, vector index, compute, secrets | Application semantics | Capacity, cost, data loss |

The boundary that matters most: **authorization belongs in code, not in the prompt.** A model can *request* an action; only the platform can *authorize* it.

---

## Six Design Principles

### 1. Deterministic edges, probabilistic middle

Keep everything around the model deterministic: input validation, retrieval filters, tool authorization, output parsing, idempotency, persistence. The model is the only non-deterministic component, and it is contained by contracts on both sides.

### 2. Contracts over prompts

A prompt is an implementation detail. The contract is the interface: input schema, output schema, error semantics, latency SLO, and cost ceiling. Prompts change weekly; contracts should change deliberately.

### 3. Measure distributions, not demos

A demo is one sample. Production is a distribution over intents, languages, lengths, and adversarial inputs. Report quality as a rate with a confidence interval, sliced by segment — never as a single anecdote.

### 4. Design for model replacement

Assume the model you chose will be deprecated, repriced, or beaten. Keep provider-specific logic behind an adapter; keep prompts and evals model-agnostic where possible; re-run the golden set on every model change.

### 5. Budget tokens like memory

Context is a finite resource with a marginal cost. Every component — system prompt, tools, retrieved documents, memory, conversation — gets a budget. When the budget is exceeded, something is dropped or compressed deliberately, not silently truncated.

### 6. Human-in-the-loop proportional to failure cost

| Failure cost | Example | Control |
|---|---|---|
| Low | Draft email, summary | Output guard + easy undo |
| Medium | Customer-facing answer | Grounding check + escalation path |
| High | Refund, trade, deployment | Human approval before action |
| Severe | Medical, legal, safety | Human decision-maker; AI advisory only |

---

## Worked Example: Enterprise Knowledge Assistant

**Requirements.** 20,000 employees, 1M documents, 200K questions/day, p95 time-to-first-token under 1 s, answers must cite sources, cost under $40K/month.

### Capacity

```
Average QPS  = 200,000 / 86,400 ≈ 2.3 QPS
Peak QPS     = 5× average ≈ 12 QPS
Input tokens = 1,500 (system + retrieved chunks + question)
Output tokens= 300
Daily tokens = 200K × 1,500 = 300M input; 200K × 300 = 60M output
```

### Illustrative cost (verify current provider pricing)

At $3/M input and $15/M output:

```
Input:  300M × $3/M   = $900/day
Output: 60M  × $15/M  = $900/day
Total:  $1,800/day ≈ $54K/month   → over budget
```

Interventions:

| Lever | Saving | New daily cost (cumulative) |
|---|---|---|
| Retrieve 4 chunks instead of 8 (1,500 → 900 input tokens) | 40% input | $1,440 |
| Prompt caching on the 600-token system/tool prefix (70% hit, 90% cache discount) | ~16% total | ~$1,210 |
| Route 60% of simple questions to a mid-tier model (5× cheaper) | ~40% total | ~$750 |
| Semantic cache for repeated questions (15% hit) | ~15% of calls | ~$640 |

Result: **~$19K/month**, inside budget, with a measurable quality delta per route. The design work is the routing and caching, not the prompt.

### Latency budget (p95)

| Stage | Budget | Notes |
|---|---|---|
| Auth + quota | 10 ms | Gateway, cached |
| Input guard | 40 ms | Classifier, parallel with retrieval |
| Retrieval (ANN + filter) | 120 ms | 10M chunks, HNSW |
| Rerank (cross-encoder) | 80 ms | Top 50 → top 8 |
| Prompt assembly | 10 ms | Template + token count |
| Model TTFT | 500 ms | Mid-tier model, cached prefix |
| Output guard | 30 ms | Schema + citation check |
| **Total TTFT** | **~790 ms** | Inside 1 s |

Anything over budget is a design change, not a tuning exercise. If retrieval takes 400 ms, fix the index or the filter — do not hope the model compensates.

---

## Reference Architecture: Components and Contracts

| Component | Input contract | Output contract | Idempotent? |
|---|---|---|---|
| Gateway | `{tenant, model_class, messages, budget}` | `{response, usage, provider, trace_id}` | Yes, with request key |
| Retriever | `{query, filters, k}` | `[{chunk_id, text, score, source}]` | Yes |
| Reranker | `{query, candidates}` | `[{chunk_id, score}]` | Yes |
| Orchestrator | `{task, context, tools, limits}` | `{result, steps, usage}` | Only with checkpointing |
| Tool executor | `{tool, args, principal}` | `{ok, result \| error}` | Tool-specific |
| Guardrail | `{text, direction, policy}` | `{allow, reason, redactions}` | Yes |
| Eval service | `{suite, target, baseline}` | `{scores, CI, samples}` | Yes |

If a component cannot state its contract, it is not ready to be shared across teams.

---

## Failure Modes and Containment

| Failure | Symptom | Detection | Containment |
|---|---|---|---|
| Provider outage | 5xx spike, latency cliff | Gateway health checks, error rate | Fallback model, queue-and-retry for async, degraded mode |
| Silent model upgrade | Quality drifts with no code change | Nightly eval on pinned prompt set | Pin dated model versions; re-eval before adoption |
| Context poisoning | Wrong answers with confident citations | Groundedness evals, user flags | Source allowlist, retrieval filters, provenance display |
| Prompt injection | Agent takes unintended action | Tool audit, anomaly detection | Least privilege, approval gates, egress controls |
| Token explosion | Cost spike per request | Per-request token histogram | Hard caps, summarization, loop limits |
| Retrieval drift | Recall drops after index change | Recall@k on labelled queries | Shadow index, canary, re-embedding pipeline |
| Eval overfitting | Great scores, bad production | Holdout set, online evals | Rotate cases, track judge-human agreement |
| Retry storm | Cascading latency and cost | Retry rate, queue depth | Exponential backoff + jitter, circuit breaker, budget caps |

---

## Build vs Buy: What a Principal Engineer Decides

| Capability | Build | Buy / managed | Default recommendation |
|---|---|---|---|
| Model inference | Self-host vLLM for high sustained volume | Provider API for spiky/low volume | Start managed; self-host above ~$30–50K/month or when data residency requires |
| Vector store | Milvus/Qdrant at >50M vectors | pgvector <10M, managed Pinecone/Zilliz | Start with the database you already operate |
| Eval platform | Custom harness + warehouse | Braintrust/LangSmith/Langfuse | Custom harness on top of a managed tracer early; build the gate yourself |
| Gateway | Custom for multi-provider policy | Managed router | Build thin adapter; avoid locking routing logic into a vendor |
| Guardrails | Policy-specific classifiers | Managed moderation + injection detection | Layer both; no single vendor covers your policy |
| Observability | OTel + warehouse | LLM-native tracer | OTel for infrastructure, LLM-native for prompt/response analysis |

The build/buy line moves with scale. Revisit it when volume doubles or a compliance requirement changes.

---

## What a Principal Engineer Is Expected to Add

- **A quality contract.** Define what "good" means per intent, with numbers, before the feature ships.
- **A cost envelope.** Cost per request, per user, per tenant, with alerts and a downgrade policy.
- **A failure policy.** What happens when the provider is down, slow, or wrong; who gets paged; what is the kill switch.
- **A data policy.** What is logged, redacted, retained, and deletable; how tenant isolation is enforced.
- **An upgrade path.** How a model or prompt change is evaluated, canaried, and rolled back.
- **A platform boundary.** Which capabilities are shared services versus product-specific logic.

---

## FAANG Interview Callout

> **"Walk me through the architecture of an LLM feature you would trust in production."**
>
> "I would separate the probabilistic component from the deterministic system. The model sits behind a gateway that pins versions, enforces per-tenant token budgets, routes by task, caches prefixes, and fails over to a second provider. Orchestration is a state machine with step limits and timeouts, not an open-ended loop. Context is assembled from retrieval and memory with an explicit token budget. Both input and output pass guardrails, and any irreversible action requires authorization in code plus human approval. Every request is traced — retrieval, tool calls, tokens, latency, cost — and a sample is graded against a golden set. Releases are gated by offline evals and canaried with online metrics. The model is allowed to be wrong; the system is designed so that wrongness is detectable, contained, and reversible."

> **"What is the most common mistake you see in AI systems?"**
>
> "Skipping the measurement layer. Teams invest in prompts and orchestration but cannot answer 'did quality go up or down?' after a change. The second most common is prompt-only security — using instructions to enforce permissions that belong in code. Both are engineering discipline problems, not model problems."

---

## Related

- [Eval-driven development](02-eval-driven-development.md) — the measurement layer in depth
- [Observability and tracing](03-llm-observability-and-tracing.md) — the debugging layer
- [AI gateway and platform](08-ai-gateway-and-platform.md) — the shared model layer
- [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — what happens inside the inference tier
- [ML platform architecture](../ml-systems/ml-platform-architecture.md) — the training and feature side
