# 03 — LLM Observability and Tracing

> **Key insight.** Traditional logs tell you that a request failed. An LLM trace tells you *why*: which chunk was retrieved, which tool was called with which arguments, how many tokens the context consumed, and where the 2.9 seconds went. Without traces, debugging an AI system is archaeology on strings.

---

## Why LLM Observability Is Different

| Traditional service | LLM application |
|---|---|
| Deterministic code path | Probabilistic, multi-step path |
| One log line per request is often enough | A request is a tree: retrieval, tools, model calls, guards |
| Errors are exceptions | Failures are often HTTP 200 with a wrong answer |
| Latency is compute + I/O | Latency is queueing + prefill + decode + tools + retrieval |
| Cost is infrastructure | Cost is tokens × price, per request and per tenant |
| Version is a commit SHA | Version is prompt + model + retrieval index + params + tools |
| Tests assert exact output | Quality is a graded distribution |

You need three planes: **traces** (what happened), **metrics** (how often), and **evals** (how good). Observability is the substrate that makes the other two possible.

---

## The Trace Model

```mermaid
flowchart TB
    S[Session trace<br/>user, tenant, conversation] --> R[Request trace]
    R --> G1[Input guard span]
    R --> RET[Retrieval span]
    RET --> E[Embedding span]
    RET --> ANN[ANN search span]
    RET --> RR[Rerank span]
    R --> CTX[Context assembly span]
    R --> M1[Model call span]
    M1 --> T1[Tool call span]
    T1 --> M2[Model call span]
    R --> G2[Output guard span]
    R --> P[Persistence / feedback]
```

### Span hierarchy and attributes

| Span | Required attributes | Why |
|---|---|---|
| `session` | `session.id`, `tenant.id`, `user.hash`, `feature` | Group multi-turn behaviour without storing PII |
| `request` | `request.id`, `route`, `prompt.version`, `model.requested` | Correlate with product analytics and deploys |
| `guard.input` | `policy.version`, `decision`, `categories`, `latency_ms` | Measure false positives and block rate |
| `retrieval` | `index.name`, `index.version`, `k`, `filter`, `hits`, `top_score` | Detect empty results and index drift |
| `embedding` | `model`, `dimensions`, `tokens`, `cache_hit` | Cost and latency attribution |
| `ann_search` | `ef_search`, `nprobe`, `latency_ms`, `candidates` | Tuning and capacity |
| `rerank` | `model`, `candidates`, `latency_ms` | Quality/latency trade-off |
| `context` | `tokens.system`, `tokens.tools`, `tokens.retrieved`, `tokens.memory`, `tokens.history`, `tokens.total` | The single most useful cost/debug attribute |
| `model.call` | `gen_ai.system`, `gen_ai.request.model`, `gen_ai.response.model`, `input_tokens`, `output_tokens`, `ttft_ms`, `duration_ms`, `finish_reason`, `temperature`, `cache_read_tokens`, `cost_usd` | Reproduce and price the call |
| `tool.call` | `tool.name`, `tool.version`, `args_hash`, `ok`, `error_code`, `duration_ms`, `result_bytes` | Detect loops, bad args, and slow tools |
| `guard.output` | `decision`, `schema_valid`, `safety_flags`, `latency_ms` | Catch malformed or unsafe output |
| `feedback` | `signal` (thumb, edit, retry), `value` | Join quality to traces |

### OpenTelemetry GenAI conventions

Use the OpenTelemetry GenAI semantic conventions so traces work across vendors. The names below are stable enough to standardize on; pin the conventions version in your SDK and treat changes as a schema migration.

```
gen_ai.system                  = "anthropic" | "openai" | "azure_openai" | ...
gen_ai.operation.name          = "chat" | "embeddings" | "text_completion"
gen_ai.request.model           = "claude-sonnet-4-5"          # requested
gen_ai.response.model          = "claude-sonnet-4-5-20260115" # actually served
gen_ai.request.temperature     = 0.2
gen_ai.request.max_tokens      = 1024
gen_ai.usage.input_tokens      = 1842
gen_ai.usage.output_tokens     = 311
gen_ai.usage.cache_read_tokens = 1024
gen_ai.response.finish_reasons = ["stop"]
```

Add your own namespaced attributes for product concepts: `app.tenant.id`, `app.feature`, `app.prompt.version`, `app.route`, `app.cost.usd`, `app.retrieval.top_score`.

---

## Architecture

```mermaid
flowchart LR
    APP[Application / SDK] -->|OTLP| COL[Collector]
    COL --> RED[Redaction + sampling]
    RED --> TR[(Trace store<br/>Tempo / Jaeger / vendor)]
    RED --> WH[(Warehouse<br/>ClickHouse / BigQuery)]
    WH --> DASH[Dashboards + alerts]
    WH --> EVAL[Eval / judge jobs]
    TR --> UI[Trace explorer]
    WH --> COST[Cost attribution]
    LOGS[App logs] --> COL
    METRICS[Metrics] --> COL
```

### Sampling strategy

| Data | Sample rate | Rationale |
|---|---:|---|
| Trace metadata (IDs, model, tokens, latency, status) | 100% | Cheap; needed for accurate rates |
| Full prompt/response payloads | 5–20% | Expensive and sensitive |
| Errors, guardrail flags, low-confidence | 100% | Where the signal is |
| Slow requests (p99) | 100% via tail sampling | Performance debugging |
| Judge-graded samples | 0.5–2% | Grader cost |

Head sampling is cheap but misses rare failures; tail sampling at the collector keeps all errors and a baseline of successes. Use both: head-sample payloads, tail-sample complete traces.

### PII and retention

- **Redact at the SDK**, before data leaves the process. Prompt/response payloads frequently contain names, emails, account numbers, and secrets.
- **Hash identifiers** (`user.hash = HMAC(user_id, salt)`), never store raw user IDs next to prompts.
- **Allowlist** which fields are captured per environment. Production captures less than staging.
- **Encrypt at rest**, restrict trace access by role, and audit reads of raw payloads.
- **Retention:** 30 days hot for payloads, 13 months for aggregates and eval grades, 7 years for audit events (policy-dependent). Support deletion by `user.hash` and by trace ID.
- **Tenant isolation:** tag every span with `tenant.id`; enforce it in the query layer so one customer's traces cannot appear in another's dashboard.

---

## Metrics That Matter

### The four golden signals, adapted

| Signal | Metric | Warning threshold (example) |
|---|---|---|
| Latency | TTFT p95; end-to-end p95 | TTFT > 1.5× baseline for 10 min |
| Traffic | Requests/s by route; tokens/s | Capacity plan at 70% utilization |
| Errors | HTTP 5xx, timeouts, 429, schema failures, refusals | Error budget burn > 2× |
| Saturation | Concurrency, queue depth, provider RPM/TPM utilization | Queue wait > 2 s p95 |

### AI-specific metrics

| Metric | Formula | Why it matters |
|---|---|---|
| Input tokens / request | p50, p95, max | Context bloat and cost |
| Output tokens / request | p50, p95 | Verbosity and cost |
| Cost / request | Σ(tokens × price) + retrieval + tools | Unit economics |
| Cost / tenant / day | Sum by `tenant.id` | Chargeback and abuse |
| TTFT | Time to first streamed token | Perceived latency |
| Tokens/s (decode) | Output tokens / decode time | Provider or GPU health |
| Cache hit ratio | hits / requests (exact, semantic, prefix) | Savings realization |
| Fallback rate | fallback calls / total | Primary provider health |
| Retry rate | retries / requests | Transient failures or bad prompts |
| Tool error rate | failed tools / tool calls | Contract quality |
| Empty retrieval rate | queries with 0 hits / queries | Index or filter bug |
| Groundedness score | Judge or NLI on sampled answers | Hallucination trend |
| Refusal rate (benign) | Refusals on a benign set | Over-refusal regression |
| Guard block rate | Blocks / requests, by category | Policy and false positives |
| Loop rate (agents) | Runs hitting max steps / runs | Prompt or tool design failure |

### SLOs for an AI feature

Define an SLO on **success**, not just availability:

> 99% of requests return a response that (a) passes output validation, (b) is graded ≥ 3/5 on the rubric, and (c) completes within 5 s, measured over 28 days.

This forces the team to instrument quality, not just uptime. The error budget covers quality failures and latency failures together.

---

## Debugging Workflow: A Bad Answer in Production

**Symptom.** A customer reports a wrong answer about refund timing. The aggregate judge score is flat.

1. **Find the trace** by request ID or by `user.hash` + timestamp.
2. **Read the context span.** Was the refund policy chunk retrieved? Was it ranked above an obsolete policy?
3. **Check `index.version`.** Did a re-index ship yesterday? Was the obsolete document still live?
4. **Read the model span.** Did the prompt include the chunk? Did the model ignore it, or was it truncated by the token budget?
5. **Check the output guard.** Did the citation check pass? If not, why was the answer shown?
6. **Search for the pattern.** Query traces for the same `intent` over 7 days. Is this one user or 3% of refund questions?
7. **Turn it into an eval case** and a regression test before fixing.

The trace turns a vague "the AI is wrong" into a specific defect: stale retrieval, bad ranking, context truncation, or ignored instruction. Each has a different fix.

### Worked latency regression

| Span | Baseline p95 | Incident p95 | Diagnosis |
|---|---:|---:|---|
| Input guard | 35 ms | 38 ms | Normal |
| Retrieval | 110 ms | 2,900 ms | **Suspect** |
| Rerank | 70 ms | 75 ms | Normal |
| Model TTFT | 480 ms | 510 ms | Normal |
| Total | 700 ms | 3,530 ms | Retrieval dominates |

Drill into `ann_search`: `ef_search` unchanged, but `filter` went from `tenant_id = ?` to `tenant_id = ? AND created_at > ?` on a collection where `created_at` was not indexed. The filter degraded to a full scan. Fix: add a scalar index or partition by date. The model was never the problem.

---

## Drift Detection

| Drift type | Signal | Detection | Response |
|---|---|---|---|
| Input drift | New intents, languages, lengths | Weekly distribution compare; PSI or KL divergence | Add cases; adjust routing |
| Retrieval drift | Recall@k falls; empty results rise | Labelled query set + trace stats | Re-embed, re-index, fix filters |
| Model drift | Provider updates the alias | `gen_ai.response.model` changes; nightly eval | Pin version; re-eval; roll back |
| Prompt drift | Accidental edits, template variables | Prompt version hash in trace | Config review; canary |
| Quality drift | Judge score or thumbs trend down | Online eval control chart | Incident; roll back |
| Cost drift | Tokens/request or price rises | Cost per request p95 | Budget alert; optimize context |

Alert on **rates and distributions**, not individual events. A single bad answer is noise; a 3σ shift in the daily groundedness rate is a signal.

---

## Cost Attribution

Tag every model call with `tenant.id`, `feature`, `route`, `model`, and `prompt.version`. Then answer:

- Which feature costs the most per active user?
- Which tenant is an outlier in tokens per request?
- Did the new prompt increase cost per resolved ticket?
- What share of spend is retries, fallbacks, or failed calls?

A dashboard that shows only total spend is useless for decisions. Show **cost per successful task**, because that is the number the business buys.

---

## Tooling Landscape

| Tool | Type | Strengths | Trade-offs |
|---|---|---|---|
| **OpenTelemetry + Tempo/Jaeger + ClickHouse** | Build | Vendor-neutral, fits existing observability | You build the LLM views and eval joins |
| **Langfuse** | Open source / cloud | Self-host, traces, evals, prompt management | Operate it yourself if self-hosted |
| **LangSmith** | Managed | Tight LangChain/LangGraph integration, datasets, evals | Ecosystem gravity |
| **Arize Phoenix** | Open source | OTel-native, eval and embedding analysis | Younger ecosystem |
| **Braintrust** | Managed | Eval-first workflow, CI integration | Cost at scale |
| **W&B Weave** | Managed | Experiment tracking integration | Best if already on W&B |
| **Helicone** | Gateway + observability | Quick proxy-based capture, caching | Proxy hop; less deep app tracing |

**Recommendation:** emit OpenTelemetry from day one, even if you use a vendor UI. The instrumentation outlives the vendor. Keep raw traces in your own warehouse for evals and cost analysis.

---

## Failure Modes

| Failure | Impact | Mitigation |
|---|---|---|
| Traces missing tool calls | Cannot debug agent behaviour | Instrument at the executor, not the prompt |
| Payload logging leaks PII | Compliance incident | SDK redaction, allowlist, encryption, retention |
| 100% payload sampling | Cost exceeds the feature's inference cost | Head/tail sampling; metadata always |
| Metrics without trace linkage | Cannot move from alert to cause | Correlate `trace_id` in logs and metrics |
| Trace schema drift | Dashboards break silently | Version the schema; contract tests |
| Sampling bias | Rare failures invisible | Tail-sample errors, not just head-sample |
| Cost tags missing | Cannot attribute spend | Enforce tags at the gateway |
| Alert fatigue | Real incidents ignored | SLO burn-rate alerts, not per-error pages |

---

## FAANG Interview Callout

> **"How do you debug a wrong answer in production?"**
>
> "I start from the trace, not the code. The trace shows the exact retrieved chunks, their scores, the assembled context and its token breakdown, the model version, the tool calls, and the output guard decision. That usually localizes the failure to retrieval, context assembly, prompting, or the model. Then I query the same intent over a window to see whether it is one user or a systemic regression, and I turn the case into an eval before fixing it. If the trace only had logs, I would be guessing."

> **"What would you instrument on day one?"**
>
> "Metadata on 100% of calls — model, prompt version, input/output tokens, TTFT, total latency, finish reason, cost, tenant, feature. Full payloads on a sample plus all errors and guardrail flags, redacted at the SDK. A context-token breakdown by component, because that is where cost and quality problems usually live. And a join key to user feedback so I can connect quality to traces. That is enough to debug, price, and evaluate the system without building a platform first."

> **"How do you know the provider changed the model under you?"**
>
> "`gen_ai.response.model` is in every span. If the resolved model ID changes while the requested alias stays the same, that is a production change. I pin dated versions where the provider offers them, run a nightly eval on a fixed prompt set, and alert on any score shift outside the confidence interval. The trace attribute is the detection mechanism; the pin and the eval are the control."

---

## Related

- [Eval-driven development](02-eval-driven-development.md) — turning traces into quality measurement
- [AI gateway and platform](08-ai-gateway-and-platform.md) — where cost and tenant tags are enforced
- [Guardrails and AI security](04-guardrails-and-ai-security.md) — the events worth tracing at 100%
- [LLM evaluation platform HLD](../../HLD/designs/llm-evaluation-platform.md) — production monitoring at scale
