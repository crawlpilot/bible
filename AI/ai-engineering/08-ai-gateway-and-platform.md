# 08 — AI Gateway and Platform

> **Key insight.** The gateway is where an AI capability becomes a **shared, governable platform**: one place for keys, quotas, routing, caching, cost attribution, and a kill switch. Every organization with more than a handful of AI features ends up building one — often badly, three times. Design it once, keep it thin, and make policy explicit.

---

## Why a Gateway

Without one, every team:

- Embeds provider SDKs and keys in application code
- Implements its own retries, timeouts, and fallbacks differently
- Has no idea what the company spends per feature or tenant
- Cannot switch providers without a rewrite
- Cannot enforce a model allowlist, data-residency rule, or safety policy
- Cannot turn off a misbehaving feature in one place

The gateway centralizes the **cross-cutting concerns** and leaves product logic to the application.

| Concern | Application | Gateway |
|---|---|---|
| Prompt construction | ✅ | ❌ |
| Business logic / tools | ✅ | ❌ |
| Provider credentials | ❌ | ✅ |
| Quotas and rate limits | ❌ | ✅ |
| Routing and fallback | Policy input | ✅ Enforcement |
| Caching | Cache key hints | ✅ Storage + lookup |
| Cost attribution | Tags | ✅ Accounting |
| Kill switch | Feature flag | ✅ Enforcement |
| Guardrails | Policy choice | ✅ Optional enforcement |

---

## Architecture

```mermaid
flowchart LR
    C[Client / service] --> A[Auth + tenant resolution]
    A --> Q[Quota + rate limit<br/>Redis token bucket]
    Q --> CA[Cache lookup<br/>exact / semantic / prefix]
    CA -->|hit| RESP[Response]
    CA -->|miss| R[Router<br/>model class, region, policy]
    R --> G[Guardrails<br/>optional]
    G --> P1[Provider A adapter]
    G --> P2[Provider B adapter]
    G --> P3[Self-hosted adapter]
    P1 & P2 & P3 --> N[Response normalizer<br/>usage + cost]
    N --> RESP
    N -.-> T[Telemetry<br/>Kafka / OTel]
    N -.-> AC[Accounting<br/>per tenant / feature]
    K[Key vault] --> P1 & P2 & P3
    CFG[(Config DB<br/>Postgres)] --> R & Q
```

### Request lifecycle and latency budget

| Step | p99 budget | Notes |
|---|---:|---|
| Auth + tenant resolution | 2 ms | Cached JWT/API key lookup |
| Quota check | 3 ms | Redis Lua, one round trip |
| Exact cache lookup | 2 ms | Redis |
| Semantic cache (optional) | 30 ms | Embedding + ANN; only when enabled |
| Route selection | 1 ms | In-memory policy |
| Guardrails (optional) | 20–60 ms | Separate service; can be async |
| Provider call | — | Dominates; not gateway overhead |
| Normalize + account | 2 ms | Async accounting write |
| **Gateway overhead** | **< 15 ms p99** | Excluding guards and provider |

If the gateway adds more than ~20 ms, teams will bypass it. Keep the hot path thin; move analytics and enrichment off the request path.

---

## Multi-Tenancy and Identity

| Concept | Design |
|---|---|
| **Tenant** | Organization or team; the unit of quota, billing, and isolation |
| **Principal** | End user or service acting on behalf of a tenant |
| **API key** | Scoped to tenant + environment + allowed models; rotatable; hashed at rest |
| **JWT** | Short-lived, carries tenant and scopes; validated at the edge |
| **Service identity** | mTLS/SPIFFE for internal callers; no shared static keys |
| **Policy** | Model allowlist, region, max tokens, data-retention class, tool scopes |

Rules:

- **Never let a client choose an arbitrary provider model.** Expose aliases (`assistant-default`, `assistant-fast`, `reasoning-hard`) mapped by policy.
- **Bind the tenant to the request** at auth; do not trust a `tenant_id` in the body.
- **Scope keys** to environment and model class; a staging key cannot call production models.
- **Rotate keys** on a schedule and immediately on suspected leak.
- **Audit** every key creation, rotation, and policy change.

---

## Quotas and Rate Limiting

LLM traffic has two dimensions: **requests** (RPM) and **tokens** (TPM). Limit both.

### Token bucket

```
capacity   = 1,000,000 tokens/minute per tenant (burst)
refill     = 16,667 tokens/second
cost       = input_tokens + output_tokens × output_weight
```

Implement atomically in Redis with a Lua script:

```lua
-- KEYS[1] = bucket key, ARGV = now_ms, rate, capacity, cost
local b = redis.call("HMGET", KEYS[1], "tokens", "ts")
local tokens = tonumber(b[1]) or tonumber(ARGV[3])
local ts = tonumber(b[2]) or tonumber(ARGV[1])
local elapsed = math.max(0, tonumber(ARGV[1]) - ts) / 1000
tokens = math.min(tonumber(ARGV[3]), tokens + elapsed * tonumber(ARGV[2]))
if tokens < tonumber(ARGV[4]) then return 0 end
tokens = tokens - tonumber(ARGV[4])
redis.call("HMSET", KEYS[1], "tokens", tokens, "ts", ARGV[1])
redis.call("EXPIRE", KEYS[1], 120)
return 1
```

### Behavior under limit

| Strategy | When | Trade-off |
|---|---|---|
| **429 + Retry-After** | Interactive traffic | Simple; client must back off |
| **Queue with deadline** | Async/batch | Smooths load; adds latency |
| **Weighted fair queue** | Noisy neighbor | Protects small tenants; complexity |
| **Soft limit + alert** | Internal teams | Visibility without blocking |
| **Hard cap** | Abuse / cost runaway | Protects the platform; may break a feature |

Per-tenant limits are not enough; add **global provider limits** so one tenant cannot exhaust the company's quota. Reserve headroom (e.g., 20%) for incident response and high-priority traffic.

### Fairness

A single tenant running a batch job can starve interactive traffic. Use:

- Priority classes: `interactive > internal > batch`.
- Per-class concurrency limits.
- Weighted fair queueing by tenant.
- Preemption for batch jobs when interactive latency degrades.

---

## Routing and Resilience

| Control | Design |
|---|---|
| **Model alias** | `fast`, `default`, `reasoning`; policy maps to provider/model |
| **Static route** | By feature, tenant tier, or region |
| **Fallback** | Primary → secondary provider on 5xx/timeout/429 |
| **Circuit breaker** | Per provider: open after N failures, half-open probe |
| **Retry** | 2–3 attempts, exponential backoff + jitter, only on retryable errors |
| **Hedged requests** | Send to a second provider after p95 latency; cancel the loser — use sparingly, it doubles cost |
| **Load shedding** | Reject low-priority traffic when saturation > threshold |
| **Region pinning** | Data-residency tenants route to in-region providers only |

**Do not retry non-idempotent operations** unless the downstream contract supports an idempotency key. A retried agent tool call can duplicate a side effect even if the model call itself is safe.

---

## Caching

| Layer | Key | TTL | Invalidation |
|---|---|---|---|
| Exact response | hash(tenant, model, prompt, params) | Minutes–hours | Prompt/model version change |
| Semantic response | tenant + embedding bucket | Minutes | Threshold + version; measure false hits |
| Provider prefix cache | Stable prompt prefix | Provider-managed | Prefix change |
| Embedding cache | hash(text + model) | Days | Model change |

Rules:

- **Tenant in every key.** Cross-tenant cache hits are a data breach.
- **Version in every key.** A prompt or model change must not reuse an old answer.
- **Never cache** responses containing user-specific or time-sensitive data unless the key includes the user and the TTL is short.
- **Measure false-hit rate** for semantic caching on a labelled near-duplicate set. A 0.95 threshold is a starting point, not a universal truth.
- **Protect against stampedes** with a single-flight lock per key.

---

## Cost Attribution and FinOps

Tag every request with `tenant`, `feature`, `route`, `model`, `prompt_version`, and `environment`. The gateway is the only place that sees all of them.

Dashboards:

- Spend by tenant, feature, and model (daily, month-to-date, forecast).
- Cost per successful task (join with eval/outcome data).
- Token distribution by request (p50/p95/p99) and outliers.
- Cache hit ratio and savings.
- Retry/fallback rate and their cost.
- Budget burn rate and projected overage.

Controls:

- Monthly budget per tenant with alerts at 50/80/100%.
- Hard caps for free tiers and internal experiments.
- Automatic downgrade policy for over-budget tenants (if product agrees).
- Anomaly detection on tokens/request and requests/user.

---

## Security

| Control | Implementation |
|---|---|
| Key storage | Secrets manager / KMS; never in env vars shared across services |
| Key scoping | Tenant + environment + model allowlist |
| Egress | Allowlist provider domains; block metadata endpoints |
| DLP | Redact PII/secrets before forwarding to third parties when policy requires |
| Audit | Immutable log of key use, policy changes, admin actions |
| Kill switch | Per feature, per tenant, per provider, global |
| Retention | Configurable per tenant; zero-retention endpoints where available |
| Abuse | Rate limits, anomaly detection, blocklists, spend caps |

The gateway should be able to answer, in under a minute: *which tenant, feature, and key spent this money, and what did they send?* If it cannot, the audit model is incomplete.

---

## Capacity and Deployment

**Assumptions:** 10K QPS peak, 2 KB average request metadata, 5 KB average response metadata, 30-day trace retention.

| Component | Sizing | Notes |
|---|---|---|
| Gateway replicas | 6 × 4 vCPU (N+2) | Stateless; HPA on RPS and p99 |
| Redis (quotas/cache) | 3-node cluster, 32 GB | ~100K ops/s per node; replicate for HA |
| Postgres (config/keys) | HA pair, small | Read-heavy; cache in memory |
| Kafka (telemetry) | 3 brokers | 10K × 7 KB ≈ 70 MB/s peak with replication |
| Object store | Traces/archives | Cheapest tier after 30 days |

Failure behavior:

- **Redis down:** fall back to a local in-process bucket with conservative limits; do not fail open for abusive tenants. Alert immediately.
- **Config DB down:** serve last-known-good config from memory; reject policy changes.
- **Provider down:** circuit-break and fail over; if all fail, return a typed `MODEL_UNAVAILABLE` and let the product choose a degraded mode.
- **Telemetry backpressure:** buffer with a bounded queue; drop analytics before dropping requests.

---

## API Shape

```http
POST /v1/responses
Authorization: Bearer <tenant-scoped key>
Idempotency-Key: 7f3c...

{
  "alias": "assistant-default",
  "input": [{"role": "user", "content": "Why was I charged twice?"}],
  "max_output_tokens": 800,
  "budget": {"max_cost_usd": 0.02},
  "metadata": {"feature": "support", "trace_id": "tr_01J..."}
}
```

```json
{
  "id": "resp_01J...",
  "output_text": "...",
  "provider": "provider_a",
  "model_resolved": "model-2026-01-15",
  "usage": {"input_tokens": 1842, "output_tokens": 311, "cached_input_tokens": 1024},
  "cost_usd": 0.0041,
  "cache": "miss",
  "latency_ms": {"ttft": 480, "total": 2100},
  "trace_id": "tr_01J..."
}
```

The response returns the **resolved** model and the cost. Callers should never have to guess what they used or what it cost.

---

## Build vs Buy

| Option | Best for | Trade-off |
|---|---|---|
| **Managed gateway** (OpenRouter, Portkey, Cloudflare AI Gateway, Helicone) | Fast start, multi-provider, small team | Less control over policy and data path |
| **Open-source gateway** (LiteLLM, Envoy AI Gateway) | Self-hosted control, standard protocols | You operate and upgrade it |
| **Custom thin proxy** | Specific policy, existing platform team | Build and maintain; avoid over-building |
| **No gateway** | One team, one provider, prototype | Does not survive the second team |

**Recommendation:** start with a thin custom proxy or an open-source gateway if you already run Envoy. Keep routing policy in your config, not in application code. Do not build a UI, a billing system, and a prompt IDE in v1 — those are separate products.

---

## Failure Modes

| Failure | Impact | Mitigation |
|---|---|---|
| Redis quota outage | Cannot enforce limits | Local fallback bucket; conservative global cap |
| Thundering herd after provider recovery | 429 cascade | Jittered retries; queue; circuit breaker |
| Cache stampede on a hot key | Provider overload | Single-flight; early expiration; request coalescing |
| Bad config push | Wrong model or region | Canary config; validation; instant rollback |
| Key leak | Unauthorized spend | Scoped keys, rotation, spend anomaly alerts |
| Noisy tenant | Starves others | Per-tenant quotas; fair queueing |
| Telemetry outage | Blind to cost/quality | Buffer; prioritize error traces; alert |
| Gateway becomes a SPOF | All AI down | Multi-region, N+2, health checks, bypass path for break-glass |

---

## FAANG Interview Callout

> **"Design an LLM gateway for 100 internal teams."**
>
> "It is a stateless policy and accounting layer in front of providers. Auth resolves tenant and scopes; a Redis token bucket enforces RPM and TPM per tenant and globally; an exact/semantic cache sits in front of routing; a router maps aliases to provider models with fallback and circuit breakers; response normalization records tokens, resolved model, and cost; telemetry goes async to Kafka and the warehouse. The hot path adds under 15 ms p99. Keys live in a vault, scoped to tenant and environment, and every admin action is audited. A kill switch exists per feature, tenant, provider, and globally. The gateway does not build prompts or business logic — it governs the model boundary."

> **"What happens when Redis, which holds quotas, goes down?"**
>
> "I fall back to a conservative local token bucket per gateway replica so we do not fail open to abuse, keep a global provider cap, and alert immediately. Quota enforcement degrades from precise per-tenant fairness to approximate global protection, which is the right trade during an outage. Config is served from last-known-good memory, so routing keeps working. If the outage is prolonged, I can switch to a static per-tenant limit from config. The key is that the gateway never becomes a single point of failure for the whole company."

> **"How do you prevent one team from burning the company's quota?"**
>
> "Three layers: per-tenant RPM/TPM token buckets, priority classes so interactive traffic preempts batch, and a hard monthly budget with alerts and a downgrade policy. I also add anomaly detection on tokens per request and requests per user, because a runaway agent loop looks different from a legitimate spike. The gateway attributes every call to tenant and feature, so the conversation about cost is evidence-based rather than political."

---

## Related

- [Model selection and economics](06-model-selection-routing-and-economics.md) — the policy the gateway enforces
- [Observability and tracing](03-llm-observability-and-tracing.md) — where gateway telemetry lands
- [Guardrails and AI security](04-guardrails-and-ai-security.md) — kill switches and key safety
- [LLM serving HLD](../../HLD/designs/llm-serving-system-chatgpt.md) — the inference tier behind the gateway
